# METADATA
# title: ACESSO-EXT-01 - MFA em todo acesso à rede corporativa a partir de ambiente externo
# description: CMN 4.893/2021 e BCB 85/2021, art. 3º, § 9º, III
# entrypoint: true
package lastro.controles.acesso_ext_01

import rego.v1

import data.lastro.lib

default sem_evidencia := false

sem_evidencia if not input.idp

default nao_aplicavel := false

nao_aplicavel if {
	input.idp
	count(externos) == 0
}

# Clientes do IdP marcados como porta de entrada externa (VPN, acesso remoto etc.).
externos contains c if {
	some c in input.idp.clients
	c.enabled
	c.acesso_externo
}

violacoes contains v if {
	some c in externos
	not c.fluxo_exige_mfa
	v := lib.violacao(
		sprintf("client:%s", [c.client_id]),
		sprintf(
			"Cliente de acesso externo %s usa o fluxo '%s', que não exige MFA obrigatório",
			[c.client_id, c.fluxo_browser],
		),
		c,
	)
}
