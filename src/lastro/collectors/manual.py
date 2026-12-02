"""Coletor de evidências manuais (manual.yaml)."""

from __future__ import annotations

import datetime as dt
import re
from typing import Any

import yaml

from lastro.normalize import Json, envelope, find_line, local

BLOCOS_CONHECIDOS = {
    "pentest",
    "inteligencia_cibernetica",
    "incidentes",
    "continuidade",
    "varreduras",
    "instituicao",
    "procedimento_incidente_pix",
}


def _plain(value: Any) -> Any:
    """Converte datas do YAML em texto ISO para o OPA."""
    if isinstance(value, dt.datetime):
        return value.isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


def collect(text: str, origem: str) -> Json:
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{origem}: o manual.yaml deve ser um objeto")
    desconhecidos = set(data) - BLOCOS_CONHECIDOS
    if desconhecidos:
        raise ValueError(f"{origem}: blocos desconhecidos: {', '.join(sorted(desconhecidos))}")
    dados = _plain(data)
    for key, block in dados.items():
        if isinstance(block, dict):
            block["local"] = local(origem, find_line(text, rf"^{re.escape(key)}\s*:"))
        elif isinstance(block, list):
            # Itens com id (ex.: incidentes) ganham a própria linha, para o SARIF apontar o item certo.
            for item in block:
                if isinstance(item, dict) and item.get("id"):
                    item["local"] = local(origem, find_line(text, rf"^\s*-?\s*id:\s*{re.escape(str(item['id']))}\s*$"))
    return envelope("manual", "manual", origem, dados)
