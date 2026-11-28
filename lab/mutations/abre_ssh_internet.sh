#!/usr/bin/env bash
# Mutação: parte do banco conforme (copiado para $1) e quebra só um controle.
set -euo pipefail
DIR="${1:?uso: $0 <diretorio-do-banco-copiado>}"
PY="${PYTHON:-python3}"
# REDE-01: abre a porta 22 do sg-spi para 0.0.0.0/0.
"$PY" - "$DIR/terraform/main.tf" <<'PY'
import sys
p = sys.argv[1]; s = open(p).read()
antigo = 'to_port     = 22\n    protocol    = "tcp"\n    cidr_blocks = ["10.10.0.0/16"]'
assert antigo in s
open(p, "w").write(s.replace(antigo, antigo.replace("10.10.0.0/16", "0.0.0.0/0")))
PY
