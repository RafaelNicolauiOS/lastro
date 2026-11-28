#!/usr/bin/env bash
# Mutação: parte do banco conforme (copiado para $1) e quebra só um controle.
set -euo pipefail
DIR="${1:?uso: $0 <diretorio-do-banco-copiado>}"
PY="${PYTHON:-python3}"
# ISOL-PIX-01: move o dict_cache (Pix) para a sub-rede da VPC corporativa.
"$PY" - "$DIR/terraform/main.tf" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
bloco = re.search(r'resource "aws_instance" "dict_cache" \{.*?\n\}', s, re.S).group(0)
novo = bloco.replace("aws_subnet.pix_a.id", "aws_subnet.corp_a.id")
assert novo != bloco
open(p, "w").write(s.replace(bloco, novo))
PY
