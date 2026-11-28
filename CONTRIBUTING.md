# Como contribuir

Obrigado por ajudar! O Lastro é usado como **prova técnica** de conformidade, então cada mudança precisa ser auditável.

## Ambiente

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
brew install opa          # ou https://www.openpolicyagent.org/docs/#running-opa
lastro lab preparar       # gera a AC fictícia do laboratório
```

## Regras do projeto

1. **TDD sempre.** Escreva o teste (`pytest` ou `opa test`) e a mutação antes da política ou do código.
2. **Nunca invente artigo de norma.** Sem certeza do dispositivo, use `artigo: "VERIFICAR"` e registre em `docs/pendencias.md`.
3. **Nenhum dado real:** nada de nomes de instituições, IPs, usuários ou configurações reais. Use `banco-lab`, `10.x`, `*.example`.
4. **Nenhum segredo no repositório.** Chaves da AC do laboratório são geradas por `lab/ca/gerar_ca.py` e ficam no `.gitignore`.
5. **LLM não decide conformidade.** Toda decisão vem de uma regra Rego determinística. Coletores só extraem fatos.
6. Commits no padrão **Conventional Commits**, em português (`feat:`, `fix:`, `test:`, `docs:`).
7. Código e identificadores em inglês; documentação, catálogo e mensagens ao usuário em português.

## Adicionando um controle automatizado

1. `controls/<tema>/<ID>.yaml`, validado por `schema/control.schema.json` (`lastro catalog validate`).
2. `policies/<nome>_test.rego` primeiro, depois `policies/<nome>.rego` com `package lastro.controles.<id_em_snake_case>`.
   O pacote expõe `violacoes` (conjunto de `{recurso, mensagem, local}`), `sem_evidencia` e, se fizer sentido, `nao_aplicavel`.
3. `lab/mutations/<nome>.sh`: recebe a cópia do `banco-conforme` e quebra **só** esse controle.
4. Se o controle aparecer no `banco-falho`, atualize `esperado.yaml` **e** `ERROS_ESPERADOS.md` (um teste confere os dois).
5. Rode tudo:

```bash
ruff check . && ruff format --check . && mypy
opa fmt --list --fail policies && opa check --strict policies && opa test policies
pytest
lastro lab mutacoes
```

## Contrato de entrada das políticas

Cada coletor grava um envelope `{lastro_formato, tipo, fonte, origem, coletado_em, dados}`. O motor junta os
envelopes em `input.<tipo>` (`idp`, `infra`, `manual`, `certificados`, `mobile`) e acrescenta
`input.meta.data_referencia` e `input.meta.parametros`. Veja os testes Rego para exemplos completos de cada tipo.
