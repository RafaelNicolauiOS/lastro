# METADATA
# title: CERT-01 - Certificados válidos, não revogados e com responsável
# description: CMN 4.893/2021 e BCB 85/2021, art. 3º, § 12, IV, e art. 3º-A, I, d
# entrypoint: true
package lastro.controles.cert_01

import rego.v1

import data.lastro.lib

default sem_evidencia := false

sem_evidencia if not input.certificados

sem_evidencia if count(input.certificados.certificados) == 0

recurso(c) := sprintf("certificado:%s", [c.arquivo])

violacoes contains v if {
	some c in input.certificados.certificados
	c.revogado
	v := lib.violacao(recurso(c), sprintf("Certificado %s (serial %s) está revogado e continua em uso", [c.subject, c.serial]), c)
}

violacoes contains v if {
	some c in input.certificados.certificados
	lib.instante_ns(c.nao_depois) < lib.data_ref_ns
	v := lib.violacao(recurso(c), sprintf("Certificado %s expirou em %s", [c.subject, c.nao_depois]), c)
}

violacoes contains v if {
	some c in input.certificados.certificados
	lib.instante_ns(c.nao_antes) > lib.data_ref_ns
	v := lib.violacao(recurso(c), sprintf("Certificado %s só é válido a partir de %s", [c.subject, c.nao_antes]), c)
}

sem_dono(c) if not c.dono

sem_dono(c) if c.dono == ""

sem_dono(c) if c.dono == null

violacoes contains v if {
	some c in input.certificados.certificados
	sem_dono(c)
	v := lib.violacao(recurso(c), sprintf("Certificado %s não tem responsável (dono) no inventário", [c.subject]), c)
}

# § 12, IV: validação tempestiva de revogação perante a AC.
violacoes contains v if {
	some c in input.certificados.certificados
	not c.revogacao_verificada
	v := lib.violacao(recurso(c), sprintf("Não há LCR da AC emissora para validar a revogação de %s", [c.subject]), c)
}

violacoes contains v if {
	some crl in input.certificados.crls
	lib.instante_ns(crl.proxima_atualizacao) < lib.data_ref_ns
	v := lib.violacao(
		sprintf("crl:%s", [crl.emissor]),
		sprintf("A LCR de %s está desatualizada (próxima atualização era %s)", [crl.emissor, crl.proxima_atualizacao]),
		crl,
	)
}
