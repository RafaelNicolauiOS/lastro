#!/usr/bin/env bash
# Mutação: parte do banco conforme (copiado para $1) e quebra só um controle.
set -euo pipefail
DIR="${1:?uso: $0 <diretorio-do-banco-copiado>}"
PY="${PYTHON:-python3}"
# ACESSO-EXT-01: tira o fluxo com MFA obrigatório do client "vpn".
"$PY" - "$DIR/keycloak/realm-export.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
for c in d["clients"]:
    if c["clientId"] == "vpn":
        c.pop("authenticationFlowBindingOverrides", None)
json.dump(d, open(p, "w"), ensure_ascii=False, indent=2)
PY
