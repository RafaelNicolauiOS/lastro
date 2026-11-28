"""Localiza a raiz com catálogo, schema e políticas."""

from __future__ import annotations

import os
from pathlib import Path

MARKER = Path("schema") / "control.schema.json"


class RootNotFoundError(RuntimeError):
    pass


def find_root(start: Path | None = None) -> Path:
    """Procura a raiz do Lastro.

    Ordem: variável LASTRO_HOME, diretórios acima de ``start`` (ou do cwd),
    diretórios acima do pacote instalado e, por fim, o bundle empacotado.
    """
    env = os.environ.get("LASTRO_HOME")
    if env:
        root = Path(env).resolve()
        if (root / MARKER).is_file():
            return root
        raise RootNotFoundError(f"LASTRO_HOME={env} não contém {MARKER}")

    here = Path(__file__).resolve().parent
    candidates = [(start or Path.cwd()).resolve(), here]
    for base in candidates:
        for d in (base, *base.parents):
            if (d / MARKER).is_file():
                return d
    bundle = here / "_bundle"
    if (bundle / MARKER).is_file():
        return bundle
    raise RootNotFoundError("Não encontrei schema/control.schema.json; defina LASTRO_HOME")


def relative_to_cwd(path: Path) -> str:
    """Caminho relativo ao diretório atual (POSIX) quando possível; usado no SARIF."""
    p = path.resolve()
    try:
        return p.relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return p.as_posix()
