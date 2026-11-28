#!/usr/bin/env bash
# POC da Parte C (critérios automatizáveis), com o mesmo SDK dos apps rodando na JVM:
#   1. mitmproxy altera o valor -> backend rejeita (assinatura não confere)
#   2. mitmproxy com certificado próprio -> cliente recusa a conexão (pinning)
#   3. trace-id rastreável do cliente até o log do mock SPI
# Saída: build/poc/ e, com --evidencias, ../docs/evidencias/parte-c/
set -uo pipefail
cd "$(dirname "$0")/.."
OUT=build/poc
rm -rf "$OUT" && mkdir -p "$OUT"
[ -f config/lab-pins.properties ] || poc/preparar_tls.sh > /dev/null
./gradlew -q --console=plain :backend-mock:installDist > /dev/null
BIN=backend-mock/build/install/backend-mock/bin
cliente() { JAVA_OPTS="" java -cp "backend-mock/build/install/backend-mock/lib/*" dev.lastro.backend.ClienteLabKt "$@"; }

LASTRO_SPI_LOG="$OUT/mock-spi.log" "$BIN/backend-mock" > "$OUT/backend.log" 2>&1 &
BACK=$!
PIDS=("$BACK")
trap 'kill "${PIDS[@]}" 2>/dev/null; wait 2>/dev/null' EXIT
for _ in $(seq 60); do curl -sk https://localhost:8443/saude > /dev/null && break; sleep 0.5; done

falhas=0
confere() { # confere <descricao> <condicao-shell>
  if eval "$2"; then echo "OK     $1"; else echo "FALHOU $1"; falhas=$((falhas + 1)); fi
}

echo "== Linha de base: cliente com pinning direto no backend"
cliente pix --url https://localhost:8443 --valor 1000 | tee "$OUT/01-base.json"
TRACE=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['trace_id'])" "$OUT/01-base.json" 2>/dev/null)
confere "transação legítima aceita" 'grep -q "\"resultado\":\"aceita\"" "$OUT/01-base.json"'
confere "critério 3: trace-id $TRACE aparece no log do mock SPI" 'grep -q "trace_id=$TRACE" "$OUT/mock-spi.log"'
confere "critério 3: o mesmo trace-id aparece no log do backend" 'grep -q "trace_id=$TRACE" "$OUT/backend.log"'

echo "== Critério 2: mitmproxy com certificado próprio na frente do backend"
mitmdump --mode reverse:https://localhost:8443 --listen-port 9443 --ssl-insecure > "$OUT/mitm-pinning.log" 2>&1 &
PIDS+=("$!")
sleep 3
cliente pix --url https://localhost:9443 --valor 1000 | tee "$OUT/02-pinning.json"
confere "critério 2: cliente recusou a conexão interceptada" 'grep -q "\"resultado\":\"conexao_recusada\"" "$OUT/02-pinning.json"'
confere "critério 2: o motivo é o pinning" 'grep -qi "pinning" "$OUT/02-pinning.json"'
kill "${PIDS[1]}" 2>/dev/null; wait "${PIDS[1]}" 2>/dev/null

echo "== Critério 1: TLS interceptado (pinning desligado, AC do mitmproxy confiada) e valor alterado"
mitmdump --mode reverse:https://localhost:8443 --listen-port 9444 --ssl-insecure -s poc/alterar_valor.py > "$OUT/mitm-adulteracao.log" 2>&1 &
PIDS+=("$!")
sleep 3
cliente pix --url https://localhost:9444 --valor 1000 --sem-pinning --ca ~/.mitmproxy/mitmproxy-ca-cert.pem | tee "$OUT/03-adulteracao.json"
TRACE3=$(python3 -c "import json,sys; print(json.load(open(sys.argv[1])).get('trace_id',''))" "$OUT/03-adulteracao.json" 2>/dev/null)
confere "critério 1: o mitmproxy alterou o valor (1000 -> 100000)" 'grep -q "1000 -> 100000" "$OUT/mitm-adulteracao.log"'
confere "critério 1: backend rejeitou com assinatura_invalida" 'grep -q "\"erro\":\"assinatura_invalida\"" "$OUT/03-adulteracao.json"'
confere "critério 1: a transação adulterada não chegou ao mock SPI" '! grep -q "trace_id=$TRACE3" "$OUT/mock-spi.log"'

echo
if [ "$falhas" -eq 0 ]; then echo "POC Parte C (critérios 1, 2 e 3): OK"; else echo "POC Parte C: $falhas verificação(ões) falharam"; fi
if [ "${1:-}" = "--evidencias" ]; then
  E=../docs/evidencias/parte-c && mkdir -p "$E"
  cp "$OUT"/*.json "$OUT"/*.log "$E"/
fi
exit "$falhas"
