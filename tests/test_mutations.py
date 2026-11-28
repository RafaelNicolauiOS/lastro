"""Teste de mutação: cada script quebra UM controle e só ele pode falhar."""

from __future__ import annotations

from pathlib import Path

import pytest

from lastro import lab
from lastro.catalog import load_catalog
from lastro.engine import STATUS_FALHA
from lastro.runner import load_config, run
from tests.conftest import ROOT, requires_opa

MUTAVEIS = [c["id"] for c in load_catalog(ROOT) if c.get("mutacao")]


@pytest.mark.lab
@requires_opa
@pytest.mark.parametrize("control_id", MUTAVEIS)
def test_mutacao_quebra_so_o_proprio_controle(control_id: str, root: Path, lab_pronto: Path, tmp_path: Path) -> None:
    alvo = lab.mutate(root, control_id, tmp_path / control_id)
    res = run(root, load_config(alvo / "lastro.yaml"))
    reprovados = sorted(r["id"] for r in res.resultados if r["status"] in STATUS_FALHA)
    assert reprovados == [control_id]


def test_todo_controle_implementado_tem_mutacao() -> None:
    implementados = {c["id"] for c in load_catalog(ROOT) if c.get("situacao") == "implementado"}
    assert implementados == set(MUTAVEIS)


def test_mutacao_de_controle_inexistente(root: Path) -> None:
    with pytest.raises(lab.LabError, match="não existe"):
        lab.mutation_for(root, "NAO-EXISTE-01")
    with pytest.raises(lab.LabError, match="não tem mutação"):
        lab.mutation_for(root, "CTRL-MIN-01")
    with pytest.raises(lab.LabError, match="desconhecido"):
        lab.bank_dir(root, "banco-real")
