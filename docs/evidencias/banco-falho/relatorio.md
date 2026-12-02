# Relatório de lacunas: Banco Lab Falho (fictício)

> Gerado pelo **Lastro 0.1.0** em 2026-12-02T17:55:30+00:00 · data de referência **2027-03-31**.
> Ferramenta técnica de apoio. Não é certificação, auditoria nem parecer jurídico (ver DISCLAIMER.md).

## Resumo

| Status | Controles |
|---|---:|
| ✅ Conforme | 0 |
| ❌ Não conforme | 11 |
| ⚠️ Sem evidência | 0 |
| ➖ Não aplicável | 0 |
| **Total avaliado** | **11** |

Violações encontradas: **20**.

| Controle | Severidade | Status | Violações | Base normativa |
|---|---|---|---:|---|
| `ACESSO-EXT-01` MFA obrigatório em todo acesso a partir de ambiente externo | alta | Não conforme | 1 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 9º, III; BCB 85/2021 (BCB 538/2025): art. 3º, § 9º, III |
| `CERT-01` Certificados válidos, não revogados e com responsável | critica | Não conforme | 3 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 12, IV; BCB 85/2021 (BCB 538/2025): art. 3º, § 12, IV |
| `FRAUDE-DICT-01` Aviso ao usuário marcado por suspeita de fraude no DICT | alta | Não conforme | 3 | BCB 1/2020 (Regulamento Pix) (BCB 587/2026): Regulamento do Pix, art. 78-HB, parágrafo único, e art. 78-HC, § 1º |
| `INCID-PIX-01` Comunicação ao cliente de incidente com dados pessoais na infraestrutura do Pix | alta | Não conforme | 1 | BCB 1/2020 (Regulamento Pix) (BCB 587/2026): Regulamento do Pix, art. 32, VIII |
| `INTEG-MOB-01` Integridade fim a fim da transação iniciada no app móvel | alta | Não conforme | 1 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, e; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, e |
| `INTEL-01` Inteligência cibernética contratada e alertas tratados | media | Não conforme | 2 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 2º, XIV; BCB 85/2021 (BCB 538/2025): art. 3º, § 2º, XIV |
| `ISOL-PIX-01` Ambiente Pix isolado em VPC dedicada | critica | Não conforme | 2 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, b; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, b |
| `LOG-01` Trilha de auditoria ativa, íntegra e com retenção mínima | alta | Não conforme | 2 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 7º, I, II e III; BCB 85/2021 (BCB 538/2025): art. 3º, § 7º, I, II e III |
| `MFA-PIX-01` MFA para acesso administrativo aos ambientes Pix e STR | critica | Não conforme | 1 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, a; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, a |
| `PENTEST-01` Teste de intrusão anual, independente e com plano de ação | alta | Não conforme | 2 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 8º, IV, e art. 22-A, I, II e III; BCB 85/2021 (BCB 538/2025): art. 3º, § 8º, IV, e art. 22-A, I, II e III |
| `REDE-01` Nenhum recurso crítico com ingress aberto para a internet | critica | Não conforme | 2 | CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 11, I e II; BCB 85/2021 (BCB 538/2025): art. 3º, § 11, I e II |

## Lacunas

### ACESSO-EXT-01: MFA obrigatório em todo acesso a partir de ambiente externo

- **Status:** Não conforme · **Severidade:** alta
- **Base normativa:** CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 9º, III; BCB 85/2021 (BCB 538/2025): art. 3º, § 9º, III
- **Evidência usada:** keycloak:lab/banco-falho/keycloak/realm-export.json

1. `client:acesso-remoto`: Cliente de acesso externo acesso-remoto usa o fluxo 'browser', que não exige MFA obrigatório (lab/banco-falho/keycloak/realm-export.json:243)
### CERT-01: Certificados válidos, não revogados e com responsável

- **Status:** Não conforme · **Severidade:** critica
- **Base normativa:** CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 12, IV; BCB 85/2021 (BCB 538/2025): art. 3º, § 12, IV
- **Evidência usada:** ca-lab:lab/banco-falho/certificados

