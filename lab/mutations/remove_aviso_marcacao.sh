#!/usr/bin/env bash
# Mutação: parte do banco conforme (copiado para $1) e quebra só um controle.
set -euo pipefail
DIR="${1:?uso: $0 <diretorio-do-banco-copiado>}"
PY="${PYTHON:-python3}"
# FRAUDE-DICT-01: o aviso da marcação M-2027-0001 deixa de existir.
"$PY" - "$DIR/dict/avisos.csv" <<'PY'
import sys
p = sys.argv[1]; linhas = open(p).read().splitlines(keepends=True)
novas = [l for l in linhas if not l.startswith("M-2027-0001,")]
assert len(novas) == len(linhas) - 1
open(p, "w").writelines(novas)
PY
