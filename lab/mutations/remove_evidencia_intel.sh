#!/usr/bin/env bash
# Mutação: parte do banco conforme (copiado para $1) e quebra só um controle.
set -euo pipefail
DIR="${1:?uso: $0 <diretorio-do-banco-copiado>}"
PY="${PYTHON:-python3}"
# INTEL-01: remove a evidência de inteligência cibernética do manual.yaml.
"$PY" - "$DIR/manual.yaml" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
s2 = re.sub(r"^inteligencia_cibernetica:\n(?:[ \t].*\n|\n)*", "", s, flags=re.M)
assert s2 != s
open(p, "w").write(s2)
PY
