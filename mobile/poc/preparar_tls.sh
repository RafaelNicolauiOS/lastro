#!/usr/bin/env bash
# Gera o certificado TLS fictício do backend do Banco Lab (EC P-256) e uma chave reserva,
# e grava os pins (SHA-256 do SPKI) para o SDK. Nada disto vai para o git.
set -euo pipefail
cd "$(dirname "$0")/.."
D=config/lab-tls
SENHA="${LASTRO_TLS_SENHA:-lastro-lab-somente-local}"   # senha de laboratório, só local
mkdir -p "$D"
rm -f "$D"/*.p12 "$D"/*.pem
gerar() { # gerar <arquivo> <cn>
  keytool -genkeypair -alias servidor -keyalg EC -groupname secp256r1 -sigalg SHA256withECDSA \
    -dname "CN=$2, O=Banco Lab FICTICIO, C=BR" \
    -ext "SAN=dns:localhost,dns:api.banco-lab.example,ip:127.0.0.1,ip:10.0.2.2" \
    -validity 365 -storetype PKCS12 -keystore "$D/$1.p12" -storepass "$SENHA" -keypass "$SENHA" 2>/dev/null
  keytool -exportcert -rfc -alias servidor -keystore "$D/$1.p12" -storepass "$SENHA" > "$D/$1.pem" 2>/dev/null
}
pin() { openssl x509 -in "$1" -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | base64; }
gerar servidor api.banco-lab.example
gerar reserva api-reserva.banco-lab.example   # chave reserva: troca de certificado sem quebrar o app
P1="sha256/$(pin "$D/servidor.pem")"
P2="sha256/$(pin "$D/reserva.pem")"
printf 'pin_principal=%s\npin_reserva=%s\n' "$P1" "$P2" > config/lab-pins.properties
# xcconfig trata "//" como comentário: "/$()/" quebra a sequência sem mudar o valor.
esc() { printf '%s' "$1" | sed 's#//#/$()/#g'; }
mkdir -p banco-lab-ios/Config
printf 'LASTRO_PIN_PRINCIPAL = %s\nLASTRO_PIN_RESERVA = %s\n' "$(esc "$P1")" "$(esc "$P2")" > banco-lab-ios/Config/Pins.xcconfig
echo "pins gerados:"; cat config/lab-pins.properties
