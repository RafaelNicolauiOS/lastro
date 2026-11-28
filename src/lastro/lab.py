"""Laboratório: bancos fictícios, mutações e Docker Compose."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from lastro.catalog import load_catalog

BANCOS = ("banco-conforme", "banco-falho")
IGNORAR_NA_COPIA = shutil.ignore_patterns(".work", "__pycache__")


class LabError(RuntimeError):
    pass


def bank_dir(root: Path, banco: str) -> Path:
    d = root / "lab" / banco
    if not (d / "lastro.yaml").is_file():
        raise LabError(f"banco de laboratório desconhecido: {banco}")
    return d


def _run(cmd: list[str], root: Path) -> None:
    env = {**os.environ, "PYTHON": sys.executable, "LASTRO_HOME": str(root)}
    proc = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise LabError(f"{' '.join(cmd)} falhou:\n{proc.stdout}{proc.stderr}")


def certs_ready(banco_dir: Path) -> bool:
    return (banco_dir / "certificados" / ".privado" / "ac-lab.key").is_file()


def prepare(root: Path, banco_dir: Path, force: bool = False) -> None:
    """Gera a AC fictícia e os certificados do banco (não versionados)."""
    if certs_ready(banco_dir) and not force:
        return
    _run([sys.executable, str(root / "lab" / "ca" / "gerar_ca.py"), "gerar", "--banco", str(banco_dir)], root)


def mutation_for(root: Path, control_id: str) -> Path:
    for c in load_catalog(root):
        if c["id"] == control_id:
            if not c.get("mutacao"):
                raise LabError(f"{control_id} não tem mutação no catálogo")
            return root / str(c["mutacao"])
    raise LabError(f"controle {control_id} não existe no catálogo")


def mutate(root: Path, control_id: str, destino: Path) -> Path:
    """Copia o banco conforme para ``destino`` e quebra apenas ``control_id``."""
    script = mutation_for(root, control_id)
    origem = bank_dir(root, "banco-conforme")
    prepare(root, origem)
    if destino.exists():
        shutil.rmtree(destino)
    shutil.copytree(origem, destino, ignore=IGNORAR_NA_COPIA)
    _run(["bash", str(script), str(destino)], root)
    return destino


def compose(root: Path, *args: str) -> None:
    if not shutil.which("docker"):
        raise LabError("Docker não encontrado: 'lastro lab up' precisa do Docker Compose")
    subprocess.run(
        ["docker", "compose", "-f", str(root / "lab" / "docker-compose.yml"), *args],
        cwd=root,
        check=True,
    )
