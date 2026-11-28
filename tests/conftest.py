from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from lastro import lab

ROOT = Path(__file__).resolve().parents[1]

requires_opa = pytest.mark.skipif(shutil.which("opa") is None, reason="opa não instalado")


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def lab_pronto(root: Path) -> Path:
    """Gera a AC fictícia dos dois bancos uma vez por sessão."""
    for banco in lab.BANCOS:
        lab.prepare(root, lab.bank_dir(root, banco), force=True)
    return root / "lab"


@pytest.fixture(autouse=True)
def _cwd_raiz(monkeypatch: pytest.MonkeyPatch, root: Path) -> None:
    # Caminhos nos relatórios são relativos ao cwd, como no CI.
    monkeypatch.chdir(root)
