"""Coletor Keycloak: lê um realm export (offline) ou a Admin REST API (online)."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from collections.abc import Callable
from typing import Any

from lastro.normalize import Json, envelope, find_line, local

MFA_AUTHENTICATORS = {
    "auth-otp-form",
    "webauthn-authenticator",
    "webauthn-authenticator-passwordless",
}
MFA_CREDENTIALS_OTP = {"otp"}
MFA_CREDENTIALS_WEBAUTHN = {"webauthn", "webauthn-passwordless"}
ATTR_EXTERNO = "lastro.acesso_externo"


def _attr(attrs: dict[str, Any] | None, key: str) -> list[str]:
    value = (attrs or {}).get(key)
    if value is None:
        return []
    return [str(v) for v in value] if isinstance(value, list) else [str(value)]


class _Roles:
    """Resolve papéis (realm e client), compostos e herdados de grupos."""

    def __init__(self, export: Json) -> None:
        self.by_key: dict[str, Json] = {}
        roles = export.get("roles") or {}
        for r in roles.get("realm") or []:
            self.by_key[r["name"]] = r
        for client_id, items in (roles.get("client") or {}).items():
            for r in items:
                self.by_key[f"{client_id}:{r['name']}"] = r
        self.groups: dict[str, Json] = {}
        self._index_groups(export.get("groups") or [], "")

    def _index_groups(self, groups: list[Json], parent: str) -> None:
        for g in groups:
            path = g.get("path") or f"{parent}/{g['name']}"
            self.groups[path] = g
            self._index_groups(g.get("subGroups") or [], path)

    def _expand(self, key: str, seen: set[str]) -> None:
        if key in seen:
            return
        seen.add(key)
        role = self.by_key.get(key)
        if not role or not role.get("composite"):
            return
        comps = role.get("composites") or {}
        for name in comps.get("realm") or []:
            self._expand(name, seen)
        for client_id, names in (comps.get("client") or {}).items():
            for name in names:
                self._expand(f"{client_id}:{name}", seen)

    def effective(self, user: Json) -> set[str]:
        direct: set[str] = set(user.get("realmRoles") or [])
        for client_id, names in (user.get("clientRoles") or {}).items():
            direct |= {f"{client_id}:{n}" for n in names}
        for gpath in user.get("groups") or []:
            # Grupos herdam os papéis dos grupos pais.
            parts = gpath.strip("/").split("/")
            for i in range(1, len(parts) + 1):
                g = self.groups.get("/" + "/".join(parts[:i]))
                if not g:
                    continue
                direct |= set(g.get("realmRoles") or [])
                for client_id, names in (g.get("clientRoles") or {}).items():
                    direct |= {f"{client_id}:{n}" for n in names}
        seen: set[str] = set()
        for key in direct:
            self._expand(key, seen)
        return seen

    def admin_environments(self, keys: set[str]) -> list[str]:
        envs: set[str] = set()
        for key in keys:
            attrs = (self.by_key.get(key) or {}).get("attributes")
            if "true" in _attr(attrs, "administrativo"):
                envs |= {a.lower() for a in _attr(attrs, "ambiente")}
        return sorted(envs & {"pix", "str"})


def flow_requires_mfa(alias: str, flows: dict[str, Json], seen: frozenset[str] = frozenset()) -> bool:
    """Verdadeiro se há um autenticador de 2º fator REQUIRED alcançável só por subfluxos REQUIRED."""
    flow = flows.get(alias)
    if flow is None or alias in seen:
        return False
    for ex in flow.get("authenticationExecutions") or []:
        if ex.get("requirement") != "REQUIRED":
            continue
        if ex.get("authenticatorFlow"):
            if flow_requires_mfa(ex.get("flowAlias", ""), flows, seen | {alias}):
                return True
        elif ex.get("authenticator") in MFA_AUTHENTICATORS:
            return True
    return False


def normalize_realm(export: Json, origem: str, texto: str | None = None) -> Json:
    roles = _Roles(export)
    flows_by_alias = {f["alias"]: f for f in export.get("authenticationFlows") or []}
    flows_by_id = {f["id"]: f for f in export.get("authenticationFlows") or [] if f.get("id")}
    browser_default = export.get("browserFlow") or "browser"

    def loc(pattern: str) -> Json:
        return local(origem, find_line(texto, pattern) if texto else None)

    users = []
    for u in export.get("users") or []:
        if u.get("serviceAccountClientId"):
            continue
        cred_types = {c.get("type") for c in u.get("credentials") or []}
        keys = roles.effective(u)
        users.append(
            {
                "username": u["username"],
                "enabled": bool(u.get("enabled", True)),
                "papeis": sorted(keys),
                "ambientes_admin": roles.admin_environments(keys),
                "mfa": {
                    "otp": bool(cred_types & MFA_CREDENTIALS_OTP),
                    "webauthn": bool(cred_types & MFA_CREDENTIALS_WEBAUTHN),
                },
                "required_actions": sorted(u.get("requiredActions") or []),
                "local": loc(rf'"username"\s*:\s*"{re.escape(u["username"])}"'),
            }
        )

    clients = []
    for c in export.get("clients") or []:
        override = (c.get("authenticationFlowBindingOverrides") or {}).get("browser")
        if override and override in flows_by_id:
            alias = flows_by_id[override]["alias"]
        elif override and override in flows_by_alias:
            alias = override
        else:
            alias = browser_default
        clients.append(
            {
                "client_id": c["clientId"],
                "enabled": bool(c.get("enabled", True)),
                "acesso_externo": "true" in _attr(c.get("attributes"), ATTR_EXTERNO),
                "fluxo_browser": alias,
                "fluxo_exige_mfa": flow_requires_mfa(alias, flows_by_alias),
                "local": loc(rf'"clientId"\s*:\s*"{re.escape(c["clientId"])}"'),
            }
        )

    return {
        "realm": export.get("realm"),
        "users": sorted(users, key=lambda x: x["username"]),
        "clients": sorted(clients, key=lambda x: x["client_id"]),
    }


def collect_export(text: str, origem: str) -> Json:
    export = json.loads(text)
    return envelope("idp", "keycloak", origem, normalize_realm(export, origem, text))


# --------------------------------------------------------------------------- online

HttpFn = Callable[[str, str, Json | None, dict[str, str]], Any]


def _default_http(method: str, url: str, form: Json | None, headers: dict[str, str]) -> Any:
    data = urllib.parse.urlencode(form).encode() if form is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read()
    return json.loads(body) if body else None


def fetch_realm(
    base_url: str,
    realm: str,
    username: str,
    password: str,
    http: HttpFn = _default_http,
    admin_realm: str = "master",
) -> Json:
    """Monta um documento no formato do realm export a partir da Admin REST API."""
    base = base_url.rstrip("/")
    token = http(
        "POST",
        f"{base}/realms/{admin_realm}/protocol/openid-connect/token",
        {"grant_type": "password", "client_id": "admin-cli", "username": username, "password": password},
        {},
    )["access_token"]
    h = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
    admin = f"{base}/admin/realms/{urllib.parse.quote(realm)}"
    realm_rep = http("GET", admin, None, h)
    export = http("POST", f"{admin}/partial-export?exportClients=true&exportGroupsAndRoles=true", {}, h)
    export["browserFlow"] = realm_rep.get("browserFlow", "browser")
    users = []
    for u in http("GET", f"{admin}/users?briefRepresentation=false&max=100000", None, h):
        uid = u["id"]
        creds = http("GET", f"{admin}/users/{uid}/credentials", None, h) or []
        mappings = http("GET", f"{admin}/users/{uid}/role-mappings", None, h) or {}
        groups = http("GET", f"{admin}/users/{uid}/groups", None, h) or []
        client_roles = {
            cid: [r["name"] for r in m.get("mappings", [])] for cid, m in (mappings.get("clientMappings") or {}).items()
        }
        users.append(
            {
                "username": u["username"],
                "enabled": u.get("enabled", True),
                "requiredActions": u.get("requiredActions", []),
                "credentials": [{"type": c.get("type")} for c in creds],
                "realmRoles": [r["name"] for r in mappings.get("realmMappings") or []],
                "clientRoles": client_roles,
                "groups": [g["path"] for g in groups],
            }
        )
    export["users"] = users
    export["realm"] = realm
    return dict(export)


def collect_online(base_url: str, realm: str, username: str, password: str, http: HttpFn = _default_http) -> Json:
    export = fetch_realm(base_url, realm, username, password, http)
    origem = f"{base_url.rstrip('/')}/admin/realms/{realm}"
    return envelope("idp", "keycloak", origem, normalize_realm(export, origem))
