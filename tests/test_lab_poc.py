"""Critérios da POC (seção 8 do briefing): conforme sem falso positivo, falho igual ao gabarito."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import pytest
import yaml

from lastro.runner import load_config, run
from tests.conftest import requires_opa

pytestmark = [pytest.mark.lab, requires_opa]


def test_banco_conforme_zero_falso_positivo(root: Path, lab_pronto: Path) -> None:
    res = run(root, load_config(lab_pronto / "banco-conforme/lastro.yaml"))
    assert {r["id"]: r["status"] for r in res.resultados} == {r["id"]: "conforme" for r in res.resultados}
    assert res.resumo["violacoes"] == 0
    assert res.resumo["total"] == 11


def test_banco_falho_bate_exatamente_com_o_gabarito(root: Path, lab_pronto: Path) -> None:
    esperado = yaml.safe_load((lab_pronto / "banco-falho/esperado.yaml").read_text())
    res = run(root, load_config(lab_pronto / "banco-falho/lastro.yaml"))
    assert {r["id"]: r["status"] for r in res.resultados} == esperado["status"]
    achado = Counter((r["id"], v["recurso"]) for r in res.resultados for v in r["violacoes"])
    gabarito = Counter(tuple(x) for x in esperado["violacoes"])
    assert achado - gabarito == Counter(), "falsos positivos"
    assert gabarito - achado == Counter(), "falsos negativos"


def test_gabarito_md_e_yaml_em_sincronia(lab_pronto: Path) -> None:
    esperado = yaml.safe_load((lab_pronto / "banco-falho/esperado.yaml").read_text())
    md = (lab_pronto / "banco-falho/ERROS_ESPERADOS.md").read_text()
    linhas = [ln for ln in md.splitlines() if ln.startswith("| ") and ln.split("|")[1].strip().isdigit()]
    assert len(linhas) == len(esperado["violacoes"])
    for cid, recurso in esperado["violacoes"]:
        assert any(f"| {cid} |" in ln and f"`{recurso}`" in ln for ln in linhas), (cid, recurso)


def test_violacoes_apontam_arquivo_existente(root: Path, lab_pronto: Path) -> None:
    res = run(root, load_config(lab_pronto / "banco-falho/lastro.yaml"))
    for r in res.resultados:
        for v in r["violacoes"]:
            assert (root / v["local"]["arquivo"]).is_file(), v
