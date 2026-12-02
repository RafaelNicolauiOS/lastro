# Erros plantados no Banco Lab Falho

Gabarito da POC. O `banco-falho` é uma cópia do `banco-conforme` com os 20 erros abaixo.
O Lastro precisa encontrar **exatamente** esses erros: 0 falso negativo, 0 falso positivo.
A versão legível por máquina está em [`esperado.yaml`](esperado.yaml), conferida por `tests/test_lab_poc.py`.

Data de referência do laboratório: **2027-03-31** (depois da vigência da Res. BCB 587/2026, em 1º/2/2027).

| # | Controle | Recurso | Erro plantado | Onde |
|---|---|---|---|---|
| 1 | MFA-PIX-01 | `usuario:joao.str` | Admin do STR (via grupo `/admins-str`) sem OTP; só tem a ação pendente `CONFIGURE_TOTP` | `keycloak/realm-export.json` |
| 2 | ACESSO-EXT-01 | `client:acesso-remoto` | Cliente externo sem override de fluxo: cai no `browser` padrão, que tem OTP só **condicional** | `keycloak/realm-export.json` |
| 3 | ISOL-PIX-01 | `aws_instance.pix_relatorios` | Recurso com `ambiente=pix` na VPC corporativa | `terraform/main.tf` |
| 4 | ISOL-PIX-01 | `aws_vpc_peering_connection.pix_corp` | Peering entre a VPC Pix e a corporativa | `terraform/main.tf` |
| 5 | REDE-01 | `aws_instance.spi_gateway` | `sg-spi` libera a porta 22 para `0.0.0.0/0` | `terraform/main.tf` |
| 6 | REDE-01 | `aws_instance.dict_cache` | Mesmo `sg-spi` aberto (o SG é compartilhado pelos dois recursos Pix) | `terraform/main.tf` |
| 7 | LOG-01 | `aws_cloudtrail.principal` | `enable_log_file_validation = false` | `terraform/main.tf` |
| 8 | LOG-01 | `aws_cloudwatch_log_group.auditoria_spi` | Retenção de 30 dias (mínimo configurado: 365) | `terraform/main.tf` |
| 9 | CERT-01 | `certificado:spi-assinatura.pem` | Certificado do SPI revogado na LCR e ainda em uso | `certificados/especificacao.yaml` |
| 10 | CERT-01 | `certificado:api-interna.pem` | Expirado 3 dias antes da data de referência | `certificados/especificacao.yaml` |
| 11 | CERT-01 | `certificado:legado.pem` | Certificado em uso fora do inventário (sem dono) | `certificados/inventario.yaml` |
| 12 | PENTEST-01 | `pentest` | Último pentest em 2025-08-15 (mais de 12 meses) | `manual.yaml` |
| 13 | PENTEST-01 | `pentest:PT-2026-03` | Vulnerabilidade crítica sem plano de ação | `manual.yaml` |
| 14 | INTEL-01 | `inteligencia:escopo` | Monitoramento não cobre grupos privados | `manual.yaml` |
| 15 | INTEL-01 | `alerta:A-2026-014` | Alerta aberto há 202 dias (prazo: 30) | `manual.yaml` |
| 16 | INTEG-MOB-01 | `app:banco-lab-android` | Pinning com um só pin (sem pin reserva) | `mobile/banco-lab-android.json` |
| 17 | INCID-PIX-01 | `incidente:INC-2027-002` | Incidente de **terceiro**, de baixo risco, com dados na infraestrutura do Pix e sem comunicação aos titulares | `manual.yaml` |
| 18 | FRAUDE-DICT-01 | `marcacao:M-2027-0002` | Marcação de fraude no DICT sem aviso ao usuário | `dict/avisos.csv` |
| 19 | FRAUDE-DICT-01 | `marcacao:M-2027-0003` | Aviso sem o canal para pedir revisão | `dict/avisos.csv` |
| 20 | FRAUDE-DICT-01 | `revisao:M-2027-0001` | Pedido de revisão sem resposta há 44 dias (prazo de laboratório: 7) | `dict/pedidos_revisao.csv` |

## Armadilhas de falso positivo (existem nos dois bancos e **não** podem gerar alerta)

- `diego.operador`: papel Pix **sem** acesso administrativo e sem MFA.
- `ex.admin`: admin Pix sem MFA, mas **desativado**.
- `intranet`: cliente sem MFA, mas não é de acesso externo.
- `aws_lb.site`: porta 443 aberta para a internet, mas `criticidade=baixa`.
- `aws_cloudwatch_log_group.debug_app`: retenção de 3 dias, mas não é log de auditoria.
- `auditoria_acessos`: retenção `0` (nunca expira) é conforme.
- Alerta `A-2027-007` em tratamento há 11 dias, dentro do prazo.
- `INC-2027-005`: incidente com dados pessoais **fora** da infraestrutura do Pix, sem comunicação.
- `M-2027-0000`: marcação de 20/1/2027, **antes** da vigência, sem aviso.
- Pedido de revisão de `M-2027-0003` recebido há 3 dias, ainda no prazo.
