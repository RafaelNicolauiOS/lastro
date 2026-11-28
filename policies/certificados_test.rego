package lastro.controles.cert_01_test

import rego.v1

import data.lastro.controles.cert_01

meta := {"data_referencia": "2026-11-28", "parametros": {}}

cert_ok := {
	"arquivo": "spi.pem",
	"subject": "CN=spi.banco-lab.example",
	"serial": "1001",
	"nao_antes": "2026-01-01T00:00:00Z",
	"nao_depois": "2027-06-01T00:00:00Z",
	"revogado": false,
	"revogacao_verificada": true,
	"dono": "equipe-spi",
	"uso": "spi",
}

crl_ok := {"emissor": "CN=AC Lab", "proxima_atualizacao": "2026-12-28T00:00:00Z"}

entrada(certs, crls) := {"meta": meta, "certificados": {"certificados": certs, "crls": crls}}

test_certificado_valido_conforme if {
	count(cert_01.violacoes) == 0 with input as entrada([cert_ok], [crl_ok])
}

test_certificado_revogado_viola if {
	c := object.union(cert_ok, {"revogado": true})
	v := cert_01.violacoes with input as entrada([c], [crl_ok])
	count(v) == 1
	some x in v
	x.recurso == "certificado:spi.pem"
}

test_certificado_expirado_viola if {
	c := object.union(cert_ok, {"nao_depois": "2026-11-01T00:00:00Z"})
	count(cert_01.violacoes) == 1 with input as entrada([c], [crl_ok])
}

test_certificado_ainda_nao_valido_viola if {
	c := object.union(cert_ok, {"nao_antes": "2027-01-01T00:00:00Z"})
	count(cert_01.violacoes) == 1 with input as entrada([c], [crl_ok])
}

test_certificado_sem_dono_viola if {
	c := object.union(cert_ok, {"dono": null})
	count(cert_01.violacoes) == 1 with input as entrada([c], [crl_ok])
}

test_revogacao_nao_verificada_viola if {
	c := object.union(cert_ok, {"revogacao_verificada": false})
	count(cert_01.violacoes) == 1 with input as entrada([c], [crl_ok])
}

test_crl_desatualizada_viola if {
	crl := object.union(crl_ok, {"proxima_atualizacao": "2026-11-01T00:00:00Z"})
	v := cert_01.violacoes with input as entrada([cert_ok], [crl])
	count(v) == 1
	some x in v
	x.recurso == "crl:CN=AC Lab"
}

test_sem_certificados_e_sem_evidencia if {
	cert_01.sem_evidencia with input as {"meta": meta}
}
