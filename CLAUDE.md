# Lastro (antigo complianceBC)

> Briefing do projeto para o Claude Code. Leia este arquivo inteiro antes de qualquer tarefa.
> Nome do projeto: **Lastro**. Em finanças, *lastro* é o que dá sustentação a um valor; aqui, é a evidência
> técnica que sustenta a declaração de conformidade. CLI: `lastro`. Pacote Python: `lastro`.

## Estado atual (2026-11-28)

- Fases **0 a 4 concluídas** (Parte B). POC B aprovada pelo mantenedor em 2026-11-28. Fase 6 (Parte C) entregue em `mobile/`: 4 de 6 critérios ok; App Attest e StrongBox/TEE dependem de aparelho físico. Fase 5 (Prowler) não iniciada.
- Desvios da estrutura da seção 4, por empacotamento Python: os coletores estão em `src/lastro/collectors/` e os
  templates em `src/lastro/reports/templates/`. O controle extra `INTEG-MOB-01` já consome o manifesto do SDK.
- 2026-12-02: `INCID-PIX-01` e `FRAUDE-DICT-01` (Res. BCB 587/2026, vigência 1º/2/2027) com campo `vigente_desde`; laboratório na data de referência 2027-03-31.
- Numeração normativa conferida no texto oficial: ver `docs/pendencias.md` e `docs/normas/`.

## 1. O que é

**Lastro** é uma ferramenta **open source** que verifica, de forma automatizada e contínua, a aderência de instituições reguladas pelo Banco Central do Brasil às exigências de segurança cibernética das normas:

| Norma | Altera | Público |
|---|---|---|
| **Resolução CMN nº 5.274/2025** | Resolução CMN nº 4.893/2021 | Bancos, financeiras e demais instituições financeiras |
| **Resolução BCB nº 538/2025** | Resolução BCB nº 85/2021 | Instituições de pagamento, corretoras/distribuidoras de TVM, corretoras de câmbio, PSAVs |

Publicadas em 18/12/2025, com prazo de adequação até 01/03/2026.

Princípio central: **as normas saíram do modelo "ter uma política" para o modelo "provar tecnicamente, de forma recorrente"**. O Lastro gera essa prova.

### O que a ferramenta NÃO é
- Não é certificação, auditoria nem parecer jurídico.
- Não substitui o pentest independente exigido (art. 22-A), mas verifica se existe evidência dele.
- Não automatiza 100% das exigências: parte delas é processo humano e vira checklist com evidência manual.

## 2. Escopo

O projeto tem duas partes. **A parte B vem primeiro; a C só começa quando a POC da B estiver aprovada.**

### Parte B: núcleo (CLI + catálogo + políticas)
1. **Catálogo normativo**: cada exigência vira um controle em YAML, com ID, artigo, tipo e evidência.
2. **Coletores**: extraem dados de fontes reais ou simuladas e normalizam em JSON.
3. **Motor de políticas**: OPA/Rego avalia o JSON normalizado, com um arquivo `.rego` por controle automatizável.
4. **Saídas**: relatório de lacunas (Markdown/HTML), SARIF (GitHub Code Scanning), JSON e um rascunho das seções do relatório anual (art. 8º, §1º).
5. **GitHub Action**, para rodar no CI de qualquer fintech.

### Parte C: SDK mobile + app de laboratório
1. **SDK KMP** (Kotlin Multiplatform; iOS + Android) com:
   - assinatura da transação no dispositivo (chave no Secure Enclave / StrongBox, não exportável);
   - certificate pinning;
   - `trace-id` fim a fim (rastreabilidade do toque no app até o backend);
   - atestação do dispositivo (App Attest / Play Integrity);
   - geração de um **manifesto de segurança** (JSON) que o núcleo B consome.
2. **App "Banco Lab"** (fictício) + backend mock em **Ktor**, para demonstrar e testar o SDK.

## 3. Stack e decisões

| Item | Decisão | Motivo |
|---|---|---|
| CLI | **Python 3.12+** com **Typer** | Simples de manter e de contribuir |
| Políticas | **OPA / Rego v1** (`import rego.v1`) | Determinístico, auditável, padrão de mercado |
| Catálogo | **YAML** validado por **JSON Schema** | Legível por humanos de compliance |
| Testes | **pytest** (CLI) + **`opa test`** (políticas) | Exige cobertura nas duas camadas |
| Lint | `ruff`, `mypy`, `opa fmt`, `regal` | Qualidade no CI |
| Laboratório | **Docker Compose** com **Keycloak** (IdP) e **LocalStack** (AWS) | Custo zero, sem banco real |
| Terraform | Lido via `terraform show -json` / Conftest, sem deploy obrigatório | Funciona sem credenciais |
| Mobile (C) | **KMP** + SwiftUI (iOS) + Compose (Android), backend **Ktor** | Stack já dominada pelo mantenedor |
| Licença | **Apache-2.0** | Amigável para empresas e inclui proteção de patente |
| IA | LLM **nunca decide** conformidade; só pode sugerir textos e explicações, sempre com revisão humana | Exigência implícita de auditabilidade |

