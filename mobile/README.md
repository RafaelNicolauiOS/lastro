# Lastro Mobile (Parte C)

SDK **Kotlin Multiplatform** para apps que iniciam transações, mais o **Banco Lab** (app fictício iOS e Android)
e um **backend mock em Ktor**, para demonstrar e testar o SDK. Atende ao art. 3º-A, I, *e*, das Resoluções
CMN 4.893/2021 e BCB 85/2021 (redação das CMN 5.274/2025 e BCB 538/2025): integridade fim a fim da
transação antes da assinatura da mensagem.

```
mobile/
├── sdk/                 KMP: commonMain (canonicalização, cliente, manifesto), jvmCommon (pinning),
│                        android (AndroidKeyStore), ios (pinning Darwin, SHA-256), jvm (testes/backend)
├── backend-mock/        Ktor: verifica assinatura, replay, App Attest; integridade antes de assinar a
│                        mensagem SPI; mock SPI com log por trace-id; ClienteLab (CLI JVM da POC)
├── banco-lab-android/   Compose: AndroidKeyStore (StrongBox > TEE), Play Integrity, testes instrumentados
├── banco-lab-ios/       SwiftUI: Secure Enclave e App Attest em Swift; XcodeGen (project.yml); XCTest
└── poc/                 roteiros da POC com mitmproxy
```

## Como funciona

```mermaid
sequenceDiagram
  participant U as Usuário
  participant A as App (SDK Lastro)
  participant SE as Secure Enclave / StrongBox
  participant B as Backend (Ktor)
  participant H as HSM simulado
  participant S as Mock SPI
  U->>A: toca em "Enviar Pix" (gera trace-id)
  A->>A: corpo canônico (chaves ordenadas)
  A->>SE: assina "lastro-tx-v1\n" + corpo (ES256)
  A->>B: HTTPS com pinning + X-Trace-Id + X-Lastro-Assinatura
  B->>B: verifica assinatura com a chave registrada, nonce e janela de tempo
  B->>B: monta a mensagem SPI e revalida valor, chave, hash e trace-id
  B->>H: assina a mensagem (chave nunca sai do HSM)
  H->>S: mensagem assinada
  S->>S: log "trace_id=... status=ACSC"
```

- **Assinatura no dispositivo:** chave P-256 não exportável. No iOS fica no Secure Enclave. No Android fica
  no AndroidKeyStore (StrongBox se houver, senão TEE). O SDK **falha fechado**: se a chave ficar abaixo do mínimo
  configurado, ele não assina.
- **Certificate pinning:** pins SHA-256 do SPKI, com pin principal e pin reserva. Na JVM e no Android a
  verificação é feita por um `X509TrustManager`; no iOS, pelo `handleChallenge` do motor Darwin.
- **trace-id:** 32 caracteres hexadecimais (formato W3C), criado no toque e propagado até o log do mock SPI.
- **Atestação:** App Attest no iOS (o backend valida a cadeia até a raiz da Apple, o nonce, o rpId, o
  contador e o keyId) e Play Integrity no Android (exige um projeto Google Cloud).
- **Manifesto de segurança:** JSON gerado a partir da mesma `LastroConfig` usada em runtime e lido pelo
  núcleo (`lastro collect mobile`, controle `INTEG-MOB-01`).

## Rodando

Pré-requisitos: JDK 17, Xcode com XcodeGen (`brew install xcodegen`), Android SDK com um AVD e mitmproxy
(`brew install mitmproxy`).

```bash
cd mobile
poc/preparar_tls.sh                 # certificado fictício do backend + pins (nada vai para o git)
./gradlew :sdk:jvmTest :sdk:iosSimulatorArm64Test :backend-mock:test :banco-lab-android:testDebugUnitTest
poc/poc_parte_c.sh                  # critérios 1, 2 e 3 (cliente JVM com o mesmo SDK)
poc/poc_android.sh                  # emulador ou aparelho via adb
poc/poc_ios.sh                      # simulador iOS
poc/poc_manifesto.sh                # critério 6 (precisa do ../.venv do núcleo)
```

Para usar os apps à mão, suba o backend com `./gradlew :backend-mock:run` e abra
`banco-lab-ios/BancoLab.xcodeproj` (gere com `xcodegen generate`) ou instale o APK de debug.

## Critérios da POC da Parte C

| Critério | Situação | Como foi verificado |
|---|---|---|
| Alterar o valor via mitmproxy faz o backend rejeitar | ✅ | `poc_parte_c.sh`: o mitmproxy multiplica o valor por 100 e o backend responde `401 assinatura_invalida`; nada chega ao SPI |
| mitmproxy com certificado próprio faz o app recusar a conexão | ✅ | JVM, emulador Android e simulador iOS recusam o certificado do mitmproxy |
| trace-id rastreável do app até o log do mock SPI | ✅ | Mesmo trace-id na resposta do app, no log do backend e no log do mock SPI |
| Chave no Secure Enclave/StrongBox e export falha | ✅ iOS / ⏳ Android | iOS: chave com token `com.apple.setoken` e `SecKeyCopyExternalRepresentation` recusado (OSStatus -4). Android: export bloqueado (`getEncoded()` nulo), mas o emulador não tem TEE nem StrongBox, então falta rodar `poc_android.sh` em um aparelho físico |
| App Attest validado em **iPhone físico** | ⏳ precisa do aparelho | Verificador do backend testado com cadeia sintética (9 testes) e com a raiz real da Apple embutida. Falta rodar no iPhone, com time de desenvolvedor e a capacidade App Attest |
| Manifesto do SDK lido pelo núcleo e marcando os controles | ✅ | `poc_manifesto.sh`: manifestos reais deixam o `INTEG-MOB-01` conforme; uma configuração fraca gerada pelo mesmo SDK o reprova com 3 violações |

### Para fechar os dois itens pendentes (aparelhos físicos)

**iPhone:**
1. Em `banco-lab-ios/project.yml`, defina `DEVELOPMENT_TEAM` e um bundle id seu. Ative a capacidade App
   Attest no portal da Apple.
2. Defina `LASTRO_BASE_URL` com o IP desta máquina na rede local e gere de novo o certificado TLS com esse IP no SAN.
3. Suba o backend com `LASTRO_APP_ID=<TEAMID>.<bundle> LASTRO_EXIGIR_ATESTACAO=true ./gradlew :backend-mock:run`.
4. Registre o dispositivo pelo app. O backend precisa responder `atestacao: verificada`.

**Android:** conecte um aparelho com `adb` e rode `poc/poc_android.sh`. A linha `armazenamento=` deve mostrar
`tee` ou `strongbox`.
