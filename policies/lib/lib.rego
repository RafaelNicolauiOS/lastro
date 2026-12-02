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

# Vigência dos controles (campo vigente_desde do catálogo, injetado pelo motor em input.meta.vigencias).
nao_vigente(id) if data_ref_ns < dia_ns(input.meta.vigencias[id])

motivo_nao_vigente(id) := sprintf("ainda não exigível: vigência a partir de %s", [input.meta.vigencias[id]])

# Um evento só é exigível se ocorreu a partir da vigência do controle.
desde_vigencia(id, _) if not input.meta.vigencias[id]

desde_vigencia(id, d) if dia_ns(d) >= dia_ns(input.meta.vigencias[id])
