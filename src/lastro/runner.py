"""Orquestra coleta -> entrada normalizada -> OPA -> relatórios a partir de um lastro.yaml."""

from __future__ import annotations

import datetime as dt
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from lastro import __version__
from lastro.catalog import Control, load_catalog
from lastro.collectors import certs, dict_fraude, keycloak, manual, mobile_manifest, terraform
from lastro.engine import evaluate, summarize
from lastro.normalize import Json, build_input
from lastro.paths import relative_to_cwd

COLETORES = ("keycloak", "terraform", "manual", "certificados", "mobile_manifest", "dict")


class ConfigError(ValueError):
    pass


@dataclass
class RunConfig:
    arquivo: Path
    nome: str
    data_referencia: str
    parametros: Json = field(default_factory=dict)
    fontes: list[Json] = field(default_factory=list)


def load_config(path: Path, data_referencia: str | None = None) -> RunConfig:
    raw = yaml.safe_load(path.read_text()) or {}
    if not isinstance(raw, dict):
        raise ConfigError(f"{path}: configuração deve ser um objeto")
    ref = data_referencia or raw.get("data_referencia") or dt.date.today().isoformat()
    fontes = raw.get("fontes") or []
    for f in fontes:
        if f.get("coletor") not in COLETORES:
            raise ConfigError(f"{path}: coletor desconhecido {f.get('coletor')!r}")
    return RunConfig(
        arquivo=path,
        nome=str(raw.get("nome", path.parent.name)),
        data_referencia=str(ref),
        parametros=dict(raw.get("parametros") or {}),
        fontes=fontes,
    )


def collect_source(root: Path, base: Path, fonte: Json) -> Json:
    coletor = fonte["coletor"]
    if coletor == "keycloak":
        if "export" in fonte:
            p = base / fonte["export"]
            return keycloak.collect_export(p.read_text(), relative_to_cwd(p))
        user = os.environ.get(fonte.get("usuario_env", "LASTRO_KEYCLOAK_USER"), "")
        password = os.environ.get(fonte.get("senha_env", "LASTRO_KEYCLOAK_PASSWORD"), "")
        return keycloak.collect_online(fonte["url"], fonte["realm"], user, password)
    if coletor == "terraform":
        p = base / fonte["caminho"]
        return terraform.collect(p, relative_to_cwd(p))
    if coletor == "manual":
        p = base / fonte["arquivo"]
        return manual.collect(p.read_text(), relative_to_cwd(p))
    if coletor == "certificados":
        p = base / fonte["diretorio"]
        return certs.collect(p, relative_to_cwd(p))
    if coletor == "mobile_manifest":
        p = base / fonte["caminho"]
        return mobile_manifest.collect(p, relative_to_cwd(p), root / "schema" / "mobile-manifest.schema.json")
    if coletor == "dict":
        p = base / fonte["diretorio"]
        return dict_fraude.collect(p, relative_to_cwd(p))
    raise ConfigError(f"coletor desconhecido: {coletor}")


def collect_all(root: Path, cfg: RunConfig) -> list[Json]:
    base = cfg.arquivo.parent
    return [collect_source(root, base, f) for f in cfg.fontes]


@dataclass
class ScanResult:
    nome: str
    data_referencia: str
    resultados: list[Json]
    resumo: Json
    checklist: list[Control]
    entrada: Json
    origem_config: str | None = None

    def contexto(self) -> dict[str, Any]:
        return {
            "nome": self.nome,
            "data_referencia": self.data_referencia,
            "gerado_em": dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat(),
            "versao": __version__,
            "resumo": self.resumo,
            "resultados": self.resultados,
            "checklist": self.checklist,
            "fontes": self.entrada.get("fontes", []),
            "manual": self.entrada.get("manual", {}),
            "parametros": self.entrada.get("meta", {}).get("parametros", {}),
            "origem_config": self.origem_config,
        }


def scan(
    root: Path,
    envelopes: list[Json],
    nome: str,
    data_referencia: str,
    parametros: Json | None = None,
    origem_config: str | None = None,
) -> ScanResult:
    catalog = load_catalog(root)
    entrada = build_input(envelopes, data_referencia, parametros)
    resultados = evaluate(root, catalog, entrada)
    checklist = [c for c in catalog if c.get("situacao") != "implementado"]
    return ScanResult(nome, data_referencia, resultados, summarize(resultados), checklist, entrada, origem_config)


def run(root: Path, cfg: RunConfig) -> ScanResult:
    return scan(
        root,
        collect_all(root, cfg),
        cfg.nome,
        cfg.data_referencia,
        cfg.parametros,
        relative_to_cwd(cfg.arquivo),
    )
