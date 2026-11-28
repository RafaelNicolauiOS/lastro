# METADATA
# title: ISOL-PIX-01 - Isolamento físico e lógico do ambiente Pix
# description: CMN 4.893/2021 e BCB 85/2021, art. 3º-A, I, b
# entrypoint: true
package lastro.controles.isol_pix_01

import rego.v1

import data.lastro.lib

default sem_evidencia := false

sem_evidencia if not input.infra

default nao_aplicavel := false

nao_aplicavel if {
	input.infra
	count(recursos_pix) == 0
}

# VPCs declaradas como dedicadas ao Pix.
vpcs_pix contains v.endereco if {
	some v in input.infra.vpcs
	v.tags.ambiente == "pix"
}

recursos_pix contains i if {
	some i in input.infra.instancias
	i.tags.ambiente == "pix"
}

# 1. Recurso Pix fora de uma VPC dedicada ao Pix.
violacoes contains v if {
	some i in recursos_pix
	not i.vpc in vpcs_pix
	v := lib.violacao(
		i.endereco,
		sprintf("Recurso do ambiente Pix %s está na VPC %v, que não é dedicada ao Pix", [i.endereco, i.vpc]),
		i,
	)
}

# 2. Recurso de outro ambiente dentro da VPC do Pix.
violacoes contains v if {
	some i in input.infra.instancias
	i.vpc in vpcs_pix
	object.get(i, ["tags", "ambiente"], "") != "pix"
	v := lib.violacao(
		i.endereco,
		sprintf("Recurso %s, que não é do ambiente Pix, está dentro da VPC dedicada %s", [i.endereco, i.vpc]),
		i,
	)
}

# 3. Peering entre a VPC do Pix e outra VPC quebra o isolamento lógico.
violacoes contains v if {
	some p in input.infra.peerings
	pontas := {p.vpc_origem, p.vpc_destino}
	count(pontas & vpcs_pix) == 1
	v := lib.violacao(
		p.endereco,
		sprintf("Peering %s conecta a VPC do Pix a outra VPC (%v <-> %v)", [p.endereco, p.vpc_origem, p.vpc_destino]),
		p,
	)
}
