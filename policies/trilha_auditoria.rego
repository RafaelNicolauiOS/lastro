# METADATA
# title: LOG-01 - Trilha de auditoria ativa, íntegra e com retenção mínima
# description: CMN 4.893/2021 e BCB 85/2021, art. 3º, § 7º, I, II e III
# entrypoint: true
package lastro.controles.log_01

import rego.v1

import data.lastro.lib

default sem_evidencia := false

sem_evidencia if not input.infra

retencao_minima := lib.parametro("log_retencao_minima_dias", 365)

trilhas_ativas contains t if {
	some t in input.infra.trilhas
	t.logging
}

# § 7º, I: precisa existir trilha de auditoria fim a fim ativa.
violacoes contains v if {
	count(trilhas_ativas) == 0
	v := {
		"recurso": "cloudtrail",
		"mensagem": "Nenhuma trilha de auditoria (CloudTrail) ativa foi encontrada",
		"local": {},
	}
}

violacoes contains v if {
	some t in input.infra.trilhas
	not t.logging
	v := lib.violacao(t.endereco, sprintf("Trilha %s está com o registro desligado", [t.endereco]), t)
}

violacoes contains v if {
	some t in trilhas_ativas
	not t.multi_regiao
	v := lib.violacao(t.endereco, sprintf("Trilha %s não cobre todas as regiões", [t.endereco]), t)
}

# § 7º, III: retenção segura exige validação de integridade dos arquivos de log.
violacoes contains v if {
	some t in input.infra.trilhas
	not t.validacao_integridade
	v := lib.violacao(t.endereco, sprintf("Trilha %s sem validação de integridade dos logs", [t.endereco]), t)
}

logs_auditoria contains l if {
	some l in input.infra.log_groups
	l.auditoria
}

# § 7º, II: retenção mínima (0 ou nulo = sem expiração).
violacoes contains v if {
	some l in logs_auditoria
	l.retencao_dias > 0
	l.retencao_dias < retencao_minima
	v := lib.violacao(
		l.endereco,
		sprintf("Log de auditoria %s retém por %v dias; o mínimo configurado é %v", [l.endereco, l.retencao_dias, retencao_minima]),
		l,
	)
}

# § 7º, III: guarda segura (criptografia com chave gerenciada).
violacoes contains v if {
	some l in logs_auditoria
	not l.kms
	v := lib.violacao(l.endereco, sprintf("Log de auditoria %s não é criptografado com chave KMS", [l.endereco]), l)
}
