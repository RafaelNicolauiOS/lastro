# METADATA
# title: INTEG-MOB-01 - Integridade fim a fim da transação iniciada no app
# description: CMN 4.893/2021 e BCB 85/2021, art. 3º-A, I, e (lê o manifesto de segurança do SDK)
# entrypoint: true
package lastro.controles.integ_mob_01

import rego.v1

import data.lastro.lib

default nao_aplicavel := false

nao_aplicavel if lib.parametro("mobile_aplicavel", true) == false

default sem_evidencia := false

sem_evidencia if {
	not nao_aplicavel
	not input.mobile
}

# Hardware seguro: Secure Enclave (iOS), StrongBox ou TEE (Android). Software nunca.
armazenamentos_hardware := {"secure_enclave", "strongbox", "tee"}

recurso(a) := sprintf("app:%s", [a.app])

violacoes contains v if {
	some a in input.mobile.apps
	not a.assinatura_transacao.habilitada
	v := lib.violacao(recurso(a), sprintf("App %s não assina a transação no dispositivo", [a.app]), a)
}

violacoes contains v if {
	some a in input.mobile.apps
	a.assinatura_transacao.habilitada
	not a.assinatura_transacao.armazenamento_chave in armazenamentos_hardware
	v := lib.violacao(
		recurso(a),
		sprintf("App %s guarda a chave de assinatura em '%s', fora de hardware seguro", [a.app, a.assinatura_transacao.armazenamento_chave]),
		a,
	)
}

violacoes contains v if {
	some a in input.mobile.apps
	a.assinatura_transacao.exportavel != false
	v := lib.violacao(recurso(a), sprintf("App %s permite exportar a chave privada de assinatura", [a.app]), a)
}

violacoes contains v if {
	some a in input.mobile.apps
	not pinning_ok(a)
	v := lib.violacao(recurso(a), sprintf("App %s sem certificate pinning com pin reserva (mínimo 2 pins)", [a.app]), a)
}

pinning_ok(a) if {
	a.pinning.habilitado
	count(a.pinning.pins) >= 2
}

violacoes contains v if {
	some a in input.mobile.apps
	not a.trace_id.habilitado
	v := lib.violacao(recurso(a), sprintf("App %s não propaga trace-id fim a fim", [a.app]), a)
}

violacoes contains v if {
	some a in input.mobile.apps
	not a.atestacao.habilitada
	v := lib.violacao(recurso(a), sprintf("App %s não usa atestação de dispositivo (App Attest/Play Integrity)", [a.app]), a)
}
