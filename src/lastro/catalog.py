"""Leitura e validação do catálogo normativo (controls/**/*.yaml)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator, FormatChecker

Control = dict[str, Any]

FONTE_PARA_TIPO = {
    "keycloak": "idp",
    "okta": "idp",
    "entra": "idp",
    "terraform": "infra",
    "localstack": "infra",
    "aws": "infra",
    "manual": "manual",
    "ca-lab": "certificados",
    "inventario": "certificados",
    "mobile_manifest": "mobile",
    "dict": "fraude_dict",
}


@dataclass(frozen=True)
class CatalogError:
    arquivo: str
    mensagem: str

    def __str__(self) -> str:
        return f"{self.arquivo}: {self.mensagem}"


def package_name(control_id: str) -> str:
    """MFA-PIX-01 -> mfa_pix_01 (pacote Rego lastro.controles.<nome>)."""
    return control_id.lower().replace("-", "_")


def control_files(root: Path) -> list[Path]:
    return sorted((root / "controls").glob("*/*.yaml"))


def load_catalog(root: Path) -> list[Control]:
    controls = []
    for f in control_files(root):
        data = yaml.safe_load(f.read_text())
        data["_arquivo"] = f.relative_to(root).as_posix()
        controls.append(data)
    return sorted(controls, key=lambda c: c["id"])


def _validator(root: Path) -> Draft202012Validator:
    schema = json.loads((root / "schema" / "control.schema.json").read_text())
    return Draft202012Validator(schema, format_checker=FormatChecker())


def validate_catalog(root: Path) -> list[CatalogError]:
    """Valida schema e as regras do projeto. Lista vazia = catálogo válido."""
    errors: list[CatalogError] = []
    validator = _validator(root)
    seen: dict[str, str] = {}
    for f in control_files(root):
        rel = f.relative_to(root).as_posix()
        try:
            data = yaml.safe_load(f.read_text())
        except yaml.YAMLError as exc:
            errors.append(CatalogError(rel, f"YAML inválido: {exc}"))
            continue
        if not isinstance(data, dict):
            errors.append(CatalogError(rel, "o arquivo deve conter um objeto YAML"))
            continue
        for err in sorted(validator.iter_errors(data), key=lambda e: list(e.path)):
            where = "/".join(str(p) for p in err.path) or "(raiz)"
            errors.append(CatalogError(rel, f"{where}: {err.message}"))
        cid = data.get("id")
        if not isinstance(cid, str):
            continue
        if cid in seen:
            errors.append(CatalogError(rel, f"id {cid} duplicado (também em {seen[cid]})"))
        seen[cid] = rel
        if f.stem != cid:
            errors.append(CatalogError(rel, f"nome do arquivo deve ser {cid}.yaml"))
        if data.get("tema") and f.parent.name != data["tema"]:
            errors.append(CatalogError(rel, f"tema {data['tema']} difere da pasta {f.parent.name}"))
        errors.extend(_check_artifacts(root, rel, data))
    return errors


def _check_artifacts(root: Path, rel: str, data: Control) -> list[CatalogError]:
    errors = []
    politica = data.get("politica")
    if politica:
        pol = root / politica
        test = pol.with_name(pol.stem + "_test.rego")
        if not pol.is_file():
            errors.append(CatalogError(rel, f"política {politica} não existe"))
        else:
            pkg = f"package lastro.controles.{package_name(data['id'])}"
            if pkg not in pol.read_text():
                errors.append(CatalogError(rel, f"{politica} deve declarar '{pkg}'"))
            if data.get("vigente_desde") and "lib.nao_vigente(" not in pol.read_text():
                errors.append(CatalogError(rel, f"vigente_desde exige lib.nao_vigente(...) em {politica}"))
        if not test.is_file():
            errors.append(CatalogError(rel, f"teste {test.relative_to(root)} não existe"))
    mutacao = data.get("mutacao")
    # O bundle instalado (pip) não traz o laboratório; a mutação só é conferida no repositório.
    if mutacao and (root / "lab").is_dir() and not (root / mutacao).is_file():
        errors.append(CatalogError(rel, f"mutação {mutacao} não existe"))
    for fonte in data.get("fontes", []):
        if data.get("situacao") == "implementado" and fonte not in FONTE_PARA_TIPO:
            errors.append(CatalogError(rel, f"fonte '{fonte}' não tem coletor conhecido"))
    return errors


def filter_catalog(
    controls: list[Control],
    tema: str | None = None,
    tipo: str | None = None,
    situacao: str | None = None,
) -> list[Control]:
    return [
        c
        for c in controls
        if (tema is None or c.get("tema") == tema)
        and (tipo is None or c.get("tipo") == tipo)
        and (situacao is None or c.get("situacao") == situacao)
    ]