## 4. Estrutura do repositório

```
lastro/
├── CLAUDE.md                     # este briefing
├── README.md                     # PT-BR, com seção em EN
├── DISCLAIMER.md
├── LICENSE                       # Apache-2.0
├── CONTRIBUTING.md
├── schema/control.schema.json    # schema dos controles
├── controls/                     # catálogo normativo
│   ├── acesso/
│   ├── rede/
│   ├── pix-str/
│   ├── certificados/
│   ├── rastreabilidade/
│   ├── vulnerabilidades/
│   ├── terceiros/
│   └── governanca/
├── policies/                     # 1 .rego por controle automático + *_test.rego
├── collectors/                   # keycloak, terraform, aws, manual, mobile_manifest
├── src/lastro/                  # código da CLI
│   ├── cli.py
│   ├── catalog.py
│   ├── engine.py                 # chama o OPA
│   ├── normalize.py
│   └── reports/
├── reports/templates/
├── lab/                          # laboratório da POC
│   ├── docker-compose.yml        # keycloak + localstack + mock-spi
│   ├── banco-conforme/
│   ├── banco-falho/
│   │   └── ERROS_ESPERADOS.md    # gabarito
│   ├── mutations/                # scripts que quebram 1 controle por vez
│   └── ca/                       # CA fictícia (OpenSSL) para certificados
├── tests/
├── action.yml                    # GitHub Action
├── .github/workflows/ci.yml
└── mobile/                       # Parte C (criar só na fase 6)
    ├── sdk/                      # KMP
    ├── banco-lab-ios/
    ├── banco-lab-android/
    └── backend-mock/             # Ktor
```

## 5. Modelo de controle

Todo controle segue o schema abaixo. Campos obrigatórios: `id`, `titulo`, `normas`, `tipo`, `severidade`, `evidencia`, `versao_norma`.

```yaml
id: MFA-PIX-01
titulo: MFA para acesso administrativo aos ambientes Pix e STR
descricao: >
  Todo usuário com papel administrativo em recursos do ambiente Pix ou STR
  deve ter autenticação multifator ativa.
normas:
  - { norma: "CMN 5.274/2025", altera: "CMN 4.893/2021", artigo: "art. 3º-A, I, a" }
  - { norma: "BCB 538/2025",   altera: "BCB 85/2021",   artigo: "art. 3º-A, I, a" }
versao_norma: "2025-12-18"
tipo: automatico            # automatico | manual | hibrido
severidade: critica         # critica | alta | media | baixa
fontes: [keycloak, okta, entra]
politica: policies/mfa_pix.rego
evidencia: "Export do IdP com usuários admin dos recursos com tag pix/str"
mutacao: lab/mutations/remove_otp_admin_pix.sh
```

Regra: **todo controle `automatico` ou `hibrido` precisa ter política, teste Rego e mutação.** Controles `manual` precisam de modelo de evidência e regra de validade (ex.: no máximo 12 meses).

## 6. Mapa normativo (base do catálogo)

Referência: o texto da CMN 4.893/2021 alterado pela CMN 5.274/2025. A BCB 85/2021, alterada pela BCB 538/2025, tem estrutura equivalente.

> ⚠️ **TAREFA OBRIGATÓRIA na fase 1:** conferir cada artigo e inciso no texto oficial (normativos.bcb.gov.br) antes de fechar o catálogo, porque a numeração abaixo veio de resumos secundários. Na BCB 85 a numeração pode diferir; registre as duas.

