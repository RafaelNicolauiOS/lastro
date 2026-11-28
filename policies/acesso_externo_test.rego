package lastro.controles.acesso_ext_01_test

import rego.v1

import data.lastro.controles.acesso_ext_01

meta := {"data_referencia": "2026-11-28", "parametros": {}}

cliente(id, externo, mfa) := {
	"client_id": id,
	"enabled": true,
	"acesso_externo": externo,
	"fluxo_browser": "browser",
	"fluxo_exige_mfa": mfa,
}

test_vpn_sem_mfa_viola if {
	inp := {"meta": meta, "idp": {"users": [], "clients": [cliente("vpn", true, false)]}}
	v := acesso_ext_01.violacoes with input as inp
	count(v) == 1
	some x in v
	x.recurso == "client:vpn"
}

test_vpn_com_mfa_conforme if {
	inp := {"meta": meta, "idp": {"users": [], "clients": [cliente("vpn", true, true)]}}
	count(acesso_ext_01.violacoes) == 0 with input as inp
}

test_cliente_interno_sem_mfa_nao_viola if {
	inp := {"meta": meta, "idp": {"users": [], "clients": [cliente("intranet", false, false), cliente("vpn", true, true)]}}
	count(acesso_ext_01.violacoes) == 0 with input as inp
}

test_cliente_externo_desativado_ignorado if {
	c := object.union(cliente("portal-antigo", true, false), {"enabled": false})
	inp := {"meta": meta, "idp": {"users": [], "clients": [c, cliente("vpn", true, true)]}}
	count(acesso_ext_01.violacoes) == 0 with input as inp
}

test_sem_idp_e_sem_evidencia if {
	acesso_ext_01.sem_evidencia with input as {"meta": meta}
}

test_sem_cliente_externo_nao_aplicavel if {
	inp := {"meta": meta, "idp": {"users": [], "clients": [cliente("intranet", false, false)]}}
	acesso_ext_01.nao_aplicavel with input as inp
}
