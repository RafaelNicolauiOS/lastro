#!/usr/bin/env bash
# Mutação: parte do banco conforme (copiado para $1) e quebra só um controle.
set -euo pipefail
DIR="${1:?uso: $0 <diretorio-do-banco-copiado>}"
PY="${PYTHON:-python3}"
# INCID-PIX-01: o incidente de terceiro INC-2027-002 deixa de ter comunicação aos titulares.
"$PY" - "$DIR/manual.yaml" <<'PY'
import re, sys
p = sys.argv[1]; s = open(p).read()
bloco = re.search(r"  - id: INC-2027-002\n(?:    .*\n)+", s).group(0)
novo = "".join(l for l in bloco.splitlines(keepends=True) if not l.startswith("    comunicacao:"))
assert novo != bloco
open(p, "w").write(s.replace(bloco, novo))
PY
