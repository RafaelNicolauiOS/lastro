# Relatório de lacunas: Banco Lab Conforme (fictício)

> Gerado pelo **Lastro 0.1.0** em 2026-12-02T18:21:04+00:00 · data de referência **2027-03-31**.
> Ferramenta técnica de apoio. Não é certificação, auditoria nem parecer jurídico (ver DISCLAIMER.md).

## Resumo

| Status | Controles |
|---|---:|
| ✅ Conforme | 11 |
| ❌ Não conforme | 0 |
| ⚠️ Sem evidência | 0 |
| ➖ Não aplicável | 0 |
| **Total avaliado** | **11** |

Violações encontradas: **0**.

| Controle | Severidade | Status | Violações | Base normativa |
|---|---|---|---:|---|
| `ACESSO-EXT-01` MFA obrigatório em todo acesso a partir de ambiente externo | alta | Conforme | 0 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 9º, III; BCB 85/2021 (BCB 538/2025): art. 3º, § 9º, III |
| `CERT-01` Certificados válidos, não revogados e com responsável | critica | Conforme | 0 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 12, IV; BCB 85/2021 (BCB 538/2025): art. 3º, § 12, IV |
| `FRAUDE-DICT-01` Aviso ao usuário marcado por suspeita de fraude no DICT | alta | Conforme | 0 | BCB 1/2020 (Regulamento Pix) (BCB 587/2026): Regulamento do Pix, art. 78-HB, parágrafo único, e art. 78-HC, § 1º |
| `INCID-PIX-01` Comunicação ao cliente de incidente com dados pessoais na infraestrutura do Pix | alta | Conforme | 0 | BCB 1/2020 (Regulamento Pix) (BCB 587/2026): Regulamento do Pix, art. 32, VIII |
| `INTEG-MOB-01` Integridade fim a fim da transação iniciada no app móvel | alta | Conforme | 0 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, e; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, e |
| `INTEL-01` Inteligência cibernética contratada e alertas tratados | media | Conforme | 0 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 2º, XIV; BCB 85/2021 (BCB 538/2025): art. 3º, § 2º, XIV |
| `ISOL-PIX-01` Ambiente Pix isolado em VPC dedicada | critica | Conforme | 0 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, b; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, b |
| `LOG-01` Trilha de auditoria ativa, íntegra e com retenção mínima | alta | Conforme | 0 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 7º, I, II e III; BCB 85/2021 (BCB 538/2025): art. 3º, § 7º, I, II e III |
| `MFA-PIX-01` MFA para acesso administrativo aos ambientes Pix e STR | critica | Conforme | 0 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, a; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, a |
| `PENTEST-01` Teste de intrusão anual, independente e com plano de ação | alta | Conforme | 0 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 8º, IV, e art. 22-A, I, II e III; BCB 85/2021 (BCB 538/2025): art. 3º, § 8º, IV, e art. 22-A, I, II e III |
| `REDE-01` Nenhum recurso crítico com ingress aberto para a internet | critica | Conforme | 0 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 11, I e II; BCB 85/2021 (BCB 538/2025): art. 3º, § 11, I e II |

## Lacunas

Nenhuma lacuna nos controles automatizados.
## Checklist de verificação manual

Estes controles do catálogo ainda não têm política automatizada. A instituição precisa guardar a evidência indicada.

