#!/usr/bin/env bash
# Mutação: parte do banco conforme (copiado para $1) e quebra só um controle.
set -euo pipefail
DIR="${1:?uso: $0 <diretorio-do-banco-copiado>}"
PY="${PYTHON:-python3}"
# INTEG-MOB-01: o manifesto do app iOS passa a declarar chave exportável.
"$PY" - "$DIR/mobile/banco-lab-ios.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
d["assinatura_transacao"]["exportavel"] = True
json.dump(d, open(p, "w"), ensure_ascii=False, indent=2)
PY
