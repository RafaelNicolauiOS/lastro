# METADATA
# title: REDE-01 - Nenhum recurso crítico com ingress aberto para a internet
# description: CMN 4.893/2021 e BCB 85/2021, art. 3º, § 11, I e II
# entrypoint: true
package lastro.controles.rede_01

import rego.v1

import data.lastro.lib

default sem_evidencia := false

sem_evidencia if not input.infra

cidrs_internet := {"0.0.0.0/0", "::/0"}

ambientes_criticos := {"pix", "str"}

critico(i) if i.tags.criticidade == "critica"

critico(i) if i.tags.ambiente in ambientes_criticos

sgs_por_endereco[sg.endereco] := sg if some sg in input.infra.security_groups

violacoes contains v if {
	some i in input.infra.instancias
	critico(i)
	some sg_end in i.security_groups
	some regra in sgs_por_endereco[sg_end].ingress
	some cidr in regra.cidrs
	cidr in cidrs_internet
	v := lib.violacao(
		i.endereco,
		sprintf(
			"Recurso crítico %s aceita conexões de %s nas portas %v-%v via %s",
			[i.endereco, cidr, regra.de, regra.ate, sg_end],
		),
		i,
	)
}
