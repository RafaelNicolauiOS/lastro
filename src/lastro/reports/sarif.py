"""SARIF 2.1.0 para o GitHub Code Scanning."""

from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING, Any

from lastro import __version__

if TYPE_CHECKING:
    from lastro.runner import ScanResult

Json = dict[str, Any]

NIVEL = {"critica": "error", "alta": "error", "media": "warning", "baixa": "note"}
SECURITY_SEVERITY = {"critica": "9.5", "alta": "8.0", "media": "5.5", "baixa": "3.0"}
INFO_URI = "https://github.com/RafaelNicolauiOS/lastro"


def _rule(r: Json) -> Json:
    artigos = "; ".join(f"{n['altera']}: {n['artigo']}" for n in r["normas"])
    return {
        "id": r["id"],
        "name": r["id"].replace("-", ""),
        "shortDescription": {"text": r["titulo"]},
        "fullDescription": {"text": f"{r['titulo']}. Base normativa: {artigos}."},
        "help": {
            "text": f"Evidência esperada: {r['evidencia_esperada']}",
            "markdown": f"**Base normativa:** {artigos}\n\n**Evidência esperada:** {r['evidencia_esperada']}",
        },
        "defaultConfiguration": {"level": NIVEL[r["severidade"]]},
        "properties": {
            "tags": ["compliance", "bcb", r.get("tema") or "geral", r["tipo"]],
            "security-severity": SECURITY_SEVERITY[r["severidade"]],
            "precision": "high",
        },
    }


def _location(arquivo: str | None, linha: int | None) -> list[Json]:
    if not arquivo or "://" in arquivo:
        return []
    region = {"startLine": int(linha)} if linha else {"startLine": 1}
    return [{"physicalLocation": {"artifactLocation": {"uri": arquivo}, "region": region}}]


def _fingerprint(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:32]


def build(resultado: ScanResult) -> Json:
    rules = [_rule(r) for r in resultado.resultados]
    index = {r["id"]: i for i, r in enumerate(resultado.resultados)}
    fallback = resultado.origem_config
    results = []
    for r in resultado.resultados:
        if r["status"] == "nao_conforme":
            for v in r["violacoes"]:
                loc = v.get("local") or {}
                locations = _location(loc.get("arquivo"), loc.get("linha")) or _location(fallback, 1)
                results.append(
                    {
                        "ruleId": r["id"],
                        "ruleIndex": index[r["id"]],
                        "level": NIVEL[r["severidade"]],
                        "message": {"text": f"[{r['id']}] {v['mensagem']}"},
                        "locations": locations,
                        "partialFingerprints": {"lastro/v1": _fingerprint(r["id"], v["recurso"])},
                        "properties": {"recurso": v["recurso"], "status": r["status"]},
                    }
                )
        elif r["status"] == "sem_evidencia":
            results.append(
                {
                    "ruleId": r["id"],
                    "ruleIndex": index[r["id"]],
                    "level": NIVEL[r["severidade"]],
                    "message": {
                        "text": f"[{r['id']}] Sem evidência para avaliar o controle. "
                        f"Esperado: {r['evidencia_esperada']}"
                    },
                    "locations": _location(fallback, 1),
                    "partialFingerprints": {"lastro/v1": _fingerprint(r["id"], "sem_evidencia")},
                    "properties": {"status": r["status"]},
                }
            )
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "Lastro",
                        "semanticVersion": __version__,
                        "informationUri": INFO_URI,
                        "rules": rules,
                    }
                },
                "automationDetails": {"id": f"lastro/{resultado.nome}/"},
                "results": results,
            }
        ],
    }