| Tema | Dispositivo | Resumo da exigência | Tipo provável |
|---|---|---|---|
| Controles mínimos | art. 3º, §2º | Lista de 14 controles mínimos (autenticação, criptografia, inteligência cibernética etc.) | misto |
| Desenvolvimento seguro / novas tecnologias | art. 3º, §3º | Controles valem também para o desenvolvimento de sistemas e a adoção de novas tecnologias | hibrido |
| Sistemas de terceiros | art. 3º, §6º | Verificar o desenvolvimento seguro de sistemas de prestadores que rodam em recursos próprios | manual |
| Rastreabilidade | art. 3º, §7º | Trilhas de auditoria fim a fim, retenção por tipo de processamento, guarda segura | automatico |
| Vulnerabilidades | art. 3º, §8º | Testes periódicos, varredura de dispositivos não autorizados, correção tempestiva | hibrido |
| Controle de acesso | art. 3º, §9º | Acesso só para usuários/dispositivos autorizados, revisão periódica (inclusive de terceiros), MFA para acesso externo | automatico |
| Configuração segura | art. 3º, §10 | Ciclo de vida de ativos, patches, troca de senhas e padrões de acesso | automatico |
| Proteção de rede | art. 3º, §11 | Segmentação, firewall, monitoramento de conexões externas (inclusive fora do expediente), VPN, acessos privilegiados atípicos | automatico |
| Certificados digitais | art. 3º, §12 | Monitorar uso, proteger chave privada, impedir compartilhamento, checar revogação | automatico |
| Pix/STR: MFA admin | art. 3º-A, I, a | MFA no acesso administrativo aos ambientes Pix e STR | automatico |
| Pix: isolamento | art. 3º-A, I, b | Isolamento físico e lógico; instância dedicada em nuvem | automatico |
| STR: isolamento | art. 3º-A, I, c | Idem para STR | automatico |
| Credenciais/certificados SPI | art. 3º-A, I, d | Monitoramento e guarda de credenciais e certificados, sobretudo no SPI | automatico |
| Integridade antes da assinatura | art. 3º-A, I, e | Validação de integridade fim a fim antes de assinar mensagens | hibrido (Parte C) |
| Chave privada x terceiros | art. 3º-A, I, f | Prestadores terceiros não podem acessar as chaves privadas de assinatura | hibrido |
| Fraude | art. 3º-A, II | Controles para prevenir, detectar e responder a fraudes | manual |
| Relatório anual | art. 8º, §1º | Incluir incidentes relevantes, testes de continuidade, pentest e varreduras com plano de ação | saída do relatório |
| Pentest | art. 22-A | Anual, independente e imparcial, por especialista, com resultados e plano de correção documentados | manual |
| Nuvem / RSFN | art. 22-B | Comunicação na RSFN tratada como serviço relevante para as regras de nuvem | manual |
| Documentação | art. 23 | Guardar registros, critérios de crise e resultados de pentest | manual |
| Regulamentação futura | art. 24 | BCB vai regulamentar prazos de retomada e integração por interfaces | acompanhar |

## 7. Controles do MVP (fase 2)

| ID | Controle | Fonte no lab | Mutação |
|---|---|---|---|
| MFA-PIX-01 | MFA para admin Pix/STR | Keycloak | remover OTP de 1 admin Pix |
| ISOL-PIX-01 | Ambiente Pix isolado (VPC/conta dedicada) | Terraform | mover instância Pix para a VPC compartilhada |
| ACESSO-EXT-01 | MFA em todo acesso externo/VPN | Keycloak | desativar MFA no client "vpn" |
| REDE-01 | Nenhum recurso crítico com ingress `0.0.0.0/0` | Terraform | abrir a porta 22 para `0.0.0.0/0` |
| LOG-01 | Trilha de auditoria ativa e retenção ≥ mínimo configurado | Terraform/LocalStack | retenção = 7 dias |
| CERT-01 | Certificados válidos, não revogados, com dono | CA do lab | trocar por certificado revogado |
| PENTEST-01 | Pentest independente nos últimos 12 meses + plano de ação | `manual.yaml` | data = 13 meses atrás |
| INTEL-01 | Inteligência cibernética contratada + alertas tratados | `manual.yaml` | remover a evidência |

## 8. Laboratório e critério de POC aprovada

Não há acesso a banco real. **Tudo é testado no "banco de laboratório" fictício.**

- `lab/banco-conforme/`: tudo certo. Precisa ter **0 falso positivo**.
- `lab/banco-falho/`: erros plantados e documentados em `ERROS_ESPERADOS.md`. A ferramenta precisa achar **exatamente** esses erros: **0 falso negativo, 0 falso positivo**.
- `lab/mutations/`: cada script parte do banco conforme e quebra **um** controle; o teste espera que **só** esse controle falhe.

POC da Parte B aprovada quando:
- [x] os 8 controles do MVP têm política + teste Rego + mutação (+ INTEG-MOB-01)
- [x] `banco-conforme` passa 100% e `banco-falho` bate com o gabarito
- [x] o teste de mutação roda no CI e passa
- [x] a GitHub Action publica SARIF e os alertas aparecem na aba Security (ver `docs/evidencias/`)
- [x] o relatório de lacunas em Markdown é gerado

