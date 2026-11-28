# METADATA
# title: MFA-PIX-01 - MFA para acesso administrativo aos ambientes Pix e STR
# description: CMN 4.893/2021 e BCB 85/2021, art. 3º-A, I, a (redação das CMN 5.274/2025 e BCB 538/2025)
# entrypoint: true
package lastro.controles.mfa_pix_01

import rego.v1

import data.lastro.lib

default sem_evidencia := false

sem_evidencia if not input.idp

default nao_aplicavel := false

nao_aplicavel if {
	input.idp
	count(admins) == 0
}

# Usuários ativos com papel administrativo em algum ambiente Pix ou STR.
admins contains u if {
	some u in input.idp.users
	u.enabled
	count(u.ambientes_admin) > 0
}

tem_mfa(u) if u.mfa.otp

tem_mfa(u) if u.mfa.webauthn

violacoes contains v if {
	some u in admins
	not tem_mfa(u)
	v := lib.violacao(
		sprintf("usuario:%s", [u.username]),
		sprintf(
			"Usuário %s tem acesso administrativo ao ambiente %s sem MFA (OTP ou WebAuthn) configurado",
			[u.username, concat("/", sort(u.ambientes_admin))],
		),
		u,
	)
}
