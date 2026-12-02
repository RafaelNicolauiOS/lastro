# Lastro

**Prova técnica e recorrente de conformidade cibernética para instituições reguladas pelo Banco Central.**

[![CI](https://github.com/RafaelNicolauiOS/lastro/actions/workflows/ci.yml/badge.svg)](https://github.com/RafaelNicolauiOS/lastro/actions/workflows/ci.yml)
[![Lastro no banco-falho](https://github.com/RafaelNicolauiOS/lastro/actions/workflows/lastro-lab.yml/badge.svg)](https://github.com/RafaelNicolauiOS/lastro/actions/workflows/lastro-lab.yml)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-Apache--2.0-blue)](LICENSE)

Em finanças, *lastro* é o que sustenta um valor. Aqui, é a **evidência técnica que sustenta a declaração de
conformidade**: o Lastro coleta fatos da infraestrutura, do provedor de identidade, dos certificados e dos
registros manuais, avalia esses fatos com políticas **OPA/Rego determinísticas** e gera relatório de lacunas,
SARIF para o GitHub Code Scanning e um rascunho das seções do relatório anual.

| Norma | Altera | Público |
|---|---|---|
| **Resolução CMN nº 5.274/2025** | Resolução CMN nº 4.893/2021 | Bancos, financeiras e demais instituições autorizadas |
| **Resolução BCB nº 538/2025** | Resolução BCB nº 85/2021 | Instituições de pagamento, corretoras/distribuidoras de TVM, corretoras de câmbio |

As duas foram publicadas em 18/12/2025, com prazo de adequação até **01/03/2026**. Elas trocam o modelo "ter uma
política" pelo modelo "**provar tecnicamente, de forma recorrente**". O Lastro gera essa prova.

> ⚠️ O Lastro **não é certificação, auditoria nem parecer jurídico**. Leia o [DISCLAIMER](DISCLAIMER.md).

---

## Como funciona

```mermaid
flowchart LR
  subgraph Fontes
    KC[Keycloak<br/>export ou API]
    TF[Terraform<br/>HCL ou show -json]
    CA[Certificados<br/>AC, LCR, inventário]
    MAN[manual.yaml<br/>pentest, intel...]
    MOB[Manifesto do<br/>SDK mobile]
  end
  KC & TF & CA & MAN & MOB --> COL[Coletores<br/>só extraem fatos]
  COL --> IN[(input.json<br/>normalizado)]
  CAT[Catálogo YAML<br/>27 controles] --> OPA
  IN --> OPA[OPA / Rego<br/>1 política por controle]
  OPA --> R1[Relatório MD/HTML]
  OPA --> R2[SARIF → aba Security]
  OPA --> R3[JSON]
  OPA --> R4[Rascunho do<br/>relatório anual]
```

Cada controle termina em um de quatro status: `conforme`, `nao_conforme`, `sem_evidencia` ou `nao_aplicavel`.
**Nenhuma decisão de conformidade é tomada por LLM ou por código Python**: os coletores só extraem fatos, e o
veredito vem sempre de uma regra Rego testada.

## Início rápido

```bash
git clone https://github.com/RafaelNicolauiOS/lastro.git && cd lastro
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
brew install opa                      # ou https://www.openpolicyagent.org/docs/#running-opa

lastro lab scan banco-falho -f all -o out/   # avalia o banco fictício com erros plantados
open out/relatorio.html
```

### Comandos

```bash
lastro catalog list [--tema pix-str] [--tipo automatico] [--situacao implementado]
lastro catalog validate
lastro collect keycloak --export realm.json -o input/idp.json          # offline
lastro collect keycloak --url http://localhost:8080 --realm banco-falho -o input/idp.json   # online*
lastro collect terraform lab/banco-falho/terraform -o input/infra.json  # .tf ou terraform show -json
lastro collect manual lab/banco-falho/manual.yaml -o input/manual.json
lastro collect certificados lab/banco-falho/certificados -o input/certs.json
lastro collect mobile lab/banco-falho/mobile -o input/mobile.json
lastro scan --input input/ -f md,html,json,sarif,anual -o out/ [--data-referencia 2027-03-31] [--falhar-em nao_conforme]
lastro run --config lastro.yaml -f all -o out/                         # coleta + scan a partir de um arquivo
lastro lab preparar | scan <banco> | mutate <ID> | mutacoes | up | down
```

\* No modo online, as credenciais vêm de `LASTRO_KEYCLOAK_USER` e `LASTRO_KEYCLOAK_PASSWORD`, nunca de argumento.

### GitHub Action

```yaml
permissions:
  contents: read
  security-events: write
jobs:
  lastro:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: RafaelNicolauiOS/lastro@main
        with:
          config: lastro.yaml          # fontes de evidência do seu repositório
          falhar-em: nao_conforme      # opcional: quebra o build se houver lacuna
```

A Action publica o SARIF (as lacunas aparecem em **Security → Code scanning**, com arquivo e linha), anexa o
relatório Markdown ao resumo do job e expõe o output `nao-conformes`.

## Controles implementados

| ID | Controle | Base (CMN 4.893 e BCB 85) | Fonte | Mutação |
|---|---|---|---|---|
| `MFA-PIX-01` | MFA para acesso administrativo aos ambientes Pix e STR | art. 3º-A, I, a | Keycloak | remove o OTP de uma admin Pix |
| `ISOL-PIX-01` | Ambiente Pix isolado (VPC dedicada, sem peering) | art. 3º-A, I, b | Terraform | move uma instância Pix para a VPC corporativa |
| `ACESSO-EXT-01` | MFA obrigatório em todo acesso externo/VPN | art. 3º, § 9º, III | Keycloak | tira o fluxo com MFA do client `vpn` |
| `REDE-01` | Nenhum recurso crítico com ingress `0.0.0.0/0` | art. 3º, § 11, I e II | Terraform | abre a porta 22 para a internet |
| `LOG-01` | Trilha de auditoria ativa, íntegra e com retenção mínima | art. 3º, § 7º, I a III | Terraform | retenção de 7 dias |
| `CERT-01` | Certificados válidos, não revogados, com dono | art. 3º, § 12, IV | AC do lab | revoga o certificado do SPI |
| `PENTEST-01` | Pentest anual, independente, com plano de ação | art. 3º, § 8º, IV; art. 22-A | `manual.yaml` | pentest com 13 meses |
| `INTEL-01` | Inteligência cibernética vigente e alertas tratados | art. 3º, § 2º, XIV | `manual.yaml` | remove a evidência |
| `INTEG-MOB-01` | Integridade fim a fim da transação no app | art. 3º-A, I, e | manifesto do SDK | chave declarada exportável |
| `INCID-PIX-01` | Comunicação ao cliente de incidente com dados na infraestrutura do Pix (vale a partir de 1º/2/2027) | Regulamento do Pix, art. 32, VIII (Res. BCB 587/2026) | `manual.yaml` | tira a comunicação de um incidente de terceiro |
| `FRAUDE-DICT-01` | Aviso ao usuário marcado por suspeita de fraude no DICT e tratamento do pedido de revisão (vale a partir de 1º/2/2027) | Regulamento do Pix, arts. 78-HB e 78-HC (Res. BCB 587/2026) | exports do DICT (CSV, pseudonimizados) | apaga o aviso de uma marcação |

Outros **16 controles** do catálogo (desenvolvimento seguro, terceiros, revisão de acessos, fraude, RSFN em nuvem,
guarda documental etc.) entram como **checklist de verificação manual** no relatório, com modelo de evidência e
prazo de validade. Veja `lastro catalog list`.

Toda a numeração foi **conferida no texto oficial** das resoluções em 28/11/2026. As cópias estão em
[`docs/normas/`](docs/normas/), e as divergências encontradas no levantamento inicial estão em
[`docs/pendencias.md`](docs/pendencias.md).

## Prova de conceito (POC)

Não há banco real. Tudo roda num **banco de laboratório fictício** (`lab/`): usuários, rede `10.x`,
domínios `*.example` e uma AC gerada por script (chaves fora do git).

| Critério (seção 8 do briefing) | Resultado | Evidência |
|---|---|---|
| Os 8 controles do MVP têm política + teste Rego + mutação | ✅ 11/11 (MVP + `INTEG-MOB-01`, `INCID-PIX-01` e `FRAUDE-DICT-01`) | [`01-catalogo-validate.txt`](docs/evidencias/01-catalogo-validate.txt), [`03-opa-test.txt`](docs/evidencias/03-opa-test.txt) |
| `banco-conforme` passa 100% (0 falso positivo) | ✅ 11 conformes, 0 violações | [`banco-conforme/relatorio.md`](docs/evidencias/banco-conforme/relatorio.md) |
| `banco-falho` bate com o gabarito (0 FN, 0 FP) | ✅ 20/20 erros, nenhum extra | [`ERROS_ESPERADOS.md`](lab/banco-falho/ERROS_ESPERADOS.md), [`banco-falho/relatorio.md`](docs/evidencias/banco-falho/relatorio.md) |
| O teste de mutação roda no CI e passa | ✅ 11/11 mutações quebram só o próprio controle | [`06-mutacoes.txt`](docs/evidencias/06-mutacoes.txt), [CI](.github/workflows/ci.yml) |
| A Action publica SARIF e os alertas aparecem na aba Security | ✅ | [`lastro-lab.yml`](.github/workflows/lastro-lab.yml), [`10-code-scanning-alertas.json`](docs/evidencias/10-code-scanning-alertas.json) |
| O relatório de lacunas em Markdown é gerado | ✅ | [`banco-falho/relatorio.md`](docs/evidencias/banco-falho/relatorio.md), [HTML](docs/evidencias/banco-falho/relatorio.html), [rascunho anual](docs/evidencias/banco-falho/rascunho-relatorio-anual.md) |

Números da suíte: **94 testes Rego** (cobertura de 98% das políticas), **70 testes pytest** (cobertura de 93% do código Python), lint com
`ruff`, `mypy --strict`, `opa fmt`, `opa check --strict` e `regal`. Para regenerar todas as evidências:

```bash
scripts/gerar_evidencias.sh
```

O gabarito também tem **armadilhas de falso positivo** (admin desativado sem MFA, cliente interno sem MFA,
site público não crítico, log de debug com retenção curta etc.), que não podem gerar alerta.

## Parte C: SDK mobile e Banco Lab

O SDK Kotlin Multiplatform em [`mobile/`](mobile/README.md) assina cada transação no aparelho, com chave não
exportável no Secure Enclave ou no AndroidKeyStore. Ele também faz certificate pinning, propaga um trace-id do
toque até o mock SPI, usa App Attest e Play Integrity, e gera o **manifesto de segurança** que o núcleo lê no
controle `INTEG-MOB-01`. O backend mock em Ktor revalida a integridade antes de assinar a mensagem SPI
(art. 3º-A, I, *e*).

<p align="center">
  <img src="docs/evidencias/parte-c/telas/ios-pix-aceito.png" width="260" alt="Banco Lab iOS: chave no Secure Enclave, exportação bloqueada, Pix aceito com trace-id">
  &nbsp;&nbsp;
  <img src="docs/evidencias/parte-c/telas/android-pix-aceito.png" width="260" alt="Banco Lab Android: AndroidKeyStore, exportação bloqueada, Pix aceito com trace-id">
</p>

| Critério da POC C | Resultado | Evidência |
|---|---|---|
| Alterar o valor via mitmproxy faz o backend rejeitar | ✅ `401 assinatura_invalida`, nada chega ao SPI | [`03-adulteracao.json`](docs/evidencias/parte-c/03-adulteracao.json), [`mitm-adulteracao.log`](docs/evidencias/parte-c/mitm-adulteracao.log) |
| mitmproxy com certificado próprio faz o app recusar | ✅ JVM, Android e iOS | [`02-pinning.json`](docs/evidencias/parte-c/02-pinning.json), [`android/mitm.txt`](docs/evidencias/parte-c/android/mitm.txt), [`ios/mitm.txt`](docs/evidencias/parte-c/ios/mitm.txt) |
| trace-id rastreável do app até o log do mock SPI | ✅ | [`mock-spi.log`](docs/evidencias/parte-c/mock-spi.log), [`ios/normal.txt`](docs/evidencias/parte-c/ios/normal.txt) |
| Chave no Secure Enclave/StrongBox e export falha | ✅ iOS · ⏳ Android físico | [`ios/normal.txt`](docs/evidencias/parte-c/ios/normal.txt), [`android/normal.txt`](docs/evidencias/parte-c/android/normal.txt) |
| App Attest validado em iPhone físico | ⏳ precisa do aparelho | verificador pronto e testado com cadeia sintética |
| Manifesto do SDK lido pelo núcleo e marcando controles | ✅ conforme e contraprova reprovada | [`manifesto/`](docs/evidencias/parte-c/manifesto/) |

Testes da Parte C: 13 do SDK na JVM e 11 no simulador iOS, 21 do backend (App Attest, API e pinning em TLS
real), 2 unitários e 4 instrumentados no Android, e 4 XCTest no iOS.

## Estrutura

```
schema/          control.schema.json e mobile-manifest.schema.json
controls/        catálogo normativo (27 controles em 8 temas)
policies/        1 .rego por controle + *_test.rego + lib/
src/lastro/      CLI, coletores, motor (OPA), relatórios
lab/             banco-conforme, banco-falho (+ gabarito), mutations/, ca/, docker-compose.yml
tests/           pytest: unidade, POC e mutação
docs/            normas oficiais, pendências e evidências
mobile/          Parte C: SDK KMP, backend Ktor, Banco Lab iOS e Android, roteiros da POC
action.yml       GitHub Action
```

## Roadmap

| Fase | Entrega | Situação |
|---|---|---|
| 0 | Esqueleto, CI, licença, schema | ✅ |
| 1 | Catálogo completo conferido no texto oficial | ✅ |
| 2 | CLI `collect`/`scan` + políticas do MVP + laboratório | ✅ |
| 3 | GitHub Action + SARIF | ✅ |
| 4 | Relatório HTML + checklist manual + rascunho do relatório anual | ✅ |
| 5 | Mapeamento contribuído ao Prowler (opcional) | ⏳ |
| 6 | Parte C: SDK KMP, app Banco Lab (iOS e Android) e backend Ktor | ✅ 4 de 6 critérios; 2 dependem de aparelho físico ([mobile/](mobile/README.md)) |

## Contribuindo

Veja [CONTRIBUTING.md](CONTRIBUTING.md). Regras de ouro: TDD, nada de dado real, nada de segredo no
repositório, e nunca inventar artigo de norma.

## Licença

[Apache-2.0](LICENSE). Os textos de atos oficiais em `docs/normas/` são de domínio público (Lei nº 9.610/98, art. 8º, IV).

---

## English

**Lastro** ("backing", as in the asset behind a currency) is an open-source tool that continuously checks
whether institutions regulated by the Central Bank of Brazil comply with the cybersecurity requirements of
**CMN Resolution 5,274/2025** and **BCB Resolution 538/2025**. Those rules move from "have a policy" to
"prove it technically, again and again".

- **Collectors** extract facts from Keycloak, Terraform, certificates (CA/CRL), manual evidence and a mobile SDK manifest.
- **OPA/Rego policies** (one per control, all unit-tested) make every compliance decision deterministically. No LLM decides compliance.
- **Outputs:** Markdown/HTML gap report, JSON, **SARIF for GitHub Code Scanning**, and a draft of the annual report sections.
- **Proof of concept:** a fictitious "lab bank" in two versions. The compliant one yields zero findings. The faulty one yields exactly the 20 planted errors, no more and no less. Eleven mutation scripts each break one control, and CI checks that only that control fails.

Part C (`mobile/`) adds a Kotlin Multiplatform SDK. It signs each transaction with a non-exportable key in the
Secure Enclave or AndroidKeyStore, pins certificates, propagates a trace-id, and uses App Attest or Play Integrity.
It also emits the security manifest that the core reads. The proof of concept uses mitmproxy against a Ktor backend.

Quick start: `pip install -e ".[dev]" && brew install opa && lastro lab scan banco-falho -f all -o out/`.
The documentation is in Portuguese because the target users and the regulations are Brazilian. This tool is
not a certification, audit or legal opinion.

---

## Passo a passo para rodar a POC

Os comandos partem da raiz do repositório. Tudo roda localmente, com dados fictícios, sem banco real e sem credenciais.

### Pré-requisitos

| Ferramenta | Para quê | Instalação (macOS) |
|---|---|---|
| Python 3.12+ | CLI do núcleo (Parte B) | `brew install python@3.12` |
| OPA | Motor de políticas | `brew install opa` |
| JDK 17 | SDK, backend e app Android (Parte C) | `brew install --cask temurin@17` |
| mitmproxy | Ataques simulados da Parte C | `brew install mitmproxy` |
| Xcode + XcodeGen | App iOS no simulador | App Store e `brew install xcodegen` |
| Android SDK + emulador | App Android | Android Studio (crie um AVD) |

Para a Parte B bastam Python e OPA. Os demais itens são só para a Parte C.

### Parte B: núcleo (catálogo, políticas e banco de laboratório)

1. Crie o ambiente e instale o Lastro:
   ```bash
   python3.12 -m venv .venv && source .venv/bin/activate
   pip install -e ".[dev]"
   ```
2. Valide o catálogo e rode os testes das políticas:
   ```bash
   lastro catalog validate
   opa test policies
   ```
3. Gere a AC fictícia e avalie os dois bancos de laboratório:
   ```bash
   lastro lab preparar
   lastro lab scan banco-conforme -f all -o out/banco-conforme   # esperado: 11 conformes
   lastro lab scan banco-falho -f all -o out/banco-falho         # esperado: 11 não conformes, 20 violações
   ```
4. Compare o resultado com o gabarito ([`lab/banco-falho/ERROS_ESPERADOS.md`](lab/banco-falho/ERROS_ESPERADOS.md)) e abra o relatório:
   ```bash
   open out/banco-falho/relatorio.html
   ```
5. Rode o teste de mutação (cada mutação deve reprovar só o próprio controle):
   ```bash
   lastro lab mutacoes
   ```
6. Rode a suíte completa (inclui os critérios da POC):
   ```bash
   pytest
   ```
7. (Opcional) Regere todas as evidências em `docs/evidencias/`:
   ```bash
   scripts/gerar_evidencias.sh
   ```

O critério "alertas na aba Security" é verificado pelo workflow [`lastro-lab.yml`](.github/workflows/lastro-lab.yml), que roda a cada push em `main`.

### Parte C: SDK mobile, backend e apps

1. Entre na pasta e gere o certificado TLS fictício e os pins (uma vez):
   ```bash
   cd mobile
   poc/preparar_tls.sh
   ```
2. Rode os testes do SDK, do backend e do Android:
   ```bash
   ./gradlew :sdk:jvmTest :sdk:iosSimulatorArm64Test :backend-mock:test :banco-lab-android:testDebugUnitTest
   ```
3. Critérios 1, 2 e 3 (adulteração, pinning e trace-id) com o cliente JVM e o mitmproxy:
   ```bash
   poc/poc_parte_c.sh
   ```
4. Mesmos critérios e a chave não exportável no **simulador iOS**:
   ```bash
   poc/poc_ios.sh
   ```
5. Mesmos critérios no **Android** (com um emulador aberto ou um aparelho conectado via `adb`):
   ```bash
   poc/poc_android.sh
   ```
6. Critério 6 (o núcleo lê o manifesto do SDK). Precisa do `.venv` da Parte B e de ter rodado o passo 4:
   ```bash
   poc/poc_manifesto.sh
   ```

Cada roteiro imprime `OK` ou `FALHOU` por verificação e sobe e derruba sozinho o backend e o mitmproxy.
Com `--evidencias`, os roteiros copiam os resultados para `docs/evidencias/parte-c/`.

### Usando os apps à mão

1. Suba o backend e deixe-o rodando:
   ```bash
   cd mobile && ./gradlew :backend-mock:run
   ```
2. **iOS:** em outro terminal, gere e abra o projeto, escolha um simulador de iPhone e aperte ⌘R:
   ```bash
   cd mobile/banco-lab-ios && xcodegen generate && open BancoLab.xcodeproj
   ```
   **Android:** instale e abra o app no emulador:
   ```bash
   cd mobile && ./gradlew :banco-lab-android:installDebug
   ```
3. No app, toque em **Registrar dispositivo** e depois em **Enviar Pix assinado**. O resultado mostra o trace-id, que também aparece no log do mock SPI:
   ```bash
   tail -f mobile/build/mock-spi/mock-spi.log
   ```
4. Para parar o backend, aperte **Ctrl+C** no terminal dele. Se ele ficou em segundo plano:
   ```bash
   lsof -ti tcp:8443 | xargs kill
   ```

Se você rodar `poc/preparar_tls.sh` de novo, compile os apps outra vez: os pins ficam gravados no app na hora do build.
App Attest e StrongBox/TEE só funcionam em aparelho físico (veja [mobile/README.md](mobile/README.md)).
