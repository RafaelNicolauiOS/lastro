"""Avalia o documento de entrada com o OPA. Toda decisão vem das políticas Rego."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

from lastro.catalog import FONTE_PARA_TIPO, Control, package_name

Json = dict[str, Any]

STATUS_CONFORME = "conforme"
STATUS_NAO_CONFORME = "nao_conforme"
STATUS_SEM_EVIDENCIA = "sem_evidencia"
STATUS_NAO_APLICAVEL = "nao_aplicavel"
STATUS_FALHA = (STATUS_NAO_CONFORME, STATUS_SEM_EVIDENCIA)


class EngineError(RuntimeError):
    pass


def opa_binary() -> str:
    exe = os.environ.get("LASTRO_OPA") or shutil.which("opa")
    if not exe:
        raise EngineError(
            "OPA não encontrado. Instale com 'brew install opa' ou veja "
            "https://www.openpolicyagent.org/docs/#running-opa"
        )
    return exe


def run_opa(policies_dir: Path, input_doc: Json) -> Json:
    """Roda ``opa eval`` uma vez para todos os pacotes ``data.lastro.controles``."""
    cmd = [
        opa_binary(),
        "eval",
        "--format=json",
        "--fail-defined=false",
        "--stdin-input",
        "--ignore=*_test.rego",
        "--data",
        str(policies_dir),
        "data.lastro.controles",
    ]
    proc = subprocess.run(cmd, input=json.dumps(input_doc), capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise EngineError(f"opa eval falhou: {proc.stderr.strip() or proc.stdout.strip()}")
    out = json.loads(proc.stdout)
    if "errors" in out:
        raise EngineError(f"opa eval retornou erros: {out['errors']}")
    try:
        value = out["result"][0]["expressions"][0]["value"]
    except (KeyError, IndexError) as exc:
        raise EngineError("nenhum pacote data.lastro.controles foi avaliado") from exc
    if not isinstance(value, dict):
        raise EngineError("resultado inesperado do OPA")
    return value


def decide_status(pkg: Json) -> str:
    """Mapeia as regras do pacote para o status (ordem de precedência fixa)."""
    if pkg.get("nao_aplicavel") is True:
        return STATUS_NAO_APLICAVEL
    if pkg.get("sem_evidencia") is True:
        return STATUS_SEM_EVIDENCIA
    if pkg.get("violacoes"):
        return STATUS_NAO_CONFORME
    return STATUS_CONFORME


def _evidencia_usada(control: Control, input_doc: Json) -> list[str]:
    tipos = {FONTE_PARA_TIPO[f] for f in control.get("fontes", []) if f in FONTE_PARA_TIPO}
    return sorted(f"{f['fonte']}:{f['origem']}" for f in input_doc.get("fontes", []) if f["tipo"] in tipos)


def with_vigencias(input_doc: Json, catalog: list[Control]) -> Json:
    """Copia do documento com input.meta.vigencias = {pacote: vigente_desde} dos controles."""
    vig = {package_name(c["id"]): str(c["vigente_desde"]) for c in catalog if c.get("vigente_desde")}
    return {**input_doc, "meta": {**input_doc.get("meta", {}), "vigencias": vig}}


def evaluate(root: Path, catalog: list[Control], input_doc: Json) -> list[Json]:
    """Resultado por controle implementado, no formato da seção 10 do briefing."""
    input_doc = with_vigencias(input_doc, catalog)
    pkgs = run_opa(root / "policies", input_doc)
    results = []
    for control in catalog:
        if control.get("situacao") != "implementado":
            continue
        name = package_name(control["id"])
        if name not in pkgs:
            raise EngineError(f"pacote lastro.controles.{name} não foi encontrado nas políticas")
        pkg = pkgs[name]
        violacoes = sorted(pkg.get("violacoes") or [], key=lambda v: (v.get("recurso", ""), v.get("mensagem", "")))
        results.append(
            {
                "id": control["id"],
                "titulo": control["titulo"],
                "tema": control.get("tema"),
                "tipo": control["tipo"],
                "severidade": control["severidade"],
                "status": decide_status(pkg),
                "violacoes": violacoes,
                "normas": control["normas"],
                "evidencia_usada": _evidencia_usada(control, input_doc),
                "evidencia_esperada": control["evidencia"],
                "arquivo_controle": control.get("_arquivo"),
                "vigente_desde": control.get("vigente_desde"),
                "motivo": pkg.get("motivo"),
            }
        )
    return results


def summarize(results: list[Json]) -> Json:
    resumo = {s: 0 for s in (STATUS_CONFORME, STATUS_NAO_CONFORME, STATUS_SEM_EVIDENCIA, STATUS_NAO_APLICAVEL)}
    for r in results:
        resumo[r["status"]] += 1
    resumo["total"] = len(results)
    resumo["violacoes"] = sum(len(r["violacoes"]) for r in results)
    return resumo
