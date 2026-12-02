"""Envelope padrão das coletas e montagem do documento de entrada do OPA."""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

from lastro import __version__

FORMAT_VERSION = "1"
TIPOS = ("idp", "infra", "manual", "certificados", "mobile", "fraude_dict")

Json = dict[str, Any]


class InputError(ValueError):
    pass


def envelope(tipo: str, fonte: str, origem: str, dados: Json) -> Json:
    if tipo not in TIPOS:
        raise InputError(f"tipo de coleta desconhecido: {tipo}")
    return {
        "lastro_formato": FORMAT_VERSION,
        "lastro_versao": __version__,
        "tipo": tipo,
        "fonte": fonte,
        "origem": origem,
        "coletado_em": dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat(),
        "dados": dados,
    }


def write_json(doc: Json, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=False) + "\n")


def _merge(a: Any, b: Any) -> Any:
    if isinstance(a, dict) and isinstance(b, dict):
        merged = dict(a)
        for k, v in b.items():
            merged[k] = _merge(merged[k], v) if k in merged else v
        return merged
    if isinstance(a, list) and isinstance(b, list):
        return a + b
    return b


def build_input(envelopes: list[Json], data_referencia: str, parametros: Json | None = None) -> Json:
    """Junta as coletas num único documento ``input`` para o OPA."""
    try:
        dt.date.fromisoformat(data_referencia)
    except ValueError as exc:
        raise InputError(f"data de referência inválida: {data_referencia}") from exc
    doc: Json = {
        "meta": {"data_referencia": data_referencia, "parametros": dict(parametros or {})},
        "fontes": [],
    }
    for env in envelopes:
        if env.get("lastro_formato") != FORMAT_VERSION or env.get("tipo") not in TIPOS:
            raise InputError(f"coleta em formato desconhecido: {env.get('origem')}")
        tipo = env["tipo"]
        doc["fontes"].append({k: env[k] for k in ("tipo", "fonte", "origem", "coletado_em")})
        doc[tipo] = _merge(doc[tipo], env["dados"]) if tipo in doc else env["dados"]
    return doc


def load_input_dir(directory: Path) -> list[Json]:
    files = sorted(directory.glob("*.json"))
    if not files:
        raise InputError(f"nenhum arquivo .json de coleta em {directory}")
    envs = []
    for f in files:
        try:
            envs.append(json.loads(f.read_text()))
        except json.JSONDecodeError as exc:
            raise InputError(f"{f}: JSON inválido ({exc})") from exc
    return envs


def find_line(text: str, pattern: str) -> int | None:
    """Número da primeira linha (1-based) que casa com a regex ``pattern``."""
    m = re.search(pattern, text, flags=re.MULTILINE)
    if not m:
        return None
    return text.count("\n", 0, m.start()) + 1


def local(arquivo: str, linha: int | None) -> Json:
    loc: Json = {"arquivo": arquivo}
    if linha:
        loc["linha"] = linha
    return loc
