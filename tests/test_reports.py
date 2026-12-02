from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from lastro.reports import FORMATOS, render, write_all
from lastro.runner import ScanResult, load_config, run
from tests.conftest import requires_opa

pytestmark = requires_opa

SARIF_MIN_SCHEMA = {
    "type": "object",
    "required": ["version", "runs"],
    "properties": {
        "version": {"const": "2.1.0"},
        "runs": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["tool", "results"],
                "properties": {
                    "results": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["ruleId", "message", "locations"],
                            "properties": {"locations": {"type": "array", "minItems": 1}},
                        },
                    }
                },
            },
        },
    },
}


@pytest.fixture(scope="module")
def falho(root: Path, lab_pronto: Path) -> ScanResult:
    return run(root, load_config(lab_pronto / "banco-falho/lastro.yaml"))


@pytest.fixture(scope="module")
def conforme(root: Path, lab_pronto: Path) -> ScanResult:
    return run(root, load_config(lab_pronto / "banco-conforme/lastro.yaml"))


def test_markdown_lista_lacunas_e_checklist(falho: ScanResult) -> None:
    md = render("md", falho)
    assert "# Relatório de lacunas: Banco Lab Falho" in md
    assert "| ❌ Não conforme | 11 |" in md
    assert "`usuario:joao.str`" in md
    assert "lab/banco-falho/terraform/main.tf:99" in md
    assert "`CTRL-MIN-01`" in md and "Checklist de verificação manual" in md
    assert "Não é certificação" in md


def test_markdown_sem_lacunas(conforme: ScanResult) -> None:
    assert "Nenhuma lacuna nos controles automatizados." in render("md", conforme)


def test_html_escapa_e_tem_resumo(falho: ScanResult) -> None:
    html = render("html", falho)
    assert html.startswith("<!doctype html>")
    assert '<b class="nao_conforme">11</b>' in html
    assert "<script" not in html


def test_json_segue_formato_da_secao_10(falho: ScanResult) -> None:
    doc = json.loads(render("json", falho))
    r = doc["resultados"][0]
    assert {"id", "status", "violacoes", "normas", "evidencia_usada"} <= set(r)
    assert r["status"] in {"conforme", "nao_conforme", "sem_evidencia", "nao_aplicavel"}
    mfa = next(x for x in doc["resultados"] if x["id"] == "MFA-PIX-01")
    assert mfa["evidencia_usada"] == ["keycloak:lab/banco-falho/keycloak/realm-export.json"]


def test_sarif_valido_com_localizacao(falho: ScanResult, conforme: ScanResult) -> None:
    doc = json.loads(render("sarif", falho))
    jsonschema.validate(doc, SARIF_MIN_SCHEMA)
    run_ = doc["runs"][0]
    assert len(run_["results"]) == 20
    assert len(run_["tool"]["driver"]["rules"]) == 11
    regra = next(r for r in run_["tool"]["driver"]["rules"] if r["id"] == "REDE-01")
    assert regra["properties"]["security-severity"] == "9.5"
    res = next(r for r in run_["results"] if r["properties"]["recurso"] == "aws_instance.spi_gateway")
    loc = res["locations"][0]["physicalLocation"]
    assert loc == {"artifactLocation": {"uri": "lab/banco-falho/terraform/main.tf"}, "region": {"startLine": 99}}
    fps = [r["partialFingerprints"]["lastro/v1"] for r in run_["results"]]
    assert len(set(fps)) == len(fps)
    assert json.loads(render("sarif", conforme))["runs"][0]["results"] == []


def test_sarif_sem_evidencia_usa_config(root: Path) -> None:
    from lastro.runner import scan

    res = scan(root, [], "vazio", "2026-11-28", origem_config="lastro.yaml")
    results = json.loads(render("sarif", res))["runs"][0]["results"]
    assert len(results) == 9
    assert all(r["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] == "lastro.yaml" for r in results)
    assert "Sem evidência" in render("md", res)
    assert "Sem registro de teste de intrusão" in render("anual", res)


def test_rascunho_anual(falho: ScanResult) -> None:
    anual = render("anual", falho)
    assert "Banco Lab S.A. (fictício)" in anual
    assert "art. 8º, § 1º, III" in anual and "IV)" in anual and "V)" in anual
    assert "INC-2026-004" in anual
    assert "| PT-2026-03 | critica | **sem plano** | - |" in anual
    assert "[PREENCHER" in anual


def test_write_all(falho: ScanResult, tmp_path: Path) -> None:
    files = write_all(falho, list(FORMATOS), tmp_path)
    assert sorted(p.name for p in files) == sorted(FORMATOS.values())
    with pytest.raises(ValueError):
        render("pdf", falho)
