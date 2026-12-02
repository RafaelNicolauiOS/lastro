package lastro.controles.incid_pix_01_test

import rego.v1

import data.lastro.controles.incid_pix_01

meta(ref, params) := {
	"data_referencia": ref,
	"parametros": params,
	"vigencias": {"incid_pix_01": "2027-02-01"},
}

procedimento := {
	"documento": {"arquivo": "evidencias/proc.pdf", "sha256": "abc"},
	"aprovado_em": "2026-12-10",
	"ultimo_teste": "2027-01-15",
}

incidente(id, extra) := object.union(
	{
		"id": id,
		"data": "2027-03-01",
		"data_ciencia": "2027-03-02",
		"envolve_infra_pix": true,
		"dados_pessoais": true,
		"responsavel": "terceiro",
		"risco_relevante": false,
		"titulares_afetados": 1200,
		"comunicacao": {"enviada_em": "2027-03-04", "canal": "app", "titulares_notificados": 1200},
	},
	extra,
)

entrada(ref, params, incidentes) := {
	"meta": meta(ref, params),
	"manual": {"procedimento_incidente_pix": procedimento, "incidentes": incidentes},
}

test_incidente_comunicado_a_todos_conforme if {
	count(incid_pix_01.violacoes) == 0 with input as entrada("2027-03-31", {}, [incidente("I-1", {})])
}

# O ponto que diferencia a norma da LGPD: vale para incidente de terceiro e sem risco relevante.
test_incidente_de_terceiro_e_baixo_risco_sem_comunicacao_viola if {
	i := object.remove(incidente("I-2", {}), ["comunicacao"])
	v := incid_pix_01.violacoes with input as entrada("2027-03-31", {}, [i])
	count(v) == 1
	some x in v
	x.recurso == "incidente:I-2"
	contains(x.mensagem, "mesmo")
}

test_incidente_fora_do_pix_nao_exige_comunicacao if {
	i := object.remove(incidente("I-3", {"envolve_infra_pix": false}), ["comunicacao"])
	count(incid_pix_01.violacoes) == 0 with input as entrada("2027-03-31", {}, [i])
}

test_incidente_sem_dados_pessoais_nao_exige_comunicacao if {
	i := object.remove(incidente("I-4", {"dados_pessoais": false}), ["comunicacao"])
	count(incid_pix_01.violacoes) == 0 with input as entrada("2027-03-31", {}, [i])
}

test_comunicacao_parcial_viola if {
	i := incidente("I-5", {"comunicacao": {"enviada_em": "2027-03-04", "canal": "app", "titulares_notificados": 900}})
	v := incid_pix_01.violacoes with input as entrada("2027-03-31", {}, [i])
	count(v) == 1
	some x in v
	contains(x.mensagem, "900 de 1200")
}

test_comunicacao_fora_do_prazo_configurado_viola if {
	i := incidente("I-6", {"comunicacao": {"enviada_em": "2027-03-20", "canal": "app", "titulares_notificados": 1200}})
	count(incid_pix_01.violacoes) == 1 with input as entrada("2027-03-31", {"incid_pix_prazo_dias": 5}, [i])
	count(incid_pix_01.violacoes) == 0 with input as entrada("2027-03-31", {}, [i])
}

test_incidente_anterior_a_vigencia_nao_conta if {
	i := object.remove(incidente("I-7", {"data_ciencia": "2027-01-10"}), ["comunicacao"])
	count(incid_pix_01.violacoes) == 0 with input as entrada("2027-03-31", {}, [i])
}

test_procedimento_sem_teste_ha_mais_de_12_meses_viola if {
	inp := {
		"meta": meta("2027-03-31", {}),
		"manual": {"procedimento_incidente_pix": object.union(procedimento, {"ultimo_teste": "2026-02-01"}), "incidentes": []},
	}
	v := incid_pix_01.violacoes with input as inp
	count(v) == 1
	some x in v
	x.recurso == "procedimento:incidente-pix"
}

test_procedimento_nunca_testado_viola if {
	inp := {
		"meta": meta("2027-03-31", {}),
		"manual": {"procedimento_incidente_pix": object.remove(procedimento, ["ultimo_teste"])},
	}
	count(incid_pix_01.violacoes) == 1 with input as inp
}

test_sem_procedimento_e_sem_evidencia if {
	incid_pix_01.sem_evidencia with input as {"meta": meta("2027-03-31", {}), "manual": {"incidentes": []}}
}

test_antes_da_vigencia_e_nao_aplicavel if {
	inp := entrada("2026-12-02", {}, [])
	incid_pix_01.nao_aplicavel with input as inp
	not incid_pix_01.sem_evidencia with input as {"meta": meta("2026-12-02", {})}
}

test_instituicao_fora_do_pix_e_nao_aplicavel if {
	incid_pix_01.nao_aplicavel with input as {"meta": meta("2027-03-31", {"participante_pix": false})}
}
