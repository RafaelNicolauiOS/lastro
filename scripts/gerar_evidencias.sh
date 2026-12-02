#!/usr/bin/env bash
# Regenera docs/evidencias/ com a saída real de todos os testes e da POC.
# Uso: scripts/gerar_evidencias.sh   (a partir da raiz, com o ambiente dev instalado)
set -uo pipefail
cd "$(dirname "$0")/.."
E=docs/evidencias
mkdir -p "$E"
# Só apaga o que este script gera; parte-c/ e os alertas do Code Scanning vêm de outros roteiros.
rm -rf "$E"/0[0-9]-*.txt "$E"/ambiente.txt "$E"/banco-conforme "$E"/banco-falho
roda() { # roda <arquivo> <comando...>: grava comando, saída e código de saída
  local f="$E/$1"; shift
  # Caminhos absolutos da máquina local são trocados por "." para não expor o ambiente.
  { echo "\$ $*"; echo; "$@" 2>&1; echo; echo "[código de saída: $?]"; } | sed -e "s#$PWD#.#g" -e "s#$HOME#~#g" > "$f"
}
{
  echo "data: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "commit: $(git rev-parse --short HEAD 2>/dev/null || echo '-')"
  echo "python: $(python --version 2>&1)"
  echo "opa: $(opa version | head -1)"
  echo "lastro: $(lastro --version)"
} > "$E/ambiente.txt"
lastro lab preparar > /dev/null
roda 01-catalogo-validate.txt lastro catalog validate
roda 02-catalogo-list.txt lastro catalog list
roda 03-opa-test.txt opa test policies -v
opa test policies --coverage --format=json | python -c "import json,sys; d=json.load(sys.stdin); print('Cobertura das políticas Rego: %.1f%%' % d['coverage']); [print('  %-45s %5.1f%%' % (k, v.get('coverage', 0))) for k, v in sorted(d['files'].items())]" > "$E/04-opa-cobertura.txt"
roda 05-pytest.txt pytest -v --cov=lastro --cov-report=term
roda 06-mutacoes.txt lastro lab mutacoes
roda 07-lint.txt bash -c "ruff check . && ruff format --check . && mypy && opa fmt --list --fail policies && opa check --strict policies && echo 'lint OK'"
lastro lab scan banco-conforme -o "$E/banco-conforme" -f all > "$E/08-scan-banco-conforme.txt" 2>&1
lastro lab scan banco-falho -o "$E/banco-falho" -f all > "$E/09-scan-banco-falho.txt" 2>&1
echo "evidências em $E/"
