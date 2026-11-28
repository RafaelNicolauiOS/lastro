#!/usr/bin/env bash
# Critério 6: o manifesto gerado pelo SDK é lido pelo núcleo do Lastro (Parte B) e marca o INTEG-MOB-01.
#   - manifestos reais dos apps (Android e iOS)  -> INTEG-MOB-01 conforme
#   - manifesto de uma configuração fraca do SDK -> INTEG-MOB-01 não conforme
# Requer o ambiente Python do núcleo (../.venv) e, para o iOS, ter rodado poc/poc_ios.sh.
set -uo pipefail
cd "$(dirname "$0")/.."
RAIZ="$(cd .. && pwd)"
LASTRO="${LASTRO:-$RAIZ/.venv/bin/lastro}"
OUT="$PWD/build/poc-manifesto"
rm -rf "$OUT" && mkdir -p "$OUT"
[ -f config/lab-pins.properties ] || poc/preparar_tls.sh > /dev/null
./gradlew -q --console=plain :banco-lab-android:manifestoLastro > /dev/null || exit 1
IOS=build/poc-ios/manifesto/banco-lab-ios.json
[ -s "$IOS" ] || { echo "manifesto iOS ausente: rode poc/poc_ios.sh antes"; exit 2; }

monta() { # monta <nome> <arquivos...>: banco conforme da Parte B com os manifestos indicados
  local d="$OUT/$1"; shift
  cp -R "$RAIZ/lab/banco-conforme" "$d"
  rm -f "$d"/mobile/*.json
  cp "$@" "$d/mobile/"
  (cd "$RAIZ" && "$LASTRO" lab preparar banco-conforme > /dev/null)
  cp -R "$RAIZ/lab/banco-conforme/certificados/." "$d/certificados/"
  (cd "$RAIZ" && "$LASTRO" run -c "$d/lastro.yaml" -f json,md -o "$d/saida" > "$d/scan.txt" 2>&1)
  python3 -c "
import json,sys
r={x['id']:x for x in json.load(open(sys.argv[1]))['resultados']}['INTEG-MOB-01']
print('INTEG-MOB-01', r['status'], '| evidência:', ', '.join(r['evidencia_usada']))
for v in r['violacoes']: print('  -', v['recurso'], v['mensagem'])
" "$d/saida/resultado.json" | tee "$d/integ-mob-01.txt"
}
falhas=0
confere() { if eval "$2"; then echo "OK     $1"; else echo "FALHOU $1"; falhas=$((falhas + 1)); fi; }

echo "== Manifestos reais dos apps Banco Lab"
monta apps banco-lab-android/build/lastro/banco-lab-android.json "$IOS"
confere "critério 6: INTEG-MOB-01 conforme com os manifestos gerados pelo SDK" 'grep -q "INTEG-MOB-01 conforme" "$OUT/apps/integ-mob-01.txt"'
confere "critério 6: a evidência usada é o manifesto do SDK" 'grep -q "mobile_manifest" "$OUT/apps/integ-mob-01.txt"'
echo "== Contraprova: configuração fraca gerada pelo mesmo SDK"
monta inseguro banco-lab-android/build/lastro/inseguro/banco-lab-android-inseguro.json
confere "critério 6: INTEG-MOB-01 não conforme para a configuração fraca" 'grep -q "INTEG-MOB-01 nao_conforme" "$OUT/inseguro/integ-mob-01.txt"'
confere "critério 6: aponta chave em software, pin único e falta de atestação" '[ "$(grep -c "^  - " "$OUT/inseguro/integ-mob-01.txt")" -eq 3 ]'
if [ "${1:-}" = "--evidencias" ]; then
  E="$RAIZ/docs/evidencias/parte-c/manifesto" && mkdir -p "$E"
  cp "$OUT/apps/integ-mob-01.txt" "$E/apps-integ-mob-01.txt"; cp "$OUT/inseguro/integ-mob-01.txt" "$E/inseguro-integ-mob-01.txt"
  cp banco-lab-android/build/lastro/banco-lab-android.json "$IOS" banco-lab-android/build/lastro/inseguro/*.json "$E/"
fi
exit "$falhas"
