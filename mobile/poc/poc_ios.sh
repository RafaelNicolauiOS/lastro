#!/usr/bin/env bash
# POC da Parte C no iOS (simulador), com a pilha real do app: chave no Secure Enclave (Swift),
# motor Darwin do Ktor com pinning e App Attest (indisponível no simulador).
# Uso: poc/poc_ios.sh [--evidencias]   (SIMULADOR=<udid> para escolher o aparelho)
set -uo pipefail
cd "$(dirname "$0")/.."
OUT=build/poc-ios
rm -rf "$OUT" && mkdir -p "$OUT"
SIM="${SIMULADOR:-$(xcrun simctl list devices available -j | python3 -c "import json,sys; d=json.load(sys.stdin)['devices']; print(next(x['udid'] for k,v in sorted(d.items(), reverse=True) if 'iOS' in k for x in v if x['name'].startswith('iPhone') and 'Duo' not in x['name']))")}"
[ -f config/lab-pins.properties ] || poc/preparar_tls.sh > /dev/null
(cd banco-lab-ios && xcodegen generate > /dev/null)
./gradlew -q --console=plain :backend-mock:installDist > /dev/null
LASTRO_SPI_LOG="$OUT/mock-spi.log" backend-mock/build/install/backend-mock/bin/backend-mock > "$OUT/backend.log" 2>&1 &
PIDS=("$!")
mitmdump --mode reverse:https://localhost:8443 --listen-port 9443 --ssl-insecure > "$OUT/mitm.log" 2>&1 &
PIDS+=("$!")
trap 'kill "${PIDS[@]}" 2>/dev/null; wait 2>/dev/null' EXIT
for _ in $(seq 60); do curl -sk https://localhost:8443/saude > /dev/null && break; sleep 0.5; done

roda() { # roda <cenario> <url>
  TEST_RUNNER_LASTRO_E2E=1 TEST_RUNNER_LASTRO_CENARIO="$1" TEST_RUNNER_LASTRO_BASE_URL="$2" \
  TEST_RUNNER_LASTRO_SAIDA="$PWD/$OUT/manifesto" \
  xcodebuild test -project banco-lab-ios/BancoLab.xcodeproj -scheme BancoLab -destination "id=$SIM" \
    -derivedDataPath banco-lab-ios/build/DerivedData CODE_SIGN_IDENTITY=- > "$OUT/xcodebuild-$1.log" 2>&1
  local rc=$?
  grep "LASTRO_POC" "$OUT/xcodebuild-$1.log" | tee "$OUT/$1.txt"
  return $rc
}
falhas=0
confere() { if eval "$2"; then echo "OK     $1"; else echo "FALHOU $1"; falhas=$((falhas + 1)); fi; }

echo "== Simulador $SIM ($(xcrun simctl list devices | grep "$SIM" | sed 's/ (.*//;s/^ *//'))"
roda normal https://localhost:8443; RC1=$?
TRACE=$(grep -o 'trace_id=[0-9a-f]*' "$OUT/normal.txt" | head -1 | cut -d= -f2)
confere "testes XCTest (cenário normal) passaram" '[ $RC1 -eq 0 ]'
confere "critério 4: chave no Secure Enclave e exportação recusada" 'grep -q "armazenamento=secure_enclave exportou=false" "$OUT/normal.txt"'
confere "critério 3: trace-id $TRACE do app aparece no mock SPI" '[ -n "$TRACE" ] && grep -q "trace_id=$TRACE" "$OUT/mock-spi.log"'
confere "critério 6 (parte iOS): manifesto gerado pelo app" '[ -s "$OUT/manifesto/banco-lab-ios.json" ]'
roda mitm https://localhost:9443; RC2=$?
confere "critério 2: app recusou o mitmproxy pelo pinning" '[ $RC2 -eq 0 ] && grep -q "pinning_recusou=true" "$OUT/mitm.txt"'
[ "${1:-}" = "--evidencias" ] && mkdir -p ../docs/evidencias/parte-c/ios && cp "$OUT"/*.txt "$OUT"/mock-spi.log "$OUT"/manifesto/*.json ../docs/evidencias/parte-c/ios/
exit "$falhas"
