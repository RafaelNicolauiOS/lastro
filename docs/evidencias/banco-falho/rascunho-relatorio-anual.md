# Rascunho: relatório anual de segurança cibernética

**Banco Lab S.A. (fictício)** · data-base 2027-03-31

> ⚠️ **Rascunho gerado automaticamente pelo Lastro 0.1.0 em 2026-12-02T17:55:30+00:00.**
> Ele organiza as evidências coletadas nas seções exigidas pelo art. 8º, § 1º, incisos III, IV e V,
> da Resolução CMN 4.893/2021 e da Resolução BCB 85/2021 (redação das CMN 5.274/2025 e BCB 538/2025).
> **Não substitui** a análise, a redação e a aprovação da instituição. Trechos `[PREENCHER]` exigem revisão humana.

## 1. Incidentes relevantes no ambiente cibernético (art. 8º, § 1º, III)

| ID | Data | Descrição | Impacto | Situação |
|---|---|---|---|---|
| INC-2026-004 | 2026-03-14 | Tentativa de credential stuffing contra o internet banking, bloqueada pelo WAF | Sem indisponibilidade nem vazamento | encerrado |
| INC-2027-002 | 2027-03-01 | Vazamento em base de um provedor de tecnologia do Pix (terceiro) com nome e chave Pix de clientes | Baixo risco; sem dados de autenticação | encerrado |
| INC-2027-005 | 2027-03-10 | Phishing contra e-mail corporativo, sem relação com o Pix | Credenciais de 2 colaboradores trocadas | encerrado |

## 2. Testes de continuidade de negócios (art. 8º, § 1º, IV)

| Data | Cenário de indisponibilidade | Resultado | Observações |
|---|---|---|---|
| 2026-06-20 | Indisponibilidade da região primária de nuvem | RTO de 42 min dentro da meta de 60 min | Failover do SPI validado com o mock do BCB |

## 3. Testes de intrusão, varreduras e planos de ação (art. 8º, § 1º, V)

### 3.1 Teste de intrusão (art. 22-A)

- **Data de execução:** 2025-08-15
- **Executor:** Empresa Fictícia de Testes de Intrusão Ltda. · independente: sim
- **Relatório:** evidencias/pentest-2026-05.pdf

| Vulnerabilidade | Severidade | Responsável | Prazo |
|---|---|---|---|
| PT-2026-01 | alta | time-api-pix | 2026-07-10 |
| PT-2026-02 | media | time-mobile | 2026-08-30 |
| PT-2026-03 | critica | **sem plano** | - |

### 3.2 Varreduras e análises periódicas (art. 3º, § 8º)

| Data | Ferramenta | Escopo | Achados críticos/altos | Plano de ação |
|---|---|---|---:|---|
| 2026-10-01 | Scanner fictício de vulnerabilidades | rede corporativa e VPC Pix | 0 | não se aplica |

### 3.3 Lacunas apontadas pelos controles automatizados