1. `certificado:api-interna.pem`: Certificado CN=api.interna.banco-lab.example,O=Banco Lab (FICTICIO),C=BR expirou em 2027-03-28T00:00:00Z (lab/banco-falho/certificados/em_uso/api-interna.pem)
1. `certificado:legado.pem`: Certificado CN=legado.banco-lab.example,O=Banco Lab (FICTICIO),C=BR não tem responsável (dono) no inventário (lab/banco-falho/certificados/em_uso/legado.pem)
1. `certificado:spi-assinatura.pem`: Certificado CN=spi.banco-lab.example,O=Banco Lab (FICTICIO),C=BR (serial b4b5501dc1dd4fbb) está revogado e continua em uso (lab/banco-falho/certificados/em_uso/spi-assinatura.pem)
### FRAUDE-DICT-01: Aviso ao usuário marcado por suspeita de fraude no DICT

- **Status:** Não conforme · **Severidade:** alta
- **Base normativa:** BCB 1/2020 (Regulamento Pix) (BCB 587/2026): Regulamento do Pix, art. 78-HB, parágrafo único, e art. 78-HC, § 1º
- **Evidência usada:** dict:lab/banco-falho/dict

1. `marcacao:M-2027-0002`: Marcação M-2027-0002 de 2027-03-01 sem aviso ao usuário (art. 78-HB, parágrafo único) (lab/banco-falho/dict/marcacoes.csv:4)
1. `marcacao:M-2027-0003`: Aviso da marcação M-2027-0003 não informa: canal de revisão (lab/banco-falho/dict/marcacoes.csv:5)
1. `revisao:M-2027-0001`: Pedido de revisão da marcação M-2027-0001 recebido em 2027-02-15 segue sem resposta: 44 dias (prazo configurado: 7) (lab/banco-falho/dict/marcacoes.csv:3)
### INCID-PIX-01: Comunicação ao cliente de incidente com dados pessoais na infraestrutura do Pix

- **Status:** Não conforme · **Severidade:** alta
- **Base normativa:** BCB 1/2020 (Regulamento Pix) (BCB 587/2026): Regulamento do Pix, art. 32, VIII
- **Evidência usada:** manual:lab/banco-falho/manual.yaml

1. `incidente:INC-2027-002`: Incidente INC-2027-002 com dados pessoais na infraestrutura do Pix não foi comunicado aos titulares (exigido mesmo se o incidente for de terceiro ou sem risco relevante) (lab/banco-falho/manual.yaml:39)
### INTEG-MOB-01: Integridade fim a fim da transação iniciada no app móvel

- **Status:** Não conforme · **Severidade:** alta
- **Base normativa:** CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, e; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, e
- **Evidência usada:** mobile_manifest:lab/banco-falho/mobile

1. `app:banco-lab-android`: App banco-lab-android sem certificate pinning com pin reserva (mínimo 2 pins) (lab/banco-falho/mobile/banco-lab-android.json:4)
### INTEL-01: Inteligência cibernética contratada e alertas tratados

- **Status:** Não conforme · **Severidade:** media
- **Base normativa:** CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 2º, XIV; BCB 85/2021 (BCB 538/2025): art. 3º, § 2º, XIV
- **Evidência usada:** manual:lab/banco-falho/manual.yaml

1. `alerta:A-2026-014`: Alerta A-2026-014 recebido em 2026-09-10 segue 'aberto' além do prazo de 30 dias (lab/banco-falho/manual.yaml:24)
1. `inteligencia:escopo`: Monitoramento não cobre: grupos_privados (lab/banco-falho/manual.yaml:24)
### ISOL-PIX-01: Ambiente Pix isolado em VPC dedicada

- **Status:** Não conforme · **Severidade:** critica
- **Base normativa:** CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, b; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, b
- **Evidência usada:** terraform:lab/banco-falho/terraform

