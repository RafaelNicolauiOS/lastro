package lastro.controles.rede_01_test

import rego.v1

import data.lastro.controles.rede_01

meta := {"data_referencia": "2026-11-28", "parametros": {}}

sg(end, de, ate, cidrs) := {"endereco": end, "ingress": [{"de": de, "ate": ate, "protocolo": "tcp", "cidrs": cidrs}]}

inst(end, tags, sgs) := {"endereco": end, "vpc": "aws_vpc.x", "tags": tags, "security_groups": sgs}

infra(instancias, sgs) := {
	"vpcs": [],
	"instancias": instancias,
	"security_groups": sgs,
	"peerings": [],
	"log_groups": [],
	"trilhas": [],
}

test_ssh_aberto_para_internet_em_recurso_critico_viola if {
	inp := {"meta": meta, "infra": infra(
		[inst("aws_instance.spi", {"criticidade": "critica"}, ["aws_security_group.spi"])],
		[sg("aws_security_group.spi", 22, 22, ["0.0.0.0/0"])],
	)}
	v := rede_01.violacoes with input as inp
	count(v) == 1
	some x in v
	x.recurso == "aws_instance.spi"
}

test_ipv6_aberto_viola if {
	inp := {"meta": meta, "infra": infra(
		[inst("aws_instance.spi", {"criticidade": "critica"}, ["aws_security_group.spi"])],
		[sg("aws_security_group.spi", 443, 443, ["::/0"])],
	)}
	count(rede_01.violacoes) == 1 with input as inp
}

test_ambiente_pix_e_critico_por_definicao if {
	inp := {"meta": meta, "infra": infra(
		[inst("aws_instance.spi", {"ambiente": "pix"}, ["aws_security_group.spi"])],
		[sg("aws_security_group.spi", 22, 22, ["0.0.0.0/0"])],
	)}
	count(rede_01.violacoes) == 1 with input as inp
}

test_ingress_interno_conforme if {
	inp := {"meta": meta, "infra": infra(
		[inst("aws_instance.spi", {"criticidade": "critica"}, ["aws_security_group.spi"])],
		[sg("aws_security_group.spi", 22, 22, ["10.20.0.0/16"])],
	)}
	count(rede_01.violacoes) == 0 with input as inp
}

test_recurso_nao_critico_publico_nao_viola if {
	inp := {"meta": meta, "infra": infra(
		[inst("aws_lb.site", {"criticidade": "baixa"}, ["aws_security_group.site"])],
		[sg("aws_security_group.site", 443, 443, ["0.0.0.0/0"])],
	)}
	count(rede_01.violacoes) == 0 with input as inp
}

test_sem_infra_e_sem_evidencia if {
	rede_01.sem_evidencia with input as {"meta": meta}
}