| Controle | Base normativa | Achado | Plano de ação |
|---|---|---|---|
| `ACESSO-EXT-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 9º, III; BCB 85/2021 (BCB 538/2025): art. 3º, § 9º, III | Cliente de acesso externo acesso-remoto usa o fluxo 'browser', que não exige MFA obrigatório | [PREENCHER: responsável e prazo] |
| `CERT-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 12, IV; BCB 85/2021 (BCB 538/2025): art. 3º, § 12, IV | Certificado CN=api.interna.banco-lab.example,O=Banco Lab (FICTICIO),C=BR expirou em 2027-03-28T00:00:00Z | [PREENCHER: responsável e prazo] |
| `CERT-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 12, IV; BCB 85/2021 (BCB 538/2025): art. 3º, § 12, IV | Certificado CN=legado.banco-lab.example,O=Banco Lab (FICTICIO),C=BR não tem responsável (dono) no inventário | [PREENCHER: responsável e prazo] |
| `CERT-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 12, IV; BCB 85/2021 (BCB 538/2025): art. 3º, § 12, IV | Certificado CN=spi.banco-lab.example,O=Banco Lab (FICTICIO),C=BR (serial b4b5501dc1dd4fbb) está revogado e continua em uso | [PREENCHER: responsável e prazo] |
| `FRAUDE-DICT-01` | BCB 1/2020 (Regulamento Pix) (BCB 587/2026): Regulamento do Pix, art. 78-HB, parágrafo único, e art. 78-HC, § 1º | Marcação M-2027-0002 de 2027-03-01 sem aviso ao usuário (art. 78-HB, parágrafo único) | [PREENCHER: responsável e prazo] |
| `FRAUDE-DICT-01` | BCB 1/2020 (Regulamento Pix) (BCB 587/2026): Regulamento do Pix, art. 78-HB, parágrafo único, e art. 78-HC, § 1º | Aviso da marcação M-2027-0003 não informa: canal de revisão | [PREENCHER: responsável e prazo] |
| `FRAUDE-DICT-01` | BCB 1/2020 (Regulamento Pix) (BCB 587/2026): Regulamento do Pix, art. 78-HB, parágrafo único, e art. 78-HC, § 1º | Pedido de revisão da marcação M-2027-0001 recebido em 2027-02-15 segue sem resposta: 44 dias (prazo configurado: 7) | [PREENCHER: responsável e prazo] |
| `INCID-PIX-01` | BCB 1/2020 (Regulamento Pix) (BCB 587/2026): Regulamento do Pix, art. 32, VIII | Incidente INC-2027-002 com dados pessoais na infraestrutura do Pix não foi comunicado aos titulares (exigido mesmo se o incidente for de terceiro ou sem risco relevante) | [PREENCHER: responsável e prazo] |
| `INTEG-MOB-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, e; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, e | App banco-lab-android sem certificate pinning com pin reserva (mínimo 2 pins) | [PREENCHER: responsável e prazo] |
| `INTEL-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 2º, XIV; BCB 85/2021 (BCB 538/2025): art. 3º, § 2º, XIV | Alerta A-2026-014 recebido em 2026-09-10 segue 'aberto' além do prazo de 30 dias | [PREENCHER: responsável e prazo] |
| `INTEL-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 2º, XIV; BCB 85/2021 (BCB 538/2025): art. 3º, § 2º, XIV | Monitoramento não cobre: grupos_privados | [PREENCHER: responsável e prazo] |
| `ISOL-PIX-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, b; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, b | Recurso do ambiente Pix aws_instance.pix_relatorios está na VPC aws_vpc.corporativa, que não é dedicada ao Pix | [PREENCHER: responsável e prazo] |
| `ISOL-PIX-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, b; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, b | Peering aws_vpc_peering_connection.pix_corp conecta a VPC do Pix a outra VPC (aws_vpc.pix <-> aws_vpc.corporativa) | [PREENCHER: responsável e prazo] |
| `LOG-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 7º, I, II e III; BCB 85/2021 (BCB 538/2025): art. 3º, § 7º, I, II e III | Trilha aws_cloudtrail.principal sem validação de integridade dos logs | [PREENCHER: responsável e prazo] |
| `LOG-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 7º, I, II e III; BCB 85/2021 (BCB 538/2025): art. 3º, § 7º, I, II e III | Log de auditoria aws_cloudwatch_log_group.auditoria_spi retém por 30 dias; o mínimo configurado é 365 | [PREENCHER: responsável e prazo] |
| `MFA-PIX-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, a; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, a | Usuário joao.str tem acesso administrativo ao ambiente str sem MFA (OTP ou WebAuthn) configurado | [PREENCHER: responsável e prazo] |
| `PENTEST-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 8º, IV, e art. 22-A, I, II e III; BCB 85/2021 (BCB 538/2025): art. 3º, § 8º, IV, e art. 22-A, I, II e III | Último teste de intrusão em 2025-08-15: passou do prazo de 12 meses | [PREENCHER: responsável e prazo] |
| `PENTEST-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 8º, IV, e art. 22-A, I, II e III; BCB 85/2021 (BCB 538/2025): art. 3º, § 8º, IV, e art. 22-A, I, II e III | Vulnerabilidade PT-2026-03 (critica) do pentest sem plano de ação com responsável | [PREENCHER: responsável e prazo] |
| `REDE-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 11, I e II; BCB 85/2021 (BCB 538/2025): art. 3º, § 11, I e II | Recurso crítico aws_instance.dict_cache aceita conexões de 0.0.0.0/0 nas portas 22-22 via aws_security_group.spi | [PREENCHER: responsável e prazo] |
| `REDE-01` | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 11, I e II; BCB 85/2021 (BCB 538/2025): art. 3º, § 11, I e II | Recurso crítico aws_instance.spi_gateway aceita conexões de 0.0.0.0/0 nas portas 22-22 via aws_security_group.spi | [PREENCHER: responsável e prazo] |

---
Situação dos controles na data-base: 0 conformes, 11 não conformes, 0 sem evidência, 0 não aplicáveis.
