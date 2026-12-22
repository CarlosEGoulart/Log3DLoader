# Especificação 007 — Exportação de load-plan.xlsx

## Rastreabilidade

- **Issue:** [#15](https://github.com/CarlosEGoulart/Log3DLoader/issues/15)
- **Estado:** Validada; issue canônica [#15](https://github.com/CarlosEGoulart/Log3DLoader/issues/15) fechada pelo merge da [PR #16](https://github.com/CarlosEGoulart/Log3DLoader/pull/16) em `23702c6dfc4a17ba914224e35d8325d11a9c1dab`. Os quatro jobs da CI passaram na SHA final `a4f2c99c777caeb68edf9f77e05ef96f9988b964` ([run 50862354513](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50862354513)); todos os critérios de aceite abaixo foram verificados.

## Objetivo

Exportar o plano atual como arquivo `load-plan.xlsx` determinístico e genérico: workbook com abas e estrutura PDA1006-like em inglês, 15 colunas de carga, seis orientações, dois controles de empilhamento e `Loading Order`, sem dados operacionais específicos de cliente. A vertical slice inclui API de exportação e ação de download no frontend com feedback de sucesso/erro.

## Contexto e dependências

- `002-editor-cargas-containers` (**Validada**, issue #3): itens, canonicalização, totais e template de container que alimentam o workbook.
- `003-validacao-fisica-composicao` (**Validada**, issue #5): a exportação rejeita composição inválida com `422` estruturado, sem inventar semântica física nova.
- `004-semantica-lifo-paradas` (**Validada**, issue #9): `Loading Order`/`stop_group` é coluna do workbook, mantendo a semântica de grupo de parada já validada.
- `005-solver-alocador-inicial` (**Validada**, issue #11): o empacotamento não é pré-requisito; posições do solver ficam fora do workbook conforme decisão da entrevista.
- `006-prova-do-minimo` (**Validada**, issue #13): indicador `proven`/`not_proven` permanece contrato da API e não muda com a exportação.
- `docs/specs.md`: workbook genérico PDA1006-like e determinístico; nomes e semântica de colunas em inglês; 15 colunas de carga, seis orientações, dois controles de empilhamento e `Loading Order`; **foco REA obrigatório:** download/export e semântica de colunas.

## Escopo da vertical slice

### Domínio

- Geração determinística do workbook XLSX a partir do template de container e dos itens/quantidades da `002`, com aba e colunas estáveis.
- Estrutura PDA1006-like: 15 colunas de carga, seis orientações, dois controles de empilhamento e `Loading Order` (grupo de parada da `004`).
- Nome de arquivo genérico `load-plan.xlsx`; nenhuma regra de cliente, margem ou nomenclatura operacional.
- Erros de domínio mapeados para `422` estruturado com caminho de campo não ambíguo.

### API

- Rota de exportação na API versionada, documentada em OpenAPI, que retorna o workbook como anexo binário com `Content-Type` e `Content-Disposition` corretos.
- `422` estruturado para composição malformada; rotas das `002`–`006` inalteradas.

### Frontend

- Ação de download no planejador de carga que baixa `load-plan.xlsx` da composição atual.
- Feedback de sucesso/erro acessível (`role="status"`), estados de carregando, bilíngue `en`/`pt-BR`, teclado e viewport móvel.
- Frontend não calcula o workbook; consome a resposta da API.

### Evidência e verificação

- Investigar com REA os fluxos de download/export e a semântica de colunas do oracle (bundle shipped e documentação pública), delimitando alvo, cenários, Evidence IDs e cobertura, distinguindo observado, inferido e desconhecido. Estrutura PDA1006-like é referência de layout, não equivalência funcional.
- TDD de domínio, API e frontend, integração browser com API real e wheel instalada, regressão da `002`–`006`, lint, type-check, build, audit, governança e CI.

## Fora de escopo

- Importação de `load-plan.xlsx` (spec `008`).
- Regras operacionais específicas da Millpar, PDA1006, CEA3022 ou TSW; margens e interpretação A/B.
- Persistência de planos em SQLite (`009`), visualização/edição 3D (`010`/`011`) e PDF (`012`).
- Alterações em `SCRIPTS_P2P` e integrações externas.

## Entradas e saídas

- **Entradas:** container template e itens da `002` no rascunho atual; nenhum parâmetro novo além da composição existente.
- **Saídas:** arquivo `load-plan.xlsx` (anexo binário) com abas/colunas determinísticas; erros `422` estruturados com caminho de campo.
- **Erros:** composição malformada em `422` estruturado; nenhum arquivo parcial ou silenciosamente vazio em caso de erro.

## Regras confirmadas

1. **Biblioteca XLSX (rodada 1):** `openpyxl` com metadados fixos (autor, created/modified e timestamps do container ZIP determinísticos), garantindo workbook byte a byte reprodutível.
2. **Reprodutibilidade (rodada 1):** critério **byte a byte** — a mesma composição normalizada produz arquivo com hash idêntico; teste fixa SHA-256 estável.
3. **Conteúdo do export (rodada 1):** apenas a composição manual (container template + itens/quantidades/orientações/`Loading Order`); posições do solver (005/006) ficam fora do workbook.
4. **Layout canônico (rodada 2):** uma única aba `Cargo` em inglês com as **15 colunas de carga** aprovadas: `Item ID`, `Description`, `Length`, `Width`, `Height`, `Weight`, `Quantity`, `Total Weight`, `Loading Order`, `Allow Items Above`, `Allow Items Below`, `Orientation` (um dos seis valores L/W/H por eixo), `Container Length`, `Container Width`, `Container Height`; o `Max Payload` integra o bloco de cabeçalho do container (não conta como coluna de carga). As seis orientações são os valores permitidos da coluna `Orientation`; os dois controles de empilhamento são `Allow Items Above`/`Allow Items Below`.
5. **Rota de exportação (rodada 2):** `POST /api/v1/compositions/export` recebendo a mesma composição do pack e devolvendo o workbook como anexo binário com `Content-Disposition`; erros de shape em `422` estruturado.
6. **Composição vazia (rodada 2):** a API devolve workbook válido apenas com cabeçalhos e zero linhas de carga, coerente com o comportamento da `005`; nenhum erro.

## Perguntas em aberto

_(nenhuma; decisões das rodadas 1 e 2 registradas acima e plano aprovado explicitamente)_

## Critérios de aceite

- [x] O arquivo exportado mantém o nome genérico `load-plan.xlsx` e estrutura PDA1006-like com nomes e semântica de colunas em inglês, incluindo 15 colunas de carga, seis orientações, dois controles de empilhamento e `Loading Order`.
- [x] A exportação é determinística **byte a byte**: a mesma composição normalizada produz workbook com hash idêntico, com testes de reprodutibilidade fixando SHA-256 estável.
- [x] Nenhum dado operacional específico (Millpar, PDA1006, diretórios, margens) aparece no workbook nem no núcleo.
- [x] A API documenta a rota de exportação em OpenAPI com `422` estruturado para composição inválida, sem quebrar contratos das specs `002`–`006`.
- [x] O frontend oferece a ação de download com feedback de sucesso/erro, bilíngue `en`/`pt-BR` e acessível em teclado e viewport móvel.
- [x] Testes de domínio, API, browser com wheel instalada, lint, type-check, build, audit, validadores e CI passam sem regressão das specs `002`–`006`.
- [x] Evidência REA dos fluxos de download/export e semântica de colunas separa observado, inferido e desconhecido, com IDs e limitações.

## Plano de execução frontend

- **Jornada:** montar a composição no editor, executar **Export xlsx**, ver feedback de sucesso/erro e baixar `load-plan.xlsx`.
- **Telas/estados:** planejador de carga existente com novo botão de exportação; estados vazio, carregando, sucesso e erro; nenhuma tela nova.
- **Contrato:** rota de exportação documentada em OpenAPI; frontend dispara o download a partir da resposta da API.
- **i18n e acessibilidade:** `en`/`pt-BR`, status anunciados, labels, teclado e viewport móvel.
- **Testes e gates:** Vitest, integração API real, browser contra wheel, lint, type-check, build e CI.
- **Critérios visuais/funcionais:** feedback inequívoco de sucesso/erro; arquivo só é anunciado quando a API responde com o workbook.
