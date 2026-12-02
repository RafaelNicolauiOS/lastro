"""Coletor das marcações de fraude no DICT (exports CSV do sistema que integra com o DICT).

Estrutura esperada do diretório::

    marcacoes.csv        id, data_marcacao, documento, chave_pix
    avisos.csv           marcacao_id, enviado_em, canal, informa_data, informa_revisao, canal_revisao
    pedidos_revisao.csv  marcacao_id, recebido_em, respondido_em, decisao

CPF/CNPJ e chave Pix são dados pessoais: saem daqui só como HMAC-SHA-256 com um sal. Com a variável
LASTRO_SAL_PSEUDONIMIZACAO o hash é estável entre execuções; sem ela, o sal é aleatório por execução.
"""

from __future__ import annotations

import csv
import hashlib
import hmac
import os
import secrets
from pathlib import Path

from lastro.normalize import Json, envelope, local

SAL_ENV = "LASTRO_SAL_PSEUDONIMIZACAO"
VERDADEIRO = {"true", "sim", "1", "s", "yes"}


class DictExportError(ValueError):
    pass


def _rows(path: Path, required: set[str]) -> list[tuple[int, dict[str, str]]]:
    """Linhas do CSV com o número da linha no arquivo (cabeçalho = linha 1)."""
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise DictExportError(f"{path.name}: colunas ausentes: {', '.join(sorted(missing))}")
        return [(i + 2, {k: (v or "").strip() for k, v in row.items()}) for i, row in enumerate(reader)]


def _pseudo(value: str, salt: bytes) -> str | None:
    if not value:
        return None
    return hmac.new(salt, value.encode(), hashlib.sha256).hexdigest()[:24]


def collect(directory: Path, origem: str) -> Json:
    base = origem.rstrip("/")
    marc_file = directory / "marcacoes.csv"
    if not marc_file.is_file():
        raise DictExportError(f"{marc_file} não encontrado")
    env_salt = os.environ.get(SAL_ENV)
    salt = env_salt.encode() if env_salt else secrets.token_bytes(32)

    avisos: dict[str, Json] = {}
    for _, r in _rows(directory / "avisos.csv", {"marcacao_id", "enviado_em", "canal"}):
        avisos[r["marcacao_id"]] = {
            "enviado_em": r["enviado_em"],
            "canal": r["canal"],
            "informa_data": r.get("informa_data", "").lower() in VERDADEIRO,
            "informa_revisao": r.get("informa_revisao", "").lower() in VERDADEIRO,
            "canal_revisao": r.get("canal_revisao", ""),
        }
    pedidos: dict[str, list[Json]] = {}
    for _, r in _rows(directory / "pedidos_revisao.csv", {"marcacao_id", "recebido_em"}):
        pedidos.setdefault(r["marcacao_id"], []).append(
            {
                "recebido_em": r["recebido_em"],
                "respondido_em": r.get("respondido_em") or None,
                "decisao": r.get("decisao") or None,
            }
        )

    marcacoes: list[Json] = []
    for linha, r in _rows(marc_file, {"id", "data_marcacao", "documento"}):
        marcacoes.append(
            {
                "id": r["id"],
                "data_marcacao": r["data_marcacao"],
                "documento_hash": _pseudo(r["documento"], salt),
                "chave_hash": _pseudo(r.get("chave_pix", ""), salt),
                "aviso": avisos.get(r["id"]),
                "pedidos_revisao": pedidos.get(r["id"], []),
                "local": local(f"{base}/marcacoes.csv", linha),
            }
        )
    dados = {
        "marcacoes": sorted(marcacoes, key=lambda m: str(m["id"])),
        "pseudonimizacao": "hmac-sha256 com sal estável" if env_salt else "hmac-sha256 com sal aleatório por execução",
    }
    return envelope("fraude_dict", "dict", base, dados)