1. `aws_instance.pix_relatorios`: Recurso do ambiente Pix aws_instance.pix_relatorios está na VPC aws_vpc.corporativa, que não é dedicada ao Pix (lab/banco-falho/terraform/main.tf:123)
1. `aws_vpc_peering_connection.pix_corp`: Peering aws_vpc_peering_connection.pix_corp conecta a VPC do Pix a outra VPC (aws_vpc.pix <-> aws_vpc.corporativa) (lab/banco-falho/terraform/main.tf:131)
### LOG-01: Trilha de auditoria ativa, íntegra e com retenção mínima

- **Status:** Não conforme · **Severidade:** alta
- **Base normativa:** CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 7º, I, II e III; BCB 85/2021 (BCB 538/2025): art. 3º, § 7º, I, II e III
- **Evidência usada:** terraform:lab/banco-falho/terraform

1. `aws_cloudtrail.principal`: Trilha aws_cloudtrail.principal sem validação de integridade dos logs (lab/banco-falho/terraform/main.tf:151)
1. `aws_cloudwatch_log_group.auditoria_spi`: Log de auditoria aws_cloudwatch_log_group.auditoria_spi retém por 30 dias; o mínimo configurado é 365 (lab/banco-falho/terraform/main.tf:160)
### MFA-PIX-01: MFA para acesso administrativo aos ambientes Pix e STR

- **Status:** Não conforme · **Severidade:** critica
- **Base normativa:** CMN 4.893/2021 (CMN 5.274/2025): art. 3º-A, I, a; BCB 85/2021 (BCB 538/2025): art. 3º-A, I, a
- **Evidência usada:** keycloak:lab/banco-falho/keycloak/realm-export.json

1. `usuario:joao.str`: Usuário joao.str tem acesso administrativo ao ambiente str sem MFA (OTP ou WebAuthn) configurado (lab/banco-falho/keycloak/realm-export.json:206)
### PENTEST-01: Teste de intrusão anual, independente e com plano de ação

- **Status:** Não conforme · **Severidade:** alta
- **Base normativa:** CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 8º, IV, e art. 22-A, I, II e III; BCB 85/2021 (BCB 538/2025): art. 3º, § 8º, IV, e art. 22-A, I, II e III
- **Evidência usada:** manual:lab/banco-falho/manual.yaml

1. `pentest`: Último teste de intrusão em 2025-08-15: passou do prazo de 12 meses (lab/banco-falho/manual.yaml:6)
1. `pentest:PT-2026-03`: Vulnerabilidade PT-2026-03 (critica) do pentest sem plano de ação com responsável (lab/banco-falho/manual.yaml:6)
### REDE-01: Nenhum recurso crítico com ingress aberto para a internet

- **Status:** Não conforme · **Severidade:** critica
- **Base normativa:** CMN 4.893/2021 (CMN 5.274/2025): art. 3º, § 11, I e II; BCB 85/2021 (BCB 538/2025): art. 3º, § 11, I e II
- **Evidência usada:** terraform:lab/banco-falho/terraform

1. `aws_instance.dict_cache`: Recurso crítico aws_instance.dict_cache aceita conexões de 0.0.0.0/0 nas portas 22-22 via aws_security_group.spi (lab/banco-falho/terraform/main.tf:107)
1. `aws_instance.spi_gateway`: Recurso crítico aws_instance.spi_gateway aceita conexões de 0.0.0.0/0 nas portas 22-22 via aws_security_group.spi (lab/banco-falho/terraform/main.tf:99)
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

- `idp` via **keycloak**: `lab/banco-falho/keycloak/realm-export.json` (coletado em 2026-12-02T17:55:30+00:00)
- `infra` via **terraform**: `lab/banco-falho/terraform` (coletado em 2026-12-02T17:55:30+00:00)
- `manual` via **manual**: `lab/banco-falho/manual.yaml` (coletado em 2026-12-02T17:55:30+00:00)
- `certificados` via **ca-lab**: `lab/banco-falho/certificados` (coletado em 2026-12-02T17:55:30+00:00)
- `mobile` via **mobile_manifest**: `lab/banco-falho/mobile` (coletado em 2026-12-02T17:55:30+00:00)
- `fraude_dict` via **dict**: `lab/banco-falho/dict` (coletado em 2026-12-02T17:55:30+00:00)