POC da Parte C aprovada quando:
- [x] alterar o valor via mitmproxy faz o backend rejeitar (assinatura não bate)
- [x] o mitmproxy com certificado próprio faz o app recusar a conexão (pinning)
- [x] um `trace-id` é rastreável do app até o log do mock SPI
- [~] a chave fica no Secure Enclave/StrongBox e a tentativa de export falha (iOS ok; Android falta aparelho físico)
- [ ] App Attest validado em **iPhone físico** (não funciona no simulador): verificador pronto, falta o aparelho
- [x] o manifesto do SDK é lido pelo núcleo B e marca os controles correspondentes

## 9. Roadmap

| Fase | Entrega | Pronto quando |
|---|---|---|
| 0 | Esqueleto do repo, CI, licença, disclaimer, schema | CI verde com lint e um teste trivial |
| 1 | Catálogo YAML completo, conferido no texto oficial | Todos os controles validam no schema; artigos conferidos |
| 2 | CLI `collect`/`scan` + 8 políticas do MVP + lab | Critérios da POC B (exceto Action) |
| 3 | GitHub Action + SARIF | Alertas na aba Security de um repo de exemplo |
| 4 | Relatório HTML + checklist manual + rascunho do relatório anual | Relatório gerado a partir do lab |
| 5 | Mapeamento contribuído ao Prowler (opcional) | PR aberto |
| 6 | Parte C: SDK KMP + Banco Lab + backend Ktor | Critérios da POC C |

## 10. CLI esperada

```bash
lastro catalog list [--tema pix-str] [--tipo automatico]
lastro catalog validate
lastro collect keycloak --url http://localhost:8080 --realm banco-falho -o input/idp.json
lastro collect terraform lab/banco-falho/terraform -o input/infra.json
lastro collect manual lab/banco-falho/manual.yaml -o input/manual.json
lastro scan --input input/ --format md|html|json|sarif -o out/
lastro lab up | down | mutate <ID>
```

Formato de saída por controle: `id`, `status` (`conforme` | `nao_conforme` | `sem_evidencia` | `nao_aplicavel`), `violacoes[]`, `normas[]`, `evidencia_usada`.

## 11. Regras de trabalho para o Claude

1. **TDD sempre**: escreva o teste (pytest ou `opa test`) e a mutação antes da política ou do código.
2. **Uma fase por vez.** Não comece a fase seguinte sem cumprir os critérios da atual.
3. **Nunca invente artigo de norma.** Se não tiver certeza do dispositivo, marque `artigo: "VERIFICAR"` e registre em `docs/pendencias.md`.
4. **Nenhum dado real**: nada de nomes de bancos, IPs, usuários ou configurações reais, inclusive de empregadores anteriores do mantenedor. Tudo no lab é fictício (`banco-lab`, `10.x`, `*.example`).
5. **Nenhum segredo no repositório**: chaves da CA do lab são geradas por script e ficam no `.gitignore`.
6. **LLM não decide conformidade.** Toda decisão vem de regra Rego determinística.
7. Commits no padrão **Conventional Commits** (`feat:`, `fix:`, `test:`, `docs:`), pequenos e com mensagem em português.
8. Código e identificadores em inglês; documentação, catálogo e mensagens ao usuário em **português**.
9. Antes de criar repositório remoto, fazer push ou publicar qualquer coisa, **pergunte ao mantenedor**.
10. Ao terminar cada fase, atualize o checklist deste arquivo e o `CHANGELOG.md`.

## 12. DISCLAIMER (copiar para `DISCLAIMER.md`)

> O Lastro é uma ferramenta técnica de apoio. Ele **não constitui certificação, auditoria, parecer jurídico nem garantia de conformidade** com normas do Conselho Monetário Nacional ou do Banco Central do Brasil. O mapeamento normativo reflete uma interpretação técnica dos mantenedores e pode conter erros ou ficar desatualizado. A responsabilidade pela conformidade é sempre da instituição regulada. Os textos de atos oficiais citados são de domínio público (Lei nº 9.610/98, art. 8º, IV).

## 13. Primeira tarefa

Executar a **Fase 0**:
1. Criar a estrutura de pastas da seção 4 (sem `mobile/`).
2. `pyproject.toml` com Typer, PyYAML, jsonschema, pytest, ruff e mypy.
3. `schema/control.schema.json` conforme a seção 5.
4. Um controle de exemplo (`MFA-PIX-01`) + `policies/mfa_pix.rego` + `policies/mfa_pix_test.rego`.
5. `.github/workflows/ci.yml` rodando ruff, mypy, pytest, `opa fmt --diff` e `opa test`.
6. README inicial, LICENSE Apache-2.0, DISCLAIMER.md e CONTRIBUTING.md.
7. Mostrar o resultado e **aguardar aprovação** antes da Fase 1.
