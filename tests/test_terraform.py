from __future__ import annotations

import json
from pathlib import Path

import pytest

from lastro.collectors import terraform


def test_hcl_do_banco_falho(root: Path) -> None:
    doc = terraform.collect(root / "lab/banco-falho/terraform", "lab/banco-falho/terraform")
    d = doc["dados"]
    inst = {i["endereco"]: i for i in d["instancias"]}
    assert inst["aws_instance.spi_gateway"]["vpc"] == "aws_vpc.pix"
    assert inst["aws_instance.pix_relatorios"]["vpc"] == "aws_vpc.corporativa"
    assert inst["aws_lb.site"]["security_groups"] == ["aws_security_group.site_publico"]
    assert inst["aws_instance.spi_gateway"]["local"] == {"arquivo": "lab/banco-falho/terraform/main.tf", "linha": 99}
    sgs = {s["endereco"]: s for s in d["security_groups"]}
    assert {"de": 22, "ate": 22, "protocolo": "tcp", "cidrs": ["0.0.0.0/0"]} in sgs["aws_security_group.spi"]["ingress"]
    assert d["peerings"][0]["vpc_origem"] == "aws_vpc.pix"
    assert d["peerings"][0]["vpc_destino"] == "aws_vpc.corporativa"
    logs = {lg["endereco"]: lg for lg in d["log_groups"]}
    assert logs["aws_cloudwatch_log_group.auditoria_spi"] == {
        **logs["aws_cloudwatch_log_group.auditoria_spi"],
        "retencao_dias": 30,
        "kms": True,
        "auditoria": True,
    }
    assert logs["aws_cloudwatch_log_group.debug_app"]["auditoria"] is False
    assert d["trilhas"][0]["validacao_integridade"] is False


def test_regras_separadas_rds_e_padroes(tmp_path: Path) -> None:
    (tmp_path / "x.tf").write_text("""
resource "aws_vpc" "v" { cidr_block = "10.0.0.0/16" }
resource "aws_subnet" "s" { vpc_id = aws_vpc.v.id }
resource "aws_security_group" "g" { vpc_id = aws_vpc.v.id }
resource "aws_security_group_rule" "r" {
  type = "ingress"
  security_group_id = aws_security_group.g.id
  from_port = 5432
  to_port = 5432
  protocol = "tcp"
  cidr_blocks = ["0.0.0.0/0"]
}
resource "aws_vpc_security_group_ingress_rule" "r6" {
  security_group_id = aws_security_group.g.id
  cidr_ipv6 = "::/0"
  from_port = 443
  to_port = 443
  ip_protocol = "tcp"
}
resource "aws_security_group_rule" "egresso" {
  type = "egress"
  security_group_id = aws_security_group.g.id
}
resource "aws_db_subnet_group" "dbs" { subnet_ids = [aws_subnet.s.id] }
resource "aws_db_instance" "db" {
  db_subnet_group_name = aws_db_subnet_group.dbs.name
  vpc_security_group_ids = [aws_security_group.g.id]
  tags = { criticidade = "critica" }
}
resource "aws_cloudtrail" "t" { name = "t" }
resource "aws_cloudwatch_log_group" "l" { name = "l" }
""")
    d = terraform.collect(tmp_path, "infra")["dados"]
    assert d["instancias"][0]["vpc"] == "aws_vpc.v"
    assert [r["cidrs"] for r in d["security_groups"][0]["ingress"]] == [["0.0.0.0/0"], ["::/0"]]
    assert d["trilhas"][0] == {
        **d["trilhas"][0],
        "logging": True,
        "multi_regiao": False,
        "validacao_integridade": False,
    }
    assert d["log_groups"][0]["retencao_dias"] == 0


def test_plan_json(tmp_path: Path) -> None:
    plan = {
        "planned_values": {
            "root_module": {
                "resources": [
                    {
                        "address": "aws_vpc.pix",
                        "mode": "managed",
                        "type": "aws_vpc",
                        "name": "pix",
                        "values": {"cidr_block": "10.1.0.0/16", "tags": {"ambiente": "pix"}},
                    },
                ],
                "child_modules": [
                    {
                        "resources": [
                            {
                                "address": "module.app.aws_subnet.a",
                                "mode": "managed",
                                "type": "aws_subnet",
                                "name": "a",
                                "values": {"vpc_id": None},
                            },
                            {
                                "address": "module.app.aws_instance.spi",
                                "mode": "managed",
                                "type": "aws_instance",
                                "name": "spi",
                                "values": {
                                    "subnet_id": None,
                                    "vpc_security_group_ids": [],
                                    "tags": {"ambiente": "pix"},
                                },
                            },
                            {"address": "data.aws_ami.x", "mode": "data", "type": "aws_ami", "name": "x", "values": {}},
                        ]
                    }
                ],
            }
        },
        "configuration": {
            "root_module": {
                "resources": [
                    {
                        "address": "module.app.aws_subnet.a",
                        "expressions": {"vpc_id": {"references": ["aws_vpc.pix.id", "aws_vpc.pix"]}},
                    },
                    {
                        "address": "module.app.aws_instance.spi",
                        "expressions": {
                            "subnet_id": {"references": ["aws_subnet.a.id", "aws_subnet.a"]},
                            "vpc_security_group_ids": {
                                "references": ["aws_security_group.s.id", "aws_security_group.s"]
                            },
                            "ami": {"constant_value": "ami-1"},
                        },
                    },
                ]
            }
        },
    }
    f = tmp_path / "plan.json"
    f.write_text(json.dumps(plan))
    d = terraform.collect(f, "plan.json")["dados"]
    # Endereços do plano são os do módulo raiz da configuração.
    assert d["vpcs"][0]["tags"] == {"ambiente": "pix"}
    assert d["instancias"][0]["security_groups"] == ["aws_security_group.s"]


def test_diretorio_vazio(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="nenhum recurso"):
        terraform.collect(tmp_path, "x")


def test_ref() -> None:
    assert terraform.ref("${aws_vpc.pix.id}") == "aws_vpc.pix"
    assert terraform.ref("aws_vpc.pix.id") == "aws_vpc.pix"
    assert terraform.ref("${var.vpc}") is None
    assert terraform.ref(3) is None
