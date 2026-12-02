# Pendências e notas de verificação normativa

## Conferência no texto oficial (fase 1)

Feita em **2026-11-28** a partir da API pública de normativos do Banco Central
(`https://www.bcb.gov.br/api/conteudo/app/normativos/exibenormativo`). As cópias em texto estão em
[`docs/normas/`](normas/), para auditoria:

| Arquivo | Ato |
|---|---|
| `cmn-5274-2025.txt` | Resolução CMN nº 5.274, de 18/12/2025 (altera a CMN 4.893/2021) |
| `bcb-538-2025.txt` | Resolução BCB nº 538, de 18/12/2025 (altera a BCB 85/2021) |
| `cmn-4893-2021-compilada.txt` | CMN 4.893/2021 com as alterações |
| `bcb-85-2021-compilada.txt` | BCB 85/2021 com as alterações |

Resultado:

- **Toda a numeração da seção 6 do briefing confere** com a CMN 5.274/2025: art. 3º, §§ 2º, 3º, 6º a 12;
  art. 3º-A, I, a–f e II; art. 8º, § 1º, III–V; arts. 22-A, 22-B, 23 (VIII–X) e 24 (III–V).
- **A BCB 538/2025 usa a mesma numeração** da CMN 5.274/2025 em todos os dispositivos acima, **exceto o art. 24**.
- Nenhum controle do catálogo ficou com `artigo: "VERIFICAR"`. Todos têm `verificado_em: 2026-11-28`.

## Divergências encontradas no briefing

1. **Art. 24 (regulamentação futura):** a BCB 538/2025 **não** altera o art. 24 da BCB 85/2021. O controle
   `REG-FUTURA-01` cita só a CMN 5.274/2025.
2. **PSAVs:** o briefing inclui as prestadoras de serviços de ativos virtuais no público da BCB 538/2025, mas a
   ementa da BCB 538/2025 menciona apenas instituições de pagamento, corretoras e distribuidoras de TVM e
   corretoras de câmbio. **Pendente:** confirmar em qual ato a política de segurança cibernética passa a valer
   para as PSAVs antes de citar isso na documentação pública.
3. **Prazo de adequação:** as duas resoluções dão até **1º/03/2026** e entram em vigor na publicação (18/12/2025). Confere.

## Decisões de interpretação (revisar com o jurídico/compliance)

| Controle | Decisão técnica | Por quê |
|---|---|---|
| LOG-01 | Retenção mínima é **parâmetro** (`log_retencao_minima_dias`, padrão 365) | A norma manda definir a retenção "de acordo com o tipo de processamento", sem fixar prazo |
| LOG-01 | "Retenção segura" = validação de integridade do CloudTrail + KMS no log group | § 7º, III não detalha o mecanismo |
| ACESSO-EXT-01 | Cliente externo = atributo `lastro.acesso_externo=true` no Keycloak | O IdP não sabe, sozinho, o que é "ambiente externo" |
| MFA-PIX-01 | Papel administrativo Pix/STR = papel com atributos `ambiente` e `administrativo=true` | Convenção explícita, auditável |
| INTEL-01 | Prazo de tratamento de alerta é parâmetro (`intel_sla_alerta_dias`, padrão 30) | A norma não fixa prazo |
| PENTEST-01 | "Periodicidade mínima anual" = no máximo 12 meses entre a execução e a data de referência | Leitura literal do art. 22-A, I |
| REDE-01 | Crítico = `criticidade=critica` **ou** ambiente Pix/STR | § 11, I destaca o ambiente de produção e os processos críticos |
| INTEG-MOB-01 | Exige 2 pins (principal + reserva) | Boa prática para não derrubar o app na troca de certificado |

## Parte C (fase 6): decisões e pendências

| Tema | Decisão ou pendência |
|---|---|
| `INTEG-MOB-01` aceita `tee` | O TEE do Android é hardware isolado; StrongBox é preferido, mas nem todo aparelho tem. Chave em software continua reprovada |
| App Attest | **Pendente:** validar em iPhone físico com time de desenvolvedor e a capacidade App Attest. O verificador do backend está implementado conforme a documentação da Apple e testado com cadeia sintética |
| Play Integrity | Implementado no app, mas a verificação do token exige um projeto Google Cloud e a API do Google. No laboratório o backend registra o aparelho como `nao_verificada` |
| Android em hardware | **Pendente:** rodar `mobile/poc/poc_android.sh` em aparelho físico. O emulador não tem TEE nem StrongBox: a exportação é bloqueada pelo AndroidKeyStore, mas a chave é `software` |
| Simulador iOS | No Xcode 27 deste Mac (Apple Silicon) o simulador criou a chave com o token do Secure Enclave e recusou a exportação. Mesmo assim, vale repetir no iPhone físico |
| Builds de laboratório | Só builds de debug em emulador ou simulador aceitam chave em software (`runtimeConfig`). O manifesto vem sempre da configuração de produção |
| Integridade antes da assinatura (art. 3º-A, I, e) | O backend revalida valor, chave de destino, hash do corpo assinado e trace-id antes de o HSM simulado assinar a mensagem SPI |
| Chave da instituição x terceiros (art. 3º-A, I, f) | No mock, a chave fica dentro da classe `Hsm`, sem acesso pelo montador da mensagem. Em produção, isso é HSM ou KMS com política sem principals de terceiros (controle planejado `CHAVE-TERC-01`) |

## Res. BCB 587/2026: prazos que o BCB ainda vai definir

Os controles `INCID-PIX-01` e `FRAUDE-DICT-01` valem a partir de **1º/2/2027** (campo `vigente_desde`). Antes disso
saem como `nao_aplicavel`, com o motivo "ainda não exigível". Texto conferido em 2026-12-02.

| Parâmetro (`lastro.yaml`) | Controle | Situação | Valor no laboratório |
|---|---|---|---|
| `incid_pix_prazo_dias` | INCID-PIX-01 | **VERIFICAR:** o art. 32, VIII remete a "documento específico" do BCB, ainda não publicado | 5 |
| `dict_aviso_prazo_dias` | FRAUDE-DICT-01 | **VERIFICAR:** o art. 78-HB não fixa prazo para o aviso | 2 |
| `dict_revisao_prazo_dias` | FRAUDE-DICT-01 | **VERIFICAR:** o prazo de 7 dias para responder à contestação só apareceu na imprensa; não está no texto da 587 | 7 |

Sem o parâmetro, o prazo correspondente **não é avaliado**. As demais regras (existência e conteúdo do aviso,
comunicação a todos os titulares, procedimento testado) valem sempre.

Decisões de interpretação:
- A classificação de um incidente (envolve a infraestrutura do Pix e tem dados pessoais) é registrada pela
  equipe; o Lastro não a deduz. Responsável pelo incidente e risco não entram na regra, como manda a norma.
- Só contam marcações no DICT e incidentes com ciência a partir da vigência.
- CPF/CNPJ e chave Pix dos exports do DICT são pseudonimizados (HMAC-SHA-256) pelo coletor; defina
  `LASTRO_SAL_PSEUDONIMIZACAO` para hashes estáveis entre execuções.

## Fora do escopo desta entrega

- **Fase 5** (mapeamento ao Prowler): opcional, não iniciada.
- Coletores Okta/Entra: citados no catálogo como fontes futuras; só o Keycloak está implementado.
- A coleta Keycloak **online** foi testada contra uma API simulada; não foi testada contra um Keycloak real
  porque o ambiente de desenvolvimento não tinha Docker.
