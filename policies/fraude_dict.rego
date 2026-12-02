# METADATA
# title: FRAUDE-DICT-01 - Aviso ao usuário marcado por suspeita de fraude no DICT
# description: Regulamento do Pix (Res. BCB 1/2020), art. 78-HB, parágrafo único, e art. 78-HC, § 1º, na redação da Res. BCB 587/2026
# entrypoint: true
package lastro.controles.fraude_dict_01

import rego.v1

import data.lastro.lib

id := "fraude_dict_01"

default nao_aplicavel := false

nao_aplicavel if lib.nao_vigente(id)

nao_aplicavel if lib.parametro("participante_pix", true) == false

motivo := lib.motivo_nao_vigente(id) if lib.nao_vigente(id)

default sem_evidencia := false

sem_evidencia if {
	not nao_aplicavel
	not input.fraude_dict
}

# Só contam as marcações criadas a partir da vigência da regra.
exigiveis contains m if {
	some m in input.fraude_dict.marcacoes
	lib.desde_vigencia(id, m.data_marcacao)
}

# Prazos ainda não fixados pelo BCB: só são avaliados se o parâmetro existir no lastro.yaml.
prazo_aviso := input.meta.parametros.dict_aviso_prazo_dias

prazo_revisao := input.meta.parametros.dict_revisao_prazo_dias

violacoes contains v if {
	some m in exigiveis
	m.aviso == null
	v := lib.violacao(
		sprintf("marcacao:%s", [m.id]),
		sprintf("Marcação %s de %s sem aviso ao usuário (art. 78-HB, parágrafo único)", [m.id, m.data_marcacao]),
		m,
	)
}

# Conteúdo mínimo do aviso: data da marcação, possibilidade de revisão e canal.
faltando(a) := {item |
	some item, ok in {
		"data da marcação": object.get(a, "informa_data", false) == true,
		"possibilidade de revisão": object.get(a, "informa_revisao", false) == true,
		"canal de revisão": object.get(a, "canal_revisao", "") != "",
	}
	not ok
}

violacoes contains v if {
	some m in exigiveis
	m.aviso != null
	falta := faltando(m.aviso)
	count(falta) > 0
	v := lib.violacao(
		sprintf("marcacao:%s", [m.id]),
		sprintf("Aviso da marcação %s não informa: %s", [m.id, concat(", ", sort(falta))]),
		m,
	)
}

violacoes contains v if {
	some m in exigiveis
	m.aviso != null
	dias := lib.dias_entre(lib.dia_ns(m.data_marcacao), lib.dia_ns(m.aviso.enviado_em))
	dias > prazo_aviso
	v := lib.violacao(
		sprintf("marcacao:%s", [m.id]),
		sprintf("Aviso da marcação %s enviado %v dias depois; prazo configurado: %v", [m.id, dias, prazo_aviso]),
		m,
	)
}

# art. 78-HC, § 1º: o pedido de cancelamento da marcação precisa ser tratado.
violacoes contains v if {
	some m in exigiveis
	some p in object.get(m, "pedidos_revisao", [])
	fim := object.get(p, "respondido_em", null)
	dias := dias_pedido(p.recebido_em, fim)
	dias > prazo_revisao
	v := lib.violacao(
		sprintf("revisao:%s", [m.id]),
		sprintf(
			"Pedido de revisão da marcação %s recebido em %s %s: %v dias (prazo configurado: %v)",
			[m.id, p.recebido_em, estado(fim), dias, prazo_revisao],
		),
		m,
	)
}

dias_pedido(inicio, null) := lib.dias_entre(lib.dia_ns(inicio), lib.data_ref_ns)

dias_pedido(inicio, fim) := lib.dias_entre(lib.dia_ns(inicio), lib.dia_ns(fim)) if fim != null

estado(null) := "segue sem resposta"

estado(fim) := sprintf("foi respondido em %s", [fim]) if fim != null
