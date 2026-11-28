#!/usr/bin/env bash
# POC da Parte C no Android (emulador ou aparelho conectado via adb), com a pilha real do app:
# AndroidKeyStore + motor Android do Ktor + pinning. O backend roda nesta máquina (10.0.2.2 no emulador).
set -uo pipefail
cd "$(dirname "$0")/.."
OUT=build/poc-android
rm -rf "$OUT" && mkdir -p "$OUT"
ADB="${ANDROID_HOME:-$HOME/Library/Android/sdk}/platform-tools/adb"
"$ADB" get-state > /dev/null 2>&1 || { echo "nenhum aparelho/emulador conectado"; exit 2; }
[ -f config/lab-pins.properties ] || poc/preparar_tls.sh > /dev/null
./gradlew -q --console=plain :backend-mock:installDist > /dev/null
LASTRO_SPI_LOG="$OUT/mock-spi.log" backend-mock/build/install/backend-mock/bin/backend-mock > "$OUT/backend.log" 2>&1 &
PIDS=("$!")
mitmdump --mode reverse:https://localhost:8443 --listen-port 9443 --ssl-insecure > "$OUT/mitm.log" 2>&1 &
PIDS+=("$!")
trap 'kill "${PIDS[@]}" 2>/dev/null; wait 2>/dev/null' EXIT
for _ in $(seq 60); do curl -sk https://localhost:8443/saude > /dev/null && break; sleep 0.5; done

roda() { # roda <cenario> <url>
  "$ADB" logcat -c
  ./gradlew -q --console=plain :banco-lab-android:connectedDebugAndroidTest \
    -Pandroid.testInstrumentationRunnerArguments.cenario="$1" \
    -Pandroid.testInstrumentationRunnerArguments.url="$2" > "$OUT/gradle-$1.log" 2>&1
  local rc=$?
  "$ADB" logcat -d -s System.out:I | grep LASTRO_POC | sed 's/.*LASTRO_POC /LASTRO_POC /' | tee "$OUT/$1.txt"
  return $rc
}
falhas=0
confere() { if eval "$2"; then echo "OK     $1"; else echo "FALHOU $1"; falhas=$((falhas + 1)); fi; }

echo "== Aparelho: $("$ADB" shell getprop ro.product.model | tr -d '\r') (Android $("$ADB" shell getprop ro.build.version.release | tr -d '\r'))"
roda normal https://10.0.2.2:8443; RC1=$?
TRACE=$(grep -o 'trace_id=[0-9a-f]*' "$OUT/normal.txt" | head -1 | cut -d= -f2)
confere "testes instrumentados (cenário normal) passaram" '[ $RC1 -eq 0 ]'
confere "critério 4: chave no AndroidKeyStore e exportação bloqueada" 'grep -q "exportou=false" "$OUT/normal.txt"'
confere "critério 3: trace-id $TRACE do app aparece no mock SPI" '[ -n "$TRACE" ] && grep -q "trace_id=$TRACE" "$OUT/mock-spi.log"'
roda mitm https://10.0.2.2:9443; RC2=$?
confere "critério 2: app recusou o mitmproxy pelo pinning" '[ $RC2 -eq 0 ] && grep -q "pinning_recusou=true" "$OUT/mitm.txt"'
NIVEL=$(grep -o 'armazenamento=[a-z_]*' "$OUT/normal.txt" | head -1 | cut -d= -f2)
echo "Nível real da chave neste aparelho: ${NIVEL:-?} (emulador = software; aparelho físico = tee ou strongbox)"
[ "${1:-}" = "--evidencias" ] && mkdir -p ../docs/evidencias/parte-c/android && cp "$OUT"/*.txt "$OUT"/mock-spi.log ../docs/evidencias/parte-c/android/
exit "$falhas"
