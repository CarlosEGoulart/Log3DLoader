# Especificação 007 — Exportação de load-plan.xlsx

## Rastreabilidade

- **Issue:** [#15](https://github.com/CarlosEGoulart/Log3DLoader/issues/15)
- **Estado:** Em refinamento; issue canônica #15 criada antes destes documentos pelo `create_spec_issue.py`; entrevista guiada não iniciada.

## Objetivo

Exportar o plano atual como arquivo `load-plan.xlsx` determinístico e genérico: workbook com abas e estrutura PDA1006-like em inglês, 15 colunas de carga, seis orientações, dois controles de empilhamento e `Loading Order`, sem dados operacionais específicos de cliente. A vertical slice inclui API de exportação e ação de download no frontend com feedback de sucesso/erro.

## Contexto e dependências

- `002-editor-cargas-containers` (**Validada**, issue #3): itens, canonicalização, totais e template de container que alimentam o workbook.
- `003-validacao-fisica-composicao` (**Validada**, issue #5): a exportação rejeita composição inválida com `422` estruturado, sem inventar semântica física nova.
- `004-semantica-lifo-paradas` (**Validada**, issue #9): `Loading Order`/`stop_group` é coluna do workbook, mantendo a semântica de grupo de parada já validada.
- `005-solver-alocador-inicial` (**Validada**, issue #11): plano empacotado é fonte opcional de posições; exportar sem empacotamento também é válido.
- `006-prova-do-minimo` (**Validada**, issue #13): indicador `proven`/`not_proven` permanece contrato da API e não muda com a exportação.
- `docs/specs.md`: workbook genérico PDA1006-like e determinístico; nomes e semântica de colunas em inglês; 15 colunas de carga, seis orientações, dois controles de empilhamento e `Loading Order`; **foco REA obrigatório:** download/export e semântica de colunas.

## Escopo da vertical slice

### Domínio

- Geração determinística do workbook XLSX a partir de container template + itens/quantidades da `002` (+ container template de container), com abas e colunas estáveis.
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

_(a confirmar na entrevista guiada; nada foi fechado ainda)_

## Perguntas em aberto

- A entrevista guiada ainda não foi conduzida; decisões de escopo ficam registradas aqui antes da implementação.

## Critérios de aceite

- [ ] O arquivo exportado mantém o nome genérico `load-plan.xlsx` e estrutura PDA1006-like com nomes e semântica de colunas em inglês, incluindo 15 colunas de carga, seis orientações, dois controles de empilhamento e `Loading Order`.
- [ ] A exportação é determinística: a mesma composição normalizada produz o mesmo workbook, com testes de reprodutibilidade.
- [ ] Nenhum dado operacional específico (Millpar, PDA1006, diretórios, margens) aparece no workbook nem no núcleo.
- [ ] A API documenta a rota de exportação em OpenAPI com `422` estruturado para composição inválida, sem quebrar contratos das specs `002`–`006`.
- [ ] O frontend oferece a ação de download com feedback de sucesso/erro, bilíngue `en`/`pt-BR` e acessível em teclado e viewport móvel.
- [ ] Testes de domínio, API, browser com wheel instalada, lint, type-check, build, audit, validadores e CI passam sem regressão das specs `002`–`006`.
- [ ] Evidência REA dos fluxos de download/export e semântica de colunas separa observado, inferido e desconhecido, com IDs e limitações.

## Plano de execução frontend

- **Jornada:** montar a composição no editor, executar **Export xlsx**, ver feedback de sucesso/erro e baixar `load-plan.xlsx`.
- **Telas/estados:** planejador de carga existente com novo botão de exportação; estados vazio, carregando, sucesso e erro; nenhuma tela nova.
- **Contrato:** rota de exportação documentada em OpenAPI; frontend dispara o download a partir da resposta da API.
- **i18n e acessibilidade:** `en`/`pt-BR`, status anunciados, labels, teclado e viewport móvel.
- **Testes e gates:** Vitest, integração API real, browser contra wheel, lint, type-check, build e CI.
- **Critérios visuais/funcionais:** feedback inequívoco de sucesso/erro; arquivo só é anunciado quando a API responde com o workbook.
