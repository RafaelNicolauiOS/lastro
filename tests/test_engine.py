from __future__ import annotations

from pathlib import Path

import pytest

from lastro import engine
from lastro.catalog import load_catalog
from lastro.normalize import InputError, build_input, envelope, find_line, load_input_dir, write_json
from tests.conftest import requires_opa


def test_decide_status_precedencia() -> None:
    assert engine.decide_status({"nao_aplicavel": True, "violacoes": [1]}) == "nao_aplicavel"
    assert engine.decide_status({"sem_evidencia": True, "violacoes": [1]}) == "sem_evidencia"
    assert engine.decide_status({"violacoes": [{"recurso": "x"}]}) == "nao_conforme"
    assert engine.decide_status({"violacoes": []}) == "conforme"


def test_build_input_mescla_e_valida() -> None:
    a = envelope("idp", "keycloak", "a.json", {"users": [1], "clients": []})
    b = envelope("idp", "keycloak", "b.json", {"users": [2], "clients": [], "realm": "r"})
    doc = build_input([a, b], "2026-11-28", {"x": 1})
    assert doc["idp"]["users"] == [1, 2]
    assert doc["meta"] == {"data_referencia": "2026-11-28", "parametros": {"x": 1}}
    assert [f["origem"] for f in doc["fontes"]] == ["a.json", "b.json"]
    with pytest.raises(InputError):
        build_input([a], "28/11/2026")
    with pytest.raises(InputError):
        build_input([{"tipo": "idp"}], "2026-11-28")
    with pytest.raises(InputError):
        envelope("banco", "x", "y", {})


def test_load_input_dir(tmp_path: Path) -> None:
    with pytest.raises(InputError, match="nenhum"):
        load_input_dir(tmp_path)
    write_json(envelope("manual", "manual", "m", {}), tmp_path / "m.json")
    assert load_input_dir(tmp_path)[0]["tipo"] == "manual"
    (tmp_path / "z.json").write_text("{")
    with pytest.raises(InputError, match="JSON inválido"):
        load_input_dir(tmp_path)


def test_find_line() -> None:
    assert find_line("a\nb\nc", r"^c") == 3
    assert find_line("a", r"zzz") is None


@requires_opa
def test_sem_nenhuma_fonte_tudo_sem_evidencia(root: Path) -> None:
    res = engine.evaluate(root, load_catalog(root), build_input([], "2027-03-31"))
    assert {r["status"] for r in res} == {"sem_evidencia"}
    assert len(res) == 11


@requires_opa
def test_mobile_nao_aplicavel_por_parametro(root: Path) -> None:
    res = engine.evaluate(root, load_catalog(root), build_input([], "2026-11-28", {"mobile_aplicavel": False}))
    assert {r["id"]: r["status"] for r in res}["INTEG-MOB-01"] == "nao_aplicavel"


def test_opa_ausente(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LASTRO_OPA", "")
    monkeypatch.setattr(engine.shutil, "which", lambda _: None)
    with pytest.raises(engine.EngineError, match="OPA não encontrado"):
        engine.opa_binary()


@requires_opa
def test_erro_do_opa_vira_engine_error(tmp_path: Path) -> None:
    (tmp_path / "x.rego").write_text("package lastro.controles.x\nisso nao compila\n")
    with pytest.raises(engine.EngineError, match="opa eval falhou"):
        engine.run_opa(tmp_path, {})


@requires_opa
def test_pacote_faltando(root: Path, tmp_path: Path) -> None:
    (tmp_path / "policies").mkdir()
    (tmp_path / "policies" / "x.rego").write_text("package lastro.controles.outro\n\nviolacoes := []\n")
    with pytest.raises(engine.EngineError, match=r"pacote lastro\.controles\.\w+ não foi encontrado"):
        engine.evaluate(tmp_path, load_catalog(root), build_input([], "2026-11-28"))


def test_vigencias_do_catalogo_sao_injetadas(root: Path) -> None:
    cat = [{"id": "X-01", "vigente_desde": "2027-02-01"}, {"id": "Y-01"}]
    doc = build_input([], "2026-12-02")
    assert engine.with_vigencias(doc, cat)["meta"]["vigencias"] == {"x_01": "2027-02-01"}
    assert "vigencias" not in doc["meta"], "não pode alterar o documento original"


@requires_opa
def test_controle_antes_da_vigencia_e_nao_aplicavel_com_motivo(root: Path) -> None:
    res = engine.evaluate(root, load_catalog(root), build_input([], "2026-12-02"))
    fraude = {r["id"]: r for r in res}["FRAUDE-DICT-01"]
    assert fraude["status"] == "nao_aplicavel"
    assert fraude["motivo"] == "ainda não exigível: vigência a partir de 2027-02-01"
