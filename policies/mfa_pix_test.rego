package lastro.controles.mfa_pix_01_test

import rego.v1

import data.lastro.controles.mfa_pix_01

meta := {"data_referencia": "2026-11-28", "parametros": {}}

usuario(nome, ambientes, otp, webauthn) := {
	"username": nome,
	"enabled": true,
	"ambientes_admin": ambientes,
	"mfa": {"otp": otp, "webauthn": webauthn},
}

test_admin_pix_sem_mfa_viola if {
	inp := {"meta": meta, "idp": {"users": [usuario("ana.pix", ["pix"], false, false)], "clients": []}}
	v := mfa_pix_01.violacoes with input as inp
	count(v) == 1
	some x in v
	x.recurso == "usuario:ana.pix"
}

test_admin_str_com_otp_conforme if {
	inp := {"meta": meta, "idp": {"users": [usuario("bruno.str", ["str"], true, false)], "clients": []}}
	count(mfa_pix_01.violacoes) == 0 with input as inp
}

test_admin_com_webauthn_conforme if {
	inp := {"meta": meta, "idp": {"users": [usuario("carla", ["pix", "str"], false, true)], "clients": []}}
	count(mfa_pix_01.violacoes) == 0 with input as inp
}

test_usuario_comum_sem_mfa_nao_viola if {
	inp := {"meta": meta, "idp": {
		"users": [usuario("dani", [], false, false), usuario("ana.pix", ["pix"], true, false)],
		"clients": [],
	}}
	count(mfa_pix_01.violacoes) == 0 with input as inp
}

test_admin_desativado_ignorado if {
	u := object.union(usuario("ex.admin", ["pix"], false, false), {"enabled": false})
	inp := {"meta": meta, "idp": {"users": [u, usuario("ana.pix", ["pix"], true, false)], "clients": []}}
	count(mfa_pix_01.violacoes) == 0 with input as inp
}

test_sem_idp_e_sem_evidencia if {
	mfa_pix_01.sem_evidencia with input as {"meta": meta}
}

test_sem_admin_pix_str_nao_aplicavel if {
	inp := {"meta": meta, "idp": {"users": [usuario("dani", [], false, false)], "clients": []}}
	mfa_pix_01.nao_aplicavel with input as inp
}
