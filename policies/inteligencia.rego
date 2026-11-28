# METADATA
# title: INTEL-01 - Inteligência cibernética contratada e alertas tratados
# description: CMN 4.893/2021 e BCB 85/2021, art. 3º, § 2º, XIV
# entrypoint: true
package lastro.controles.intel_01

import rego.v1

import data.lastro.lib

default sem_evidencia := false

sem_evidencia if not input.manual.inteligencia_cibernetica

ic := input.manual.inteligencia_cibernetica

sla_dias := lib.parametro("intel_sla_alerta_dias", 30)

# Abrangência mínima exigida pelo § 2º, XIV.
escopo_exigido := {"internet", "deep_web", "dark_web", "grupos_privados"}

violacoes contains v if {
	lib.dia_ns(ic.contrato.fim) < lib.data_ref_ns
	v := lib.violacao("inteligencia:contrato", sprintf("Contrato de inteligência cibernética venceu em %s", [ic.contrato.fim]), ic)
}

violacoes contains v if {
	faltando := escopo_exigido - {e | some e in ic.escopo}
	count(faltando) > 0
	v := lib.violacao(
		"inteligencia:escopo",
		sprintf("Monitoramento não cobre: %s", [concat(", ", sort(faltando))]),
		ic,
	)
}

violacoes contains v if {
	some a in ic.alertas
	a.status != "tratado"
	lib.dias_entre(lib.dia_ns(a.recebido_em), lib.data_ref_ns) > sla_dias
	v := lib.violacao(
		sprintf("alerta:%s", [a.id]),
		sprintf("Alerta %s recebido em %s segue '%s' além do prazo de %v dias", [a.id, a.recebido_em, a.status, sla_dias]),
		ic,
	)
}
