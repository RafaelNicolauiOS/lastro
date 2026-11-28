from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from lastro.cli import app
from tests.conftest import requires_opa

runner = CliRunner()


def test_version() -> None:
    r = runner.invoke(app, ["--version"])
    assert r.exit_code == 0 and r.output.startswith("lastro ")


def test_catalog_list_e_validate() -> None:
    r = runner.invoke(app, ["catalog", "list", "--tema", "pix-str", "--tipo", "automatico"])
    assert r.exit_code == 0
    assert "MFA-PIX-01" in r.output and "ISOL-PIX-01" in r.output and "REDE-01" not in r.output
    r = runner.invoke(app, ["catalog", "validate"])
    assert r.exit_code == 0 and "Catálogo válido: 25 controles" in r.output


@requires_opa
def test_fluxo_collect_scan_igual_ao_briefing(tmp_path: Path, lab_pronto: Path) -> None:
    b = "lab/banco-falho"
    inp = tmp_path / "input"
    cmds = [
        ["collect", "keycloak", "--export", f"{b}/keycloak/realm-export.json", "-o", str(inp / "idp.json")],
        ["collect", "terraform", f"{b}/terraform", "-o", str(inp / "infra.json")],
        ["collect", "manual", f"{b}/manual.yaml", "-o", str(inp / "manual.json")],
        ["collect", "certificados", f"{b}/certificados", "-o", str(inp / "certs.json")],
        ["collect", "mobile", f"{b}/mobile", "-o", str(inp / "mobile.json")],
    ]
    for c in cmds:
        r = runner.invoke(app, c)
        assert r.exit_code == 0, r.output
    out = tmp_path / "out"
    r = runner.invoke(
        app,
        [
            "scan",
            "--input",
            str(inp),
            "-f",
            "md,sarif",
            "-f",
            "json",
            "--data-referencia",
            "2026-11-28",
            "-o",
            str(out),
            "--falhar-em",
            "nao_conforme",
        ],
    )
    assert r.exit_code == 1, r.output  # há lacunas e --falhar-em pede código 1
    doc = json.loads((out / "resultado.json").read_text())
    assert doc["resumo"]["violacoes"] == 16
    assert (out / "lastro.sarif").is_file() and (out / "relatorio.md").is_file()


@requires_opa
def test_run_e_lab(tmp_path: Path, lab_pronto: Path) -> None:
    r = runner.invoke(
        app,
        [
            "run",
            "-c",
            "lab/banco-conforme/lastro.yaml",
            "-o",
            str(tmp_path),
            "-f",
            "all",
            "--falhar-em",
            "nao_conforme",
        ],
    )
    assert r.exit_code == 0, r.output
    assert "9 conforme" in r.output
    r = runner.invoke(app, ["lab", "mutate", "REDE-01", "--destino", str(tmp_path / "m")])
    assert r.exit_code == 0 and "OK: controles reprovados = ['REDE-01']" in r.output
    r = runner.invoke(app, ["lab", "scan", "banco-falho", "-o", str(tmp_path / "f")])
    assert r.exit_code == 0 and "9 não conforme" in r.output


def test_erros_de_uso(tmp_path: Path) -> None:
    assert runner.invoke(app, ["collect", "keycloak", "-o", "x.json"]).exit_code != 0
    assert runner.invoke(app, ["scan", "--input", str(tmp_path), "-f", "pdf"]).exit_code != 0
    r = runner.invoke(app, ["scan", "--input", str(tmp_path)])
    assert r.exit_code == 2 and "nenhum arquivo" in r.output
    cfg = tmp_path / "l.yaml"
    cfg.write_text("fontes: [{coletor: oraculo}]\n")
    r = runner.invoke(app, ["run", "-c", str(cfg)])
    assert r.exit_code == 2 and "coletor desconhecido" in r.output
