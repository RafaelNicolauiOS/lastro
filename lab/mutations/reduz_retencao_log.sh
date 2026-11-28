#!/usr/bin/env bash
# Mutação: parte do banco conforme (copiado para $1) e quebra só um controle.
set -euo pipefail
DIR="${1:?uso: $0 <diretorio-do-banco-copiado>}"
PY="${PYTHON:-python3}"
# LOG-01: reduz a retenção do log de auditoria do SPI para 7 dias.
"$PY" - "$DIR/terraform/main.tf" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
assert "retention_in_days = 1827" in s
open(p, "w").write(s.replace("retention_in_days = 1827", "retention_in_days = 7"))
PY
