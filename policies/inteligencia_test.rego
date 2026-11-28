package lastro.controles.intel_01_test

import rego.v1

import data.lastro.controles.intel_01

meta := {"data_referencia": "2026-11-28", "parametros": {"intel_sla_alerta_dias": 30}}

intel_ok := {
	"fornecedor": "Fornecedor Fictício de Inteligência",
	"contrato": {"inicio": "2026-01-01", "fim": "2027-12-31"},
	"escopo": ["internet", "deep_web", "dark_web", "grupos_privados"],
	"alertas": [
		{"id": "A-1", "recebido_em": "2026-09-01", "status": "tratado", "tratado_em": "2026-09-03"},
		{"id": "A-2", "recebido_em": "2026-11-20", "status": "em_tratamento"},
	],
}

entrada(i) := {"meta": meta, "manual": {"inteligencia_cibernetica": i}}

test_inteligencia_conforme if {
	count(intel_01.violacoes) == 0 with input as entrada(intel_ok)
}

test_contrato_vencido_viola if {
	i := object.union(intel_ok, {"contrato": {"inicio": "2024-01-01", "fim": "2025-12-31"}})
	count(intel_01.violacoes) == 1 with input as entrada(i)
}

test_escopo_sem_dark_web_viola if {
	i := object.union(intel_ok, {"escopo": ["internet", "deep_web", "grupos_privados"]})
	v := intel_01.violacoes with input as entrada(i)
	count(v) == 1
	some x in v
	contains(x.mensagem, "dark_web")
}

test_alerta_aberto_fora_do_sla_viola if {
	alertas := array.concat(intel_ok.alertas, [{"id": "A-3", "recebido_em": "2026-08-01", "status": "aberto"}])
	i := object.union(intel_ok, {"alertas": alertas})
	v := intel_01.violacoes with input as entrada(i)
	count(v) == 1
	some x in v
	x.recurso == "alerta:A-3"
}

test_sem_evidencia if {
	intel_01.sem_evidencia with input as {"meta": meta, "manual": {}}
}
