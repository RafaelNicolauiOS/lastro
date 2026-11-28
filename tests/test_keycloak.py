from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lastro.collectors import keycloak


def _export(root: Path, banco: str) -> dict[str, Any]:
    return json.loads((root / "lab" / banco / "keycloak" / "realm-export.json").read_text())


def test_normaliza_usuarios_e_papeis_herdados_de_grupo(root: Path) -> None:
    p = root / "lab/banco-falho/keycloak/realm-export.json"
    doc = keycloak.collect_export(p.read_text(), "realm.json")
    assert doc["tipo"] == "idp" and doc["fonte"] == "keycloak"
    users = {u["username"]: u for u in doc["dados"]["users"]}
    assert users["joao.str"]["ambientes_admin"] == ["str"]
    assert users["joao.str"]["mfa"] == {"otp": False, "webauthn": False}
    assert users["joao.str"]["required_actions"] == ["CONFIGURE_TOTP"]
    assert users["carla.plantao"]["ambientes_admin"] == ["pix", "str"]
    assert users["bruno.str"]["mfa"]["webauthn"] is True
    assert users["diego.operador"]["ambientes_admin"] == []
    assert users["ex.admin"]["enabled"] is False
    assert users["joao.str"]["local"]["linha"] > 1


def test_fluxos_de_autenticacao(root: Path) -> None:
    doc = keycloak.collect_export((root / "lab/banco-falho/keycloak/realm-export.json").read_text(), "x")
    clients = {c["client_id"]: c for c in doc["dados"]["clients"]}
    assert clients["vpn"]["fluxo_browser"] == "browser-mfa-obrigatorio"
    assert clients["vpn"]["fluxo_exige_mfa"] is True
    assert clients["vpn"]["acesso_externo"] is True
    # Sem override cai no fluxo padrão, que tem OTP só condicional.
    assert clients["acesso-remoto"]["fluxo_browser"] == "browser"
    assert clients["acesso-remoto"]["fluxo_exige_mfa"] is False
    assert clients["intranet"]["acesso_externo"] is False


def test_flow_requires_mfa_casos_limite() -> None:
    flows = {
        "a": {"authenticationExecutions": [{"requirement": "REQUIRED", "authenticatorFlow": True, "flowAlias": "b"}]},
        "b": {"authenticationExecutions": [{"requirement": "REQUIRED", "authenticatorFlow": True, "flowAlias": "a"}]},
        "alt": {"authenticationExecutions": [{"requirement": "ALTERNATIVE", "authenticator": "auth-otp-form"}]},
        "wa": {"authenticationExecutions": [{"requirement": "REQUIRED", "authenticator": "webauthn-authenticator"}]},
    }
    assert keycloak.flow_requires_mfa("a", flows) is False  # ciclo não trava
    assert keycloak.flow_requires_mfa("alt", flows) is False
    assert keycloak.flow_requires_mfa("wa", flows) is True
    assert keycloak.flow_requires_mfa("inexistente", flows) is False


def test_papel_composto_e_client_role_e_override_por_alias() -> None:
    export = {
        "roles": {
            "realm": [{"name": "super", "composite": True, "composites": {"client": {"spi": ["admin"]}}}],
            "client": {"spi": [{"name": "admin", "attributes": {"ambiente": ["PIX"], "administrativo": ["true"]}}]},
        },
        "groups": [
            {"name": "pai", "path": "/pai", "realmRoles": ["super"], "subGroups": [{"name": "filho", "subGroups": []}]}
        ],
        "users": [
            {"username": "x", "groups": ["/pai/filho"]},
            {"username": "svc", "serviceAccountClientId": "robo"},
        ],
        "clients": [{"clientId": "c", "authenticationFlowBindingOverrides": {"browser": "f"}}],
        "authenticationFlows": [{"alias": "f", "authenticationExecutions": []}],
    }
    dados = keycloak.normalize_realm(export, "x.json")
    assert [u["username"] for u in dados["users"]] == ["x"]
    assert dados["users"][0]["ambientes_admin"] == ["pix"]
    assert dados["clients"][0]["fluxo_browser"] == "f"


def test_coleta_online_com_api_simulada(root: Path) -> None:
    export = _export(root, "banco-conforme")
    chamadas: list[tuple[str, str]] = []

    def http(method: str, url: str, form: Any, headers: dict[str, str]) -> Any:
        chamadas.append((method, url))
        if url.endswith("/token"):
            assert form["username"] == "admin"
            return {"access_token": "t"}
        assert headers["Authorization"] == "Bearer t"
        if url.endswith("/admin/realms/banco-conforme"):
            return {"browserFlow": "browser"}
        if "partial-export" in url:
            return {k: v for k, v in export.items() if k != "users"}
        if url.endswith("max=100000"):
            return [
                {"id": f"id-{u['username']}", "username": u["username"], "enabled": u["enabled"]}
                for u in export["users"]
            ]
        uid = url.split("/users/")[1].split("/")[0].removeprefix("id-")
        u = next(x for x in export["users"] if x["username"] == uid)
        if url.endswith("/credentials"):
            return [{"type": c["type"]} for c in u["credentials"]]
        if url.endswith("/role-mappings"):
            return {"realmMappings": [{"name": r} for r in u["realmRoles"]]}
        if url.endswith("/groups"):
            return [{"path": g} for g in u["groups"]]
        raise AssertionError(url)

    online = keycloak.collect_online("http://kc.example/", "banco-conforme", "admin", "senha-lab", http)
    offline = keycloak.collect_export(json.dumps(export), "x")
    strip = lambda d: [{k: v for k, v in i.items() if k != "local"} for i in d]  # noqa: E731
    assert strip(online["dados"]["users"]) == strip(offline["dados"]["users"])
    assert strip(online["dados"]["clients"]) == strip(offline["dados"]["clients"])
    assert online["origem"] == "http://kc.example/admin/realms/banco-conforme"
    assert chamadas[0] == ("POST", "http://kc.example/realms/master/protocol/openid-connect/token")
