# Rascunho: relatório anual de segurança cibernética

**Banco Lab S.A. (fictício)** · data-base 2027-03-31

> ⚠️ **Rascunho gerado automaticamente pelo Lastro 0.1.0 em 2026-12-02T18:21:04+00:00.**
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

- **Data de execução:** 2026-05-10
- **Executor:** Empresa Fictícia de Testes de Intrusão Ltda. · independente: sim
- **Relatório:** evidencias/pentest-2026-05.pdf

| Vulnerabilidade | Severidade | Responsável | Prazo |
|---|---|---|---|
| PT-2026-01 | alta | time-api-pix | 2026-07-10 |
| PT-2026-02 | media | time-mobile | 2026-08-30 |

### 3.2 Varreduras e análises periódicas (art. 3º, § 8º)

| Data | Ferramenta | Escopo | Achados críticos/altos | Plano de ação |
|---|---|---|---:|---|
| 2026-10-01 | Scanner fictício de vulnerabilidades | rede corporativa e VPC Pix | 0 | não se aplica |

### 3.3 Lacunas apontadas pelos controles automatizados

Os controles automatizados não apontaram lacunas na data-base.

---
Situação dos controles na data-base: 11 conformes, 0 não conformes, 0 sem evidência, 0 não aplicáveis.
