package lastro.controles.fraude_dict_01_test

import rego.v1

import data.lastro.controles.fraude_dict_01

params := {"dict_aviso_prazo_dias": 2, "dict_revisao_prazo_dias": 7}

meta(ref) := {"data_referencia": ref, "parametros": params, "vigencias": {"fraude_dict_01": "2027-02-01"}}

aviso_ok := {
	"enviado_em": "2027-03-02",
	"canal": "app",
	"informa_data": true,
	"informa_revisao": true,
	"canal_revisao": "app > Ajuda > Revisão de marcação",
}

marcacao(id, quando, aviso, pedidos) := {
	"id": id,
	"data_marcacao": quando,
	"documento_hash": "h",
	"aviso": aviso,
	"pedidos_revisao": pedidos,
}

entrada(ref, marcacoes) := {"meta": meta(ref), "fraude_dict": {"marcacoes": marcacoes}}

test_marcacao_com_aviso_completo_conforme if {
	inp := entrada("2027-03-31", [marcacao("M-1", "2027-03-01", aviso_ok, [])])
	count(fraude_dict_01.violacoes) == 0 with input as inp
}

test_marcacao_sem_aviso_viola if {
	inp := entrada("2027-03-31", [marcacao("M-1", "2027-03-01", null, [])])
	v := fraude_dict_01.violacoes with input as inp
	count(v) == 1
	some x in v
	x.recurso == "marcacao:M-1"
}

test_aviso_sem_canal_de_revisao_viola if {
	a := object.union(aviso_ok, {"canal_revisao": ""})
	inp := entrada("2027-03-31", [marcacao("M-1", "2027-03-01", a, [])])
	v := fraude_dict_01.violacoes with input as inp
	count(v) == 1
	some x in v
	contains(x.mensagem, "canal")
}

test_aviso_sem_data_e_sem_revisao_gera_uma_violacao_com_os_dois_itens if {
	a := object.union(aviso_ok, {"informa_data": false, "informa_revisao": false})
	inp := entrada("2027-03-31", [marcacao("M-1", "2027-03-01", a, [])])
	v := fraude_dict_01.violacoes with input as inp
	count(v) == 1
	some x in v
	contains(x.mensagem, "data da marcação")
	contains(x.mensagem, "possibilidade de revisão")
}

test_aviso_atrasado_viola if {
	a := object.union(aviso_ok, {"enviado_em": "2027-03-10"})
	inp := entrada("2027-03-31", [marcacao("M-1", "2027-03-01", a, [])])
	count(fraude_dict_01.violacoes) == 1 with input as inp
}

test_sem_parametro_de_prazo_nao_avalia_atraso if {
	a := object.union(aviso_ok, {"enviado_em": "2027-03-20"})
	inp := {
		"meta": {"data_referencia": "2027-03-31", "parametros": {}, "vigencias": {"fraude_dict_01": "2027-02-01"}},
		"fraude_dict": {"marcacoes": [marcacao("M-1", "2027-03-01", a, [])]},
	}
	count(fraude_dict_01.violacoes) == 0 with input as inp
}

test_pedido_de_revisao_sem_resposta_alem_do_prazo_viola if {
	p := [{"recebido_em": "2027-03-05", "respondido_em": null}]
	inp := entrada("2027-03-31", [marcacao("M-1", "2027-03-01", aviso_ok, p)])
	v := fraude_dict_01.violacoes with input as inp
	count(v) == 1
	some x in v
	x.recurso == "revisao:M-1"
}

test_pedido_respondido_tarde_viola if {
	p := [{"recebido_em": "2027-03-05", "respondido_em": "2027-03-20"}]
	inp := entrada("2027-03-31", [marcacao("M-1", "2027-03-01", aviso_ok, p)])
	count(fraude_dict_01.violacoes) == 1 with input as inp
}

test_pedido_recente_ainda_no_prazo_conforme if {
	p := [{"recebido_em": "2027-03-28", "respondido_em": null}]
	inp := entrada("2027-03-31", [marcacao("M-1", "2027-03-01", aviso_ok, p)])
	count(fraude_dict_01.violacoes) == 0 with input as inp
}

test_marcacao_anterior_a_vigencia_nao_conta if {
	inp := entrada("2027-03-31", [marcacao("M-0", "2027-01-20", null, [])])
	count(fraude_dict_01.violacoes) == 0 with input as inp
}

test_antes_da_vigencia_e_nao_aplicavel if {
	inp := entrada("2026-12-02", [])
	fraude_dict_01.nao_aplicavel with input as inp
	fraude_dict_01.motivo == "ainda não exigível: vigência a partir de 2027-02-01" with input as inp
}

test_instituicao_fora_do_pix_e_nao_aplicavel if {
	m := {"data_referencia": "2027-03-31", "parametros": {"participante_pix": false}, "vigencias": {}}
	fraude_dict_01.nao_aplicavel with input as {"meta": m}
}

test_sem_export_do_dict_e_sem_evidencia if {
	fraude_dict_01.sem_evidencia with input as {"meta": meta("2027-03-31")}
}

test_export_sem_marcacoes_e_conforme if {
	inp := entrada("2027-03-31", [])
	not fraude_dict_01.sem_evidencia with input as inp
	count(fraude_dict_01.violacoes) == 0 with input as inp
}
