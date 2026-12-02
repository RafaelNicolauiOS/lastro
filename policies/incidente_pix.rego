# METADATA
# title: INCID-PIX-01 - Comunicação ao cliente de incidente com dados pessoais na infraestrutura do Pix
# description: Regulamento do Pix (Res. BCB 1/2020), art. 32, VIII, na redação da Res. BCB 587/2026
# entrypoint: true
package lastro.controles.incid_pix_01

import rego.v1

import data.lastro.lib

id := "incid_pix_01"

default nao_aplicavel := false

nao_aplicavel if lib.nao_vigente(id)

nao_aplicavel if lib.parametro("participante_pix", true) == false

motivo := lib.motivo_nao_vigente(id) if lib.nao_vigente(id)

default sem_evidencia := false

sem_evidencia if {
	not nao_aplicavel
	not input.manual.procedimento_incidente_pix
}

proc := input.manual.procedimento_incidente_pix

# O procedimento de comunicação precisa ter sido exercitado nos últimos 12 meses.
violacoes contains v if {
	not proc.ultimo_teste
	v := lib.violacao("procedimento:incidente-pix", "Procedimento de comunicação de incidente do Pix nunca foi testado", proc)
}

violacoes contains v if {
	time.add_date(lib.dia_ns(proc.ultimo_teste), 0, 12, 0) < lib.data_ref_ns
	v := lib.violacao(
		"procedimento:incidente-pix",
		sprintf("Último teste do procedimento de comunicação de incidente do Pix foi em %s (mais de 12 meses)", [proc.ultimo_teste]),
		proc,
	)
}

# A classificação (envolve infraestrutura do Pix, tem dados pessoais) é feita pela equipe e registrada como fato.
# Responsável e risco NÃO entram na regra: a norma exige o aviso mesmo nesses casos.
relevantes contains i if {
	some i in object.get(input.manual, "incidentes", [])
	i.envolve_infra_pix == true
	i.dados_pessoais == true
	lib.desde_vigencia(id, i.data_ciencia)
}

violacoes contains v if {
	some i in relevantes
	not i.comunicacao
	v := lib.violacao(
		sprintf("incidente:%s", [i.id]),
		sprintf(
			"Incidente %s com dados pessoais na infraestrutura do Pix não foi comunicado aos titulares (exigido mesmo se o incidente for de terceiro ou sem risco relevante)",
			[i.id],
		),
		i,
	)
}

violacoes contains v if {
	some i in relevantes
	i.comunicacao.titulares_notificados < i.titulares_afetados
	v := lib.violacao(
		sprintf("incidente:%s", [i.id]),
		sprintf(
			"Incidente %s comunicado a %v de %v titulares afetados",
			[i.id, i.comunicacao.titulares_notificados, i.titulares_afetados],
		),
		i,
	)
}

# Prazo ainda não definido pelo BCB ("documento específico"): só avaliado se configurado.
violacoes contains v if {
	some i in relevantes
	prazo := input.meta.parametros.incid_pix_prazo_dias
	dias := lib.dias_entre(lib.dia_ns(i.data_ciencia), lib.dia_ns(i.comunicacao.enviada_em))
	dias > prazo
	v := lib.violacao(
		sprintf("incidente:%s", [i.id]),
		sprintf("Incidente %s comunicado %v dias após a ciência; prazo configurado: %v", [i.id, dias, prazo]),
		i,
	)
}
