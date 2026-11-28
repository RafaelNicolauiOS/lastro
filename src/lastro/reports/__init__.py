"""Saídas: Markdown, HTML, JSON, SARIF e rascunho do relatório anual."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

from jinja2 import Environment, PackageLoader, StrictUndefined, select_autoescape

from lastro.reports import sarif

if TYPE_CHECKING:
    from lastro.runner import ScanResult

FORMATOS = {
    "md": "relatorio.md",
    "html": "relatorio.html",
    "json": "resultado.json",
    "sarif": "lastro.sarif",
    "anual": "rascunho-relatorio-anual.md",
}

ROTULO_STATUS = {
    "conforme": "Conforme",
    "nao_conforme": "Não conforme",
    "sem_evidencia": "Sem evidência",
    "nao_aplicavel": "Não aplicável",
}


def _env(autoescape: bool) -> Environment:
    env = Environment(
        loader=PackageLoader("lastro.reports", "templates"),
        autoescape=select_autoescape(["html"]) if autoescape else False,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    env.globals["rotulo"] = ROTULO_STATUS
    env.filters["artigos"] = lambda normas: "; ".join(f"{n['altera']} ({n['norma']}): {n['artigo']}" for n in normas)
    return env


def render(formato: str, resultado: ScanResult) -> str:
    ctx = resultado.contexto()
    if formato == "json":
        doc = {k: ctx[k] for k in ("nome", "data_referencia", "gerado_em", "versao", "resumo", "fontes")}
        doc["resultados"] = ctx["resultados"]
        return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if formato == "sarif":
        return json.dumps(sarif.build(resultado), ensure_ascii=False, indent=2) + "\n"
    if formato == "md":
        return _env(False).get_template("relatorio.md.j2").render(**ctx)
    if formato == "html":
        return _env(True).get_template("relatorio.html.j2").render(**ctx)
    if formato == "anual":
        return _env(False).get_template("anual.md.j2").render(**ctx)
    raise ValueError(f"formato desconhecido: {formato}")


def write_all(resultado: ScanResult, formatos: list[str], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for f in formatos:
        path = out_dir / FORMATOS[f]
        path.write_text(render(f, resultado))
        written.append(path)
    return written
