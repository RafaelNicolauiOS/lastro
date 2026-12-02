# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Versionamento semântico.

## [0.3.0] - 2026-12-02

### Adicionado
- Controles `INCID-PIX-01` (comunicação de incidente com dados na infraestrutura do Pix, art. 32, VIII) e `FRAUDE-DICT-01` (aviso ao usuário marcado por fraude no DICT e tratamento da revisão, arts. 78-HB e 78-HC), da Res. BCB 587/2026.
- Campo `vigente_desde` no catálogo: antes da data, o controle sai como `nao_aplicavel` com o motivo.
- Coletor `lastro collect dict` para os exports do DICT, com pseudonimização de CPF/CNPJ e chave Pix.
- Laboratório com data de referência 31/3/2027, 4 novos erros plantados (gabarito com 20) e 2 novas mutações.

### Corrigido
- `scripts/gerar_evidencias.sh` não apaga mais as evidências da Parte C nem os alertas do Code Scanning.

## [0.2.0] - 2026-11-28

### Adicionado
- **Fase 6 (Parte C):** SDK Kotlin Multiplatform (`mobile/sdk`) com assinatura da transação no aparelho, certificate pinning com pin reserva, trace-id fim a fim, atestação e manifesto de segurança.
- Backend mock em Ktor com verificação de assinatura, proteção contra replay, verificador de App Attest, revalidação de integridade antes da assinatura da mensagem SPI, HSM simulado e mock SPI.
- Apps Banco Lab para iOS (SwiftUI, Secure Enclave, App Attest) e Android (Compose, AndroidKeyStore, Play Integrity).
- Roteiros da POC com mitmproxy (`mobile/poc/`) e evidências em `docs/evidencias/parte-c/`.

### Alterado
- `INTEG-MOB-01` passa a aceitar chave em TEE (hardware isolado do Android), além de Secure Enclave e StrongBox.

## [0.1.0] - 2026-11-28

### Adicionado
- **Fase 0:** estrutura do repositório, licença Apache-2.0, aviso legal, `pyproject.toml`, CI com ruff, mypy, pytest, `opa fmt`, `opa check`, `opa test` e regal.
- **Fase 1:** catálogo com 25 controles (9 implementados, 16 planejados no checklist manual), todos conferidos no texto oficial da CMN 5.274/2025 e da BCB 538/2025 (`docs/normas/`, `docs/pendencias.md`).
- **Fase 2:** CLI `lastro` (`catalog`, `collect`, `scan`, `run`, `lab`), coletores Keycloak (export e API), Terraform (HCL e `terraform show -json`), manual, certificados (AC, LCR, inventário) e manifesto mobile; 9 políticas Rego com 62 testes; laboratório `banco-conforme` / `banco-falho` com gabarito; 9 mutações.
- **Fase 3:** GitHub Action composta (`action.yml`) com SARIF para o Code Scanning e workflow de demonstração.
- **Fase 4:** relatórios Markdown, HTML, JSON, checklist manual e rascunho do relatório anual (art. 8º, § 1º, III a V).
