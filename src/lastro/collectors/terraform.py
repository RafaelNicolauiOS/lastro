"""Coletor Terraform: lê arquivos HCL (.tf) ou o JSON de ``terraform show -json``.

Não exige credenciais nem deploy: a análise é estática.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import hcl2
from hcl2.utils import SerializationOptions

from lastro.normalize import Json, envelope, find_line, local

REF = re.compile(r"\$\{\s*((?:aws|data\.aws)_[a-z0-9_]+\.[A-Za-z0-9_-]+)(?:\.[A-Za-z0-9_]+)*\s*\}")
BARE_REF = re.compile(r"^((?:aws)_[a-z0-9_]+\.[A-Za-z0-9_-]+)(?:\.[A-Za-z0-9_]+)?$")
HCL_OPTS = SerializationOptions(with_comments=False, explicit_blocks=False, strip_string_quotes=True)


@dataclass
class Resource:
    tipo: str
    nome: str
    attrs: Json
    arquivo: str
    linha: int | None = None
    extra: Json = field(default_factory=dict)

    @property
    def endereco(self) -> str:
        return f"{self.tipo}.{self.nome}"

    def local(self) -> Json:
        return local(self.arquivo, self.linha)


def _unquote(s: str) -> str:
    return s[1:-1] if len(s) >= 2 and s[0] == s[-1] == '"' else s


def ref(value: Any) -> str | None:
    """'${aws_vpc.pix.id}' -> 'aws_vpc.pix'."""
    if not isinstance(value, str):
        return None
    m = REF.search(value) or BARE_REF.match(value)
    return m.group(1) if m else None


def refs(value: Any) -> list[str]:
    items = value if isinstance(value, list) else [value]
    return [r for r in (ref(v) for v in items) if r]


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _bool(value: Any, default: bool) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).lower() == "true"


def _int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _tags(attrs: Json) -> dict[str, str]:
    tags = attrs.get("tags") or {}
    if isinstance(tags, list):  # versões antigas do hcl2 devolvem lista
        tags = tags[0] if tags else {}
    return {_unquote(str(k)): str(v) for k, v in tags.items()}


# ----------------------------------------------------------------------- leitura


def read_hcl_dir(directory: Path, origem_base: str) -> list[Resource]:
    resources = []
    for tf in sorted(directory.glob("*.tf")):
        text = tf.read_text()
        parsed = hcl2.loads(text, serialization_options=HCL_OPTS)
        arquivo = f"{origem_base.rstrip('/')}/{tf.name}"
        for block in parsed.get("resource", []):
            for tipo, by_name in block.items():
                for nome, attrs in by_name.items():
                    t, n = _unquote(tipo), _unquote(nome)
                    linha = find_line(text, rf'^\s*resource\s+"{re.escape(t)}"\s+"{re.escape(n)}"')
                    resources.append(Resource(t, n, attrs, arquivo, linha))
    return resources


def _walk_modules(module: Json) -> list[Json]:
    out = list(module.get("resources") or [])
    for child in module.get("child_modules") or []:
        out.extend(_walk_modules(child))
    return out


def read_plan_json(plan: Json, origem: str) -> list[Resource]:
    """Usa planned_values + referências da configuração para valores desconhecidos."""
    expressions: dict[str, Json] = {}
    for r in (plan.get("configuration", {}).get("root_module", {}) or {}).get("resources", []):
        expressions[r["address"]] = r.get("expressions", {})
    resources = []
    for r in _walk_modules(plan.get("planned_values", {}).get("root_module", {})):
        if r.get("mode", "managed") != "managed":
            continue
        attrs = dict(r.get("values") or {})
        for attr, expr in expressions.get(r["address"], {}).items():
            references = expr.get("references") if isinstance(expr, dict) else None
            if not references:
                continue
            addrs = sorted({m.group(1) for x in references if (m := BARE_REF.match(x))})
            current = attrs.get(attr)
            if current in (None, "", []) or (isinstance(current, list) and all(v in (None, "") for v in current)):
                wrapped = [f"${{{a}.id}}" for a in addrs]
                attrs[attr] = wrapped if isinstance(current, list) else (wrapped[0] if wrapped else None)
        resources.append(Resource(r["type"], r["name"], attrs, origem))
    return resources


# ------------------------------------------------------------------- normalização


def _ingress_from_block(b: Json) -> Json:
    return {
        "de": _int(b.get("from_port"), 0),
        "ate": _int(b.get("to_port"), 65535),
        "protocolo": str(b.get("protocol", "tcp")),
        "cidrs": [str(c) for c in _as_list(b.get("cidr_blocks")) + _as_list(b.get("ipv6_cidr_blocks"))],
    }


def normalize(resources: list[Resource]) -> Json:
    by_addr = {r.endereco: r for r in resources}
    subnets = {r.endereco: ref(r.attrs.get("vpc_id")) for r in resources if r.tipo == "aws_subnet"}
    db_subnet_groups = {
        r.endereco: refs(r.attrs.get("subnet_ids")) for r in resources if r.tipo == "aws_db_subnet_group"
    }

    def vpc_of_subnets(sub_refs: list[str]) -> str | None:
        vpcs = sorted({v for s in sub_refs if (v := subnets.get(s))})
        return vpcs[0] if len(vpcs) == 1 else (",".join(vpcs) if vpcs else None)

    sgs: dict[str, Json] = {}
    for r in resources:
        if r.tipo == "aws_security_group":
            sgs[r.endereco] = {
                "endereco": r.endereco,
                "vpc": ref(r.attrs.get("vpc_id")),
                "ingress": [_ingress_from_block(b) for b in _as_list(r.attrs.get("ingress"))],
                "local": r.local(),
            }
    for r in resources:
        target = ref(r.attrs.get("security_group_id"))
        if r.tipo == "aws_security_group_rule" and r.attrs.get("type") == "ingress":
            rule = _ingress_from_block(r.attrs)
        elif r.tipo == "aws_vpc_security_group_ingress_rule":
            rule = {
                "de": _int(r.attrs.get("from_port"), 0),
                "ate": _int(r.attrs.get("to_port"), 65535),
                "protocolo": str(r.attrs.get("ip_protocol", "tcp")),
                "cidrs": [str(c) for c in _as_list(r.attrs.get("cidr_ipv4")) + _as_list(r.attrs.get("cidr_ipv6"))],
            }
        else:
            continue
        if target and target in sgs:
            sgs[target]["ingress"].append(rule)

    instancias = []
    for r in resources:
        a = r.attrs
        if r.tipo == "aws_instance":
            sub = refs(a.get("subnet_id"))
            sg_refs = refs(a.get("vpc_security_group_ids")) + refs(a.get("security_groups"))
        elif r.tipo == "aws_db_instance":
            sub = db_subnet_groups.get(ref(a.get("db_subnet_group_name")) or "", [])
            sg_refs = refs(a.get("vpc_security_group_ids"))
        elif r.tipo in ("aws_lb", "aws_alb"):
            sub = refs(a.get("subnets"))
            sg_refs = refs(a.get("security_groups"))
        else:
            continue
        instancias.append(
            {
                "endereco": r.endereco,
                "tipo": r.tipo,
                "subnets": sub,
                "vpc": vpc_of_subnets(sub),
                "security_groups": sorted(set(sg_refs)),
                "tags": _tags(a),
                "local": r.local(),
            }
        )

    return {
        "vpcs": [
            {"endereco": r.endereco, "cidr": r.attrs.get("cidr_block"), "tags": _tags(r.attrs), "local": r.local()}
            for r in resources
            if r.tipo == "aws_vpc"
        ],
        "subnets": [{"endereco": s, "vpc": v, "local": by_addr[s].local()} for s, v in sorted(subnets.items())],
        "security_groups": sorted(sgs.values(), key=lambda s: s["endereco"]),
        "instancias": sorted(instancias, key=lambda i: i["endereco"]),
        "peerings": [
            {
                "endereco": r.endereco,
                "vpc_origem": ref(r.attrs.get("vpc_id")),
                "vpc_destino": ref(r.attrs.get("peer_vpc_id")),
                "local": r.local(),
            }
            for r in resources
            if r.tipo == "aws_vpc_peering_connection"
        ],
        "log_groups": [
            {
                "endereco": r.endereco,
                "retencao_dias": _int(r.attrs.get("retention_in_days"), 0),
                "kms": bool(r.attrs.get("kms_key_id")),
                "auditoria": _tags(r.attrs).get("auditoria") == "true",
                "local": r.local(),
            }
            for r in resources
            if r.tipo == "aws_cloudwatch_log_group"
        ],
        "trilhas": [
            {
                "endereco": r.endereco,
                "logging": _bool(r.attrs.get("enable_logging"), True),
                "multi_regiao": _bool(r.attrs.get("is_multi_region_trail"), False),
                "validacao_integridade": _bool(r.attrs.get("enable_log_file_validation"), False),
                "local": r.local(),
            }
            for r in resources
            if r.tipo == "aws_cloudtrail"
        ],
    }


def collect(path: Path, origem: str) -> Json:
    """``path`` pode ser um diretório com .tf ou um arquivo JSON do terraform show."""
    if path.is_dir():
        resources = read_hcl_dir(path, origem)
        if not resources:
            raise ValueError(f"nenhum recurso Terraform encontrado em {path}")
    else:
        resources = read_plan_json(json.loads(path.read_text()), origem)
    return envelope("infra", "terraform", origem, normalize(resources))