| Controle | Tipo | Base normativa | Evidência | Validade |
|---|---|---|---|---|
| `ACESSO-REV-01` Acesso restrito e revisão periódica de permissões, inclusive de terceiros | hibrido | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 9º, I e II; BCB 85/2021 (BCB 538/2025): art. 3º, § 9º, I e II | Registro da última revisão de acessos por sistema e lista de contas de terceiros com data de revisão | - |
| `CERT-02` Monitoramento de uso e guarda das chaves privadas | hibrido | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 12, I a III; BCB 85/2021 (BCB 538/2025): art. 3º, § 12, I a III | Política de acesso ao HSM/KMS e logs de uso das chaves | - |
| `CHAVE-TERC-01` Terceiros sem acesso às chaves privadas de assinatura | hibrido | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, f; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, f | Políticas de KMS/HSM sem principals de terceiros e declaração contratual | - |
| `CONFIG-01` Perfis de configuração segura de ativos | automatico | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 10, I a IV; BCB 85/2021 (BCB 538/2025): art. 3º, § 10, I a IV | Inventário de ativos com versão/patch e verificação de credenciais padrão | - |
| `CRED-SPI-01` Monitoramento e guarda de credenciais e certificados do SPI | automatico | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, d; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, d | Segredos do SPI em cofre gerenciado com rotação e alertas de uso | - |
| `CTRL-MIN-01` Procedimentos e controles mínimos da política de segurança cibernética | manual | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 2º, I a XIV; BCB 85/2021 (BCB 538/2025): art. 3º, § 2º, I a XIV | Tabela inciso -> controle implantado -> evidência (link/hash) -> responsável -> data da última revisão | 12 meses |
| `DEVSEC-01` Controles aplicados ao desenvolvimento seguro e a novas tecnologias | hibrido | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 3º, I e II; BCB 85/2021 (BCB 538/2025): art. 3º, § 3º, I e II | Configuração do pipeline com varreduras de segurança e registro de avaliações de novas tecnologias | - |
| `DOC-01` Guarda de documentação de controles, crise e pentest | manual | CMN 4.893/2021 (CMN 5.274/2025): art. 23, VIII, IX e X; BCB 85/2021 (BCB 538/2025): art. 23, VIII, IX e X | Lista dos documentos exigidos, local de guarda, data e prazo de retenção | 12 meses |
| `FRAUDE-01` Controles de prevenção, detecção e resposta a fraudes em SMF | manual | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, II; BCB 85/2021 (BCB 538/2025): art. 3º-A, II | Controles antifraude (prevenção, detecção, resposta), ferramentas, indicadores mensais e último teste | 12 meses |
| `ISOL-STR-01` Ambiente STR isolado em instância dedicada | automatico | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, c; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, c | Configuração Terraform do ambiente STR | - |
| `NUVEM-RSFN-01` Comunicação na RSFN tratada como serviço relevante | manual | CMN 4.893/2021 (CMN 5.274/2025): art. 22-B, caput, §§ 1º e 2º; BCB 85/2021 (BCB 538/2025): art. 22-B, caput, §§ 1º e 2º | Provedor RSFN, data da comunicação ao BCB, avaliação de riscos da contratação, cláusulas contratuais exigidas | 12 meses |
| `REDE-02` Monitoramento de conexões externas, VPN e acessos privilegiados atípicos | automatico | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 11, III a VI; BCB 85/2021 (BCB 538/2025): art. 3º, § 11, III a VI | Regras de alerta do SIEM/GuardDuty para conexões fora do horário e acessos privilegiados | - |
| `REG-FUTURA-01` Acompanhar regulamentação futura do BCB | acompanhamento | CMN 4.893/2021 (CMN 5.274/2025): art. 24, III, IV e V | Registro de acompanhamento de novas normas do BCB | - |
| `RELAT-ANUAL-01` Conteúdo mínimo do relatório anual | relatorio | CMN 4.893/2021 (CMN 5.274/2025): art. 8º, § 1º, III, IV e V; BCB 85/2021 (BCB 538/2025): art. 8º, § 1º, III, IV e V | Rascunho gerado por 'lastro run --formato anual', revisado e aprovado pela instituição | - |
| `TERC-DEV-01` Desenvolvimento seguro de sistemas de terceiros executados em recursos próprios | manual | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 6º; BCB 85/2021 (BCB 538/2025): art. 3º, § 6º | Por sistema de terceiro: fornecedor, sistema, data da avaliação, método (questionário, relatório SAST, certificação), resultado, plano de ação | 12 meses |
| `VULN-01` Varreduras periódicas e correção tempestiva de vulnerabilidades | hibrido | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 8º, I, II, III e V; BCB 85/2021 (BCB 538/2025): art. 3º, § 8º, I, II, III e V | Relatórios de varredura com data e SLA de correção por severidade | - |

## Fontes coletadas

- `idp` via **keycloak**: `lab/banco-conforme/keycloak/realm-export.json` (coletado em 2026-12-02T18:21:04+00:00)
- `infra` via **terraform**: `lab/banco-conforme/terraform` (coletado em 2026-12-02T18:21:04+00:00)
- `manual` via **manual**: `lab/banco-conforme/manual.yaml` (coletado em 2026-12-02T18:21:04+00:00)
- `certificados` via **ca-lab**: `lab/banco-conforme/certificados` (coletado em 2026-12-02T18:21:04+00:00)
- `mobile` via **mobile_manifest**: `lab/banco-conforme/mobile` (coletado em 2026-12-02T18:21:04+00:00)
- `fraude_dict` via **dict**: `lab/banco-conforme/dict` (coletado em 2026-12-02T18:21:04+00:00)
