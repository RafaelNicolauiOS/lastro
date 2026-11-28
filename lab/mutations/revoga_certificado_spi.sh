#!/usr/bin/env bash
# Mutação: parte do banco conforme (copiado para $1) e quebra só um controle.
set -euo pipefail
DIR="${1:?uso: $0 <diretorio-do-banco-copiado>}"
PY="${PYTHON:-python3}"
# CERT-01: revoga o certificado de assinatura do SPI na LCR da AC do lab.
ROOT="${LASTRO_HOME:-$(cd "$(dirname "$0")/../.." && pwd)}"
"$PY" "$ROOT/lab/ca/gerar_ca.py" revogar --banco "$DIR" --arquivo spi-assinatura.pem
