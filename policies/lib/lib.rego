# METADATA
# title: Funções utilitárias compartilhadas pelas políticas do Lastro
# description: Datas, parâmetros e montagem de violações. Nenhuma decisão de conformidade aqui.
package lastro.lib

import rego.v1

# Data de referência do scan (YYYY-MM-DD), em nanossegundos.
data_ref_ns := time.parse_ns("2006-01-02", input.meta.data_referencia)

# Converte uma data YYYY-MM-DD em nanossegundos.
dia_ns(d) := time.parse_ns("2006-01-02", d)

# Converte um timestamp RFC 3339 em nanossegundos.
instante_ns(t) := time.parse_rfc3339_ns(t)

# Lê um parâmetro do scan ou devolve o padrão.
parametro(nome, padrao) := object.get(object.get(input.meta, "parametros", {}), nome, padrao)

# Número de dias inteiros entre dois instantes (ns).
dias_entre(inicio_ns, fim_ns) := (fim_ns - inicio_ns) / ((24 * 60) * 60e9)

# Monta uma violação no formato padrão.
violacao(recurso, mensagem, item) := {
	"recurso": recurso,
	"mensagem": mensagem,
	"local": object.get(item, "local", {}),
}
