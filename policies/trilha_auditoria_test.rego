package lastro.controles.log_01_test

import rego.v1

import data.lastro.controles.log_01

meta := {"data_referencia": "2026-11-28", "parametros": {"log_retencao_minima_dias": 365}}

trilha_ok := {
	"endereco": "aws_cloudtrail.principal",
	"logging": true,
	"multi_regiao": true,
	"validacao_integridade": true,
}

lg(end, dias, kms) := {"endereco": end, "retencao_dias": dias, "kms": kms, "auditoria": true}

infra(trilhas, lgs) := {
	"vpcs": [],
	"instancias": [],
	"security_groups": [],
	"peerings": [],
	"trilhas": trilhas,
	"log_groups": lgs,
}

test_tudo_conforme if {
	inp := {"meta": meta, "infra": infra([trilha_ok], [lg("aws_cloudwatch_log_group.spi", 400, true)])}
	count(log_01.violacoes) == 0 with input as inp
}

test_retencao_zero_e_infinita_e_conforme if {
	inp := {"meta": meta, "infra": infra([trilha_ok], [lg("aws_cloudwatch_log_group.spi", 0, true)])}
	count(log_01.violacoes) == 0 with input as inp
}

test_retencao_curta_viola if {
	inp := {"meta": meta, "infra": infra([trilha_ok], [lg("aws_cloudwatch_log_group.spi", 7, true)])}
	v := log_01.violacoes with input as inp
	count(v) == 1
	some x in v
	x.recurso == "aws_cloudwatch_log_group.spi"
}

test_retencao_respeita_parametro if {
	m := {"data_referencia": "2026-11-28", "parametros": {"log_retencao_minima_dias": 30}}
	inp := {"meta": m, "infra": infra([trilha_ok], [lg("aws_cloudwatch_log_group.spi", 90, true)])}
	count(log_01.violacoes) == 0 with input as inp
}

test_log_sem_kms_viola if {
	inp := {"meta": meta, "infra": infra([trilha_ok], [lg("aws_cloudwatch_log_group.spi", 400, false)])}
	count(log_01.violacoes) == 1 with input as inp
}

test_log_que_nao_e_auditoria_ignorado if {
	l := object.union(lg("aws_cloudwatch_log_group.debug", 1, false), {"auditoria": false})
	inp := {"meta": meta, "infra": infra([trilha_ok], [l])}
	count(log_01.violacoes) == 0 with input as inp
}

test_sem_trilha_viola if {
	inp := {"meta": meta, "infra": infra([], [])}
	v := log_01.violacoes with input as inp
	count(v) == 1
	some x in v
	x.recurso == "cloudtrail"
}

test_trilha_desligada_ou_sem_validacao_viola if {
	t := object.union(trilha_ok, {"logging": false, "validacao_integridade": false})
	inp := {"meta": meta, "infra": infra([t], [])}
	count(log_01.violacoes) == 3 with input as inp
}

test_sem_infra_e_sem_evidencia if {
	log_01.sem_evidencia with input as {"meta": meta}
}
