"""Coletor do manifesto de segurança gerado pelo SDK Lastro Mobile (Parte C)."""

from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator

from lastro.normalize import Json, envelope, find_line, local


class ManifestError(ValueError):
    pass


def collect(path: Path, origem: str, schema_path: Path) -> Json:
    """``path`` é um manifesto .json ou um diretório com vários."""
    schema = json.loads(schema_path.read_text())
    validator = Draft202012Validator(schema)
    files = sorted(path.glob("*.json")) if path.is_dir() else [path]
    if not files:
        raise ManifestError(f"nenhum manifesto em {path}")
    apps = []
    for f in files:
        text = f.read_text()
        doc = json.loads(text)
        errs = sorted(validator.iter_errors(doc), key=lambda e: list(e.path))
        if errs:
            raise ManifestError(f"{f.name}: manifesto inválido: {errs[0].message}")
        arquivo = f"{origem.rstrip('/')}/{f.name}" if path.is_dir() else origem
        app = {k: v for k, v in doc.items() if k != "$schema"}
        app["local"] = local(arquivo, find_line(text, r'"app"\s*:'))
        apps.append(app)
    return envelope("mobile", "mobile_manifest", origem, {"apps": apps})
