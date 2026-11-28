#!/usr/bin/env bash
# Mutação: parte do banco conforme (copiado para $1) e quebra só um controle.
set -euo pipefail
DIR="${1:?uso: $0 <diretorio-do-banco-copiado>}"
PY="${PYTHON:-python3}"
# MFA-PIX-01: remove o OTP da admin Pix ana.pix.
"$PY" - "$DIR/keycloak/realm-export.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
for u in d["users"]:
    if u["username"] == "ana.pix":
        u["credentials"] = [c for c in u["credentials"] if c["type"] != "otp"]
json.dump(d, open(p, "w"), ensure_ascii=False, indent=2)
PY
