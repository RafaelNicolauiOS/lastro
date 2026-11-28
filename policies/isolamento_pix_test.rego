package lastro.controles.isol_pix_01_test

import rego.v1

import data.lastro.controles.isol_pix_01

meta := {"data_referencia": "2026-11-28", "parametros": {}}

vpcs := [
	{"endereco": "aws_vpc.pix", "tags": {"ambiente": "pix"}},
	{"endereco": "aws_vpc.compartilhada", "tags": {"ambiente": "corporativo"}},
]

inst(end, vpc, ambiente) := {"endereco": end, "vpc": vpc, "tags": {"ambiente": ambiente}, "security_groups": []}

infra(instancias, peerings) := {
	"vpcs": vpcs,
	"instancias": instancias,
	"security_groups": [],
	"peerings": peerings,
	"log_groups": [],
	"trilhas": [],
}

test_pix_em_vpc_dedicada_conforme if {
	inp := {"meta": meta, "infra": infra(
		[inst("aws_instance.spi", "aws_vpc.pix", "pix"), inst("aws_instance.erp", "aws_vpc.compartilhada", "corporativo")],
		[],
	)}
	count(isol_pix_01.violacoes) == 0 with input as inp
}

test_pix_em_vpc_compartilhada_viola if {
	inp := {"meta": meta, "infra": infra([inst("aws_instance.spi", "aws_vpc.compartilhada", "pix")], [])}
	v := isol_pix_01.violacoes with input as inp
	count(v) == 1
	some x in v
	x.recurso == "aws_instance.spi"
}

test_recurso_nao_pix_dentro_da_vpc_pix_viola if {
	inp := {"meta": meta, "infra": infra(
		[inst("aws_instance.spi", "aws_vpc.pix", "pix"), inst("aws_instance.erp", "aws_vpc.pix", "corporativo")],
		[],
	)}
	v := isol_pix_01.violacoes with input as inp
	count(v) == 1
	some x in v
	x.recurso == "aws_instance.erp"
}

test_peering_da_vpc_pix_viola if {
	p := {"endereco": "aws_vpc_peering_connection.atalho", "vpc_origem": "aws_vpc.pix", "vpc_destino": "aws_vpc.compartilhada"}
	inp := {"meta": meta, "infra": infra([inst("aws_instance.spi", "aws_vpc.pix", "pix")], [p])}
	v := isol_pix_01.violacoes with input as inp
	count(v) == 1
	some x in v
	x.recurso == "aws_vpc_peering_connection.atalho"
}

test_sem_infra_e_sem_evidencia if {
	isol_pix_01.sem_evidencia with input as {"meta": meta}
}

test_sem_recurso_pix_nao_aplicavel if {
	inp := {"meta": meta, "infra": infra([inst("aws_instance.erp", "aws_vpc.compartilhada", "corporativo")], [])}
	isol_pix_01.nao_aplicavel with input as inp
}
