package lastro.controles.integ_mob_01_test

import rego.v1

import data.lastro.controles.integ_mob_01

meta := {"data_referencia": "2026-11-28", "parametros": {}}

app_ok := {
	"app": "banco-lab-ios",
	"plataforma": "ios",
	"versao_sdk": "0.1.0",
	"assinatura_transacao": {"habilitada": true, "armazenamento_chave": "secure_enclave", "exportavel": false},
	"pinning": {"habilitado": true, "pins": ["sha256/AAAA", "sha256/BBBB"]},
	"trace_id": {"habilitado": true},
	"atestacao": {"habilitada": true, "provedor": "app_attest"},
}

entrada(apps) := {"meta": meta, "mobile": {"apps": apps}}

test_app_conforme if {
	count(integ_mob_01.violacoes) == 0 with input as entrada([app_ok])
}

test_chave_exportavel_viola if {
	a := json.patch(app_ok, [{"op": "replace", "path": "/assinatura_transacao/exportavel", "value": true}])
	count(integ_mob_01.violacoes) == 1 with input as entrada([a])
}

test_chave_em_tee_conforme if {
	a := json.patch(app_ok, [{"op": "replace", "path": "/assinatura_transacao/armazenamento_chave", "value": "tee"}])
	count(integ_mob_01.violacoes) == 0 with input as entrada([a])
}

test_chave_em_software_viola if {
	a := json.patch(app_ok, [{"op": "replace", "path": "/assinatura_transacao/armazenamento_chave", "value": "software"}])
	count(integ_mob_01.violacoes) == 1 with input as entrada([a])
}

test_sem_assinatura_viola if {
	a := json.patch(app_ok, [{"op": "replace", "path": "/assinatura_transacao/habilitada", "value": false}])
	count(integ_mob_01.violacoes) == 1 with input as entrada([a])
}

test_pinning_sem_pin_reserva_viola if {
	a := json.patch(app_ok, [{"op": "replace", "path": "/pinning/pins", "value": ["sha256/AAAA"]}])
	count(integ_mob_01.violacoes) == 1 with input as entrada([a])
}

test_sem_trace_id_e_sem_atestacao_viola if {
	a := json.patch(app_ok, [
		{"op": "replace", "path": "/trace_id/habilitado", "value": false},
		{"op": "replace", "path": "/atestacao/habilitada", "value": false},
	])
	count(integ_mob_01.violacoes) == 2 with input as entrada([a])
}

test_sem_manifesto_e_sem_evidencia if {
	integ_mob_01.sem_evidencia with input as {"meta": meta}
}

test_sem_app_declarado_nao_aplicavel if {
	m := {"data_referencia": "2026-11-28", "parametros": {"mobile_aplicavel": false}}
	integ_mob_01.nao_aplicavel with input as {"meta": m}
}
