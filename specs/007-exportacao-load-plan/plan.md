# Plano de execução — 007

## Rastreabilidade

- **Issue:** [#15](https://github.com/CarlosEGoulart/Log3DLoader/issues/15)
- **Especificação:** `specs/007-exportacao-load-plan/spec.md`
- **Estado:** Validada; branch `feat/007-exportacao-load-plan-xlsx` criada da `main` em `13a20f1` (merge da PR #14); issue #15 criada antes destes documentos pelo `create_spec_issue.py`; decisões e plano aprovados explicitamente. Etapas 1–10 verificadas; [PR #16](https://github.com/CarlosEGoulart/Log3DLoader/pull/16) mergeada em `23702c6dfc4a17ba914224e35d8325d11a9c1dab` e issue #15 fechada.

## Pré-requisitos e dependências

- `002`–`006` validadas, PRs mergeadas e issues fechadas; `main` limpa em `13a20f1`.
- Branch `feat/007-exportacao-load-plan-xlsx` criada da `main`; issue [#15](https://github.com/CarlosEGoulart/Log3DLoader/issues/15) criada antes destes documentos.
- As duas rodadas da entrevista guiada estão registradas e o usuário aprovou explicitamente o plano em resposta à pergunta “Você aprova explicitamente o plano da SPEC 007 em `specs/007-exportacao-load-plan/plan.md` [...] para concluir a Etapa 1 e autorizar a execução da Etapa 2?” Nenhuma etapa de implementação foi iniciada.

## Estratégia de testes

1. Converter cada critério aprovado em testes de domínio, API e UI; capturar falhas RED causadas por comportamento ausente, sem confundir falha ambiental.
2. Implementar o mínimo para GREEN, refatorar e executar suites completas, incluindo regressão da `002`–`006`.
3. Usar fixtures determinísticas: composição vazia (workbook só com cabeçalhos), peça única, várias cargas com quantidades expandidas, grupo de parada (`Loading Order`), composição inválida (`422`), reprodutibilidade **byte a byte** da mesma composição normalizada (SHA-256 estável, metadados e timestamps do ZIP fixos) e permutação da entrada.
4. Testar contrato OpenAPI da exportação (binário, headers, `422`), regressão dos contratos da `002`–`006`; browser móvel/desktop com backend real e wheel instalada baixando o arquivo e validando conteúdo determinístico; CI com backend, frontend, integração e governança.
5. Antes do aceite executar lint, type-check, build, npm audit, validadores local/remoto, governança, `git diff --check`, `git fsck` e matriz individual de critérios.

## Estratégia de commits

- Cada etapa **concluída** corresponde a commit atômico `[SPEC 007][Etapa N] descrição` com escopo explícito; testes RED e implementação GREEN em commits separados.
- Adicionar apenas caminhos explícitos da etapa, nunca `git add -A`; revisar `git diff --cached --check` e `git diff --cached --stat` antes de cada commit.
- Marcar checklist somente após a verificação correspondente e registrar a evidência no mesmo commit. Não misturar alterações de specs futuras, nem fazer push direto em `main`.
- CI e evidência remota só são marcadas após execução na SHA publicada; merge preserva commits por etapa, issue #15 fecha pelo `Closes #15` e estado `Validada` só após merge/fechamento.

## Etapa 1 — Issue, branch, refinamento e rastreabilidade

- [x] Criar branch e issue canônica #15 antes dos documentos.
  - Ação: criar `feat/007-exportacao-load-plan-xlsx` da `main` e materializar a issue com objetivo, escopo, limites, frontend e critérios reais.
  - Verificação: issue [#15](https://github.com/CarlosEGoulart/Log3DLoader/issues/15) criada pelo `create_spec_issue.py` antes da materialização destes documentos (a resposta `{"number": 15}` antecede a escrita de `spec.md`/`plan.md`); branch `feat/007-exportacao-load-plan-xlsx` criada da `main` em `13a20f1`. Validação local/remoto é registrada na terceira tarefa desta etapa.
- [x] Conduzir entrevista guiada e obter aprovação explícita do plano materializado.
  - Ação: rodada 1 registrada: `openpyxl` com metadados fixos; reprodutibilidade byte a byte (hash estável); export apenas da composição manual, sem posições do solver. Rodada 2 registrada: aba única `Cargo` com 15 colunas de carga aprovadas (`Max Payload` no cabeçalho do container); rota `POST /api/v1/compositions/export` com anexo binário; composição vazia devolve workbook só com cabeçalhos.
  - Verificação: decisões registradas em `spec.md` (Regras confirmadas 1–6); após a publicação documental de `e73d1b2`, o usuário selecionou **“Aprovo o plano”** na pergunta explícita sobre `specs/007-exportacao-load-plan/plan.md`, autorizando concluir a Etapa 1 e iniciar a Etapa 2. A autorização da Etapa 2 não a marca como executada.
- [x] Validar e publicar documentação de refinamento, mantendo pendente a aprovação do plano.
  - Ação: conferir identidade da issue #15 em `spec.md`, `plan.md`, `specs/README.md` e `docs/specs.md`; registrar as decisões das duas rodadas, corrigir referências de estado e preservar `Em refinamento` até a aprovação explícita. Publicar apenas na branch da SPEC 007, sem iniciar a Etapa 2.
  - Verificação: `git merge-base main HEAD` = `13a20f170bd05efceb1f5ce76db361d10b846cc7`; branch remota publicada em `e73d1b21d606e9f2ca5646fb40cba081f0d51374`; `validate_specs.py` OK, `validate_issue_links.py` OK para a issue canônica #15, 35 testes de governança OK e `git diff --check` OK. A aprovação explícita posterior é registrada nesta atualização documental, ainda na Etapa 1.

## Etapa 2 — Investigação REA focalizada

- [x] Observar fluxos de download/export e semântica de colunas do oracle, se acessível.
  - Ação: skill REA carregada; cenário focal na documentação pública renderizada `https://cargoloader.pl/developers` via browser isolado + CDP loopback, sem login nem chamada autenticada; filtros focais por export/download, campos de item, redirect/orientação e endpoints.
  - Verificação: `evidencia-rea-etapa-2.md` registra observado/inferido/desconhecido com os IDs `ev_ae7b79268ac9f4d2d4694fca6582c46c4efa3b208e231ddc7375560ae812771e`, `ev_b779549921c2bc319ff3e3985d2e6bb1ff2986a4295ec489127dc92ff391f1ff`, `ev_131e06188c3702face450c34f3ddfe0ac93f42ef6f6af5b604cc0327763ffe99`, `ev_759958eefd46e29917056fc8b61b53a88c5a53dde8b3b7404c23f17ad6a1f127` e `ev_00002154a59853f84cf9448778c3deb046c524470e490b8d98fa56a9dcbdd6c3`. Observado: downloads documentados são .md da documentação e JPG de visualização; `/api/embed` usa 307; campos de item JSON (`stop_group`, `lifo_enabled`, `max_payload`) sem workbook nem coluna de orientação. Busca negativa de XLSX é delimitada à amostra capturada; limitações de captura (`policy_filtered`, attach posterior à carga) preservadas. Etapa 3 não iniciada.

## Etapa 3 — Testes RED do domínio de exportação

- [x] Cobrir workbook determinístico, colunas PDA1006-like, `Loading Order` e reprodutibilidade conforme decisões aprovadas.
  - Ação: novo `backend/tests/unit/domain/test_export.py` com 11 testes RED cobrindo nome genérico `load-plan.xlsx` e conteúdo XLSX real (assinatura ZIP), aba única `Cargo` com as 15 colunas aprovadas em inglês, `Max Payload` no bloco de cabeçalho do container fora das colunas de carga, linhas na ordem do rascunho com `Quantity`/`Total Weight`, `Loading Order` e controles `Allow Items Above/Below`, coluna `Orientation` com o primeiro valor permitido na ordem canônica das seis orientações, composição vazia só com cabeçalhos, reprodutibilidade byte a byte com intervalo >1 s entre chamadas (força timestamps/metadados fixos), invariância do conjunto de linhas sob permutação da entrada, ausência de tokens operacionais (Millpar/PDA1006/TSW/CEA3022/CDA1022/SCRIPTS_P2P) no conteúdo do workbook e `DomainValidationError` para draft inválido. `openpyxl` 3.1.5 já disponível no ambiente, então a falha não é ambiental.
  - Verificação: `python -X utf8 -m unittest backend.tests.unit.domain.test_export -v` (com `PYTHONPATH=backend/src`): 11 erros RED exatamente por `ModuleNotFoundError: No module named 'log3dloader.domain.export'`; suíte backend completa com 180 testes: 169 de regressão `002`–`006` passando e 11 erros RED novos. Etapa 4 (GREEN) não iniciada.

## Etapa 4 — Implementação GREEN do domínio

- [x] Implementar geração determinística do workbook reutilizando itens, totais e `stop_group` existentes.
  - Ação: novo `backend/src/log3dloader/domain/export.py` com `build_load_plan(draft) -> LoadPlanFile`, `EXPORT_FILENAME`, `CARGO_SHEET_NAME`, `CARGO_COLUMNS` (15 colunas), `ORIENTATIONS` na ordem canônica e bloco de cabeçalho do container com `Max Payload`; `openpyxl` declarado em `backend/pyproject.toml` (`openpyxl>=3.1,<4`). Determinismo byte a byte com metadados fixos (`created`/`modified`/`creator`), congelamento do `dcterms:modified` que o openpyxl carimba no save e reescrita do ZIP com ordem de entradas, `date_time` e `external_attr` fixos. Ajuste único no contrato RED: `Description` vazio round-trip como `None` no openpyxl.
  - Verificação: `backend.tests.unit.domain.test_export` 11/11 GREEN; suíte backend completa **180/180 OK** (regressão `002`–`006` intacta); `validate_specs.py` e `validate_issue_links.py` OK. Etapa 5 (RED da API) não iniciada.

## Etapa 5 — Testes RED da API

- [x] Testar rota de exportação, OpenAPI, workbook binário, `422` estruturado e regressão das rotas anteriores.
  - Ação: `backend/tests/api/test_export.py` adiciona nove cenários HTTP: anexo XLSX real com `Content-Type` e `Content-Disposition` genéricos; aba `Cargo` com 15 colunas em inglês e cabeçalho do container; unidades exatas convertidas e linhas manuais com `Loading Order`, orientação e controles de empilhamento; workbook vazio com cabeçalhos; hash idêntico para duas chamadas separadas por >1 s; erros `422` estruturados para shape e milímetro fracionário, sem anexo; contrato OpenAPI binário com `CompositionRequest` e `ApiErrorResponse`; regressão das rotas de validação e pack da `002`–`006`.
  - Verificação: `PYTHONPATH=backend/src python -X utf8 -m unittest backend.tests.api.test_export -v`: 8 RED causados exclusivamente pela rota ausente (`POST /api/v1/compositions/export` recebe `405 Method Not Allowed` devido ao mount da SPA, e `KeyError` do caminho no OpenAPI) e 1 teste de regressão verde. Suíte backend completa: 189 testes, 181 verdes (180 anteriores + regressão) e os mesmos 8 RED, sem falha ambiental. Etapa 6 (GREEN) não iniciada.

## Etapa 6 — Implementação GREEN da API

- [x] Expor rota de exportação documentada sem alterar contratos existentes.
  - Ação: `backend/src/log3dloader/api/routes.py` expõe `POST /api/v1/compositions/export` usando o `CompositionRequest` e `composition_to_domain` existentes, entrega os bytes de `build_load_plan` como anexo `load-plan.xlsx` com media type XLSX e documenta o binário `200` e o erro estruturado `422` no OpenAPI. Erros de request e de domínio continuam tratados pelos handlers existentes; nenhum contrato anterior foi alterado.
  - Verificação: `PYTHONPATH=backend/src python -X utf8 -m unittest backend.tests.api.test_export -v`: 9/9 GREEN; `PYTHONPATH=backend/src python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py'`: 189/189 OK. `validate_specs.py`, 35 testes de governança e `validate_issue_links.py` OK. Etapa 7 (RED do frontend) não iniciada.

## Etapa 7 — Testes RED do frontend

- [x] Testar ação de download, feedback de sucesso/erro, i18n, acessibilidade e integração com o planejador.
  - Ação: `frontend/src/tests/ExportPlanner.test.tsx` adiciona seis cenários de componente com API simulada: POST da composição manual atual (sem posições do solver), arquivo XLSX da resposta como `Blob` com nome `load-plan.xlsx` e liberação da URL temporária; composição vazia, loading anunciado e botão desabilitado até receber o binário; erro `422` estruturado sem download ou sucesso falso; falha de rede localizada em `pt-BR` sem arquivo vazio; alternância `en`/`pt-BR` com paridade de chaves e filename estável; operação via Enter em 375px e descarte de resposta obsoleta após edição do rascunho.
  - Verificação: `npm test -- --reporter=dot` em `frontend/`: 66 testes, **60 de regressão verdes e seis RED**, todos com `TestingLibraryElementError` por ausência do botão acessível `Export xlsx`/`Exportar xlsx` no planejador existente; nenhuma falha ambiental. `npm run type-check`, `npm run lint`, `validate_specs.py`, 35 testes de governança e `validate_issue_links.py` OK. Etapa 8 (GREEN do frontend) não iniciada.

## Etapa 8 — Implementação GREEN do frontend

- [x] Integrar ação de exportação ao planejador de carga com estados acessíveis.
  - Ação: `frontend/src/api/client.ts` envia a composição manual atual à rota de exportação e aceita apenas resposta XLSX com `Content-Disposition` esperado e corpo não vazio, preservando erros estruturados da API. `frontend/src/components/ExportControl.tsx` integra o download por `Blob` e URL temporária (liberada após o clique), loading/erro/sucesso via `ApiStatus`, cancelamento e descarte de resposta obsoleta após edição; botão nativo acessível também para composição vazia. `frontend/src/App.tsx` insere a ação no painel de cargas e `frontend/src/i18n/messages.ts` inclui as quatro mensagens correspondentes em `en`/`pt-BR`. Nenhuma posição do solver entra no POST.
  - Verificação: `npm test -- --run src/tests/ExportPlanner.test.tsx --reporter=dot`: 6/6 GREEN; suíte frontend `npm test -- --reporter=dot`: **66/66 OK**; `npm run type-check`, `npm run lint`, `npm run build` OK; suíte backend 189/189 OK, `validate_specs.py`, 35 testes de governança e `validate_issue_links.py` OK. Integração em browser real e wheel instalada pertence à Etapa 9, ainda não iniciada.

## Etapa 9 — Integração e CI

- [x] Exercitar API real e wheel instalada em browser móvel/desktop e atualizar CI quando necessário.
  - Ação: `frontend/tests/test_browser_smoke.py` acrescenta dois testes Playwright contra a API real de uma wheel construída/instalada isoladamente e o frontend compilado: download via teclado em composição vazia, download com item e `Loading Order` em `en` e `pt-BR`, filename e conteúdo reais (aba `Cargo`, cabeçalho, unidades e 15 colunas), SHA-256 idêntico entre downloads, payload sem posições do solver, viewport 375px/1280px sem scroll horizontal; composição inválida recebe `422` estruturado, alerta acessível e nenhum download. `.github/workflows/spec-governance.yml` passa a executar contratos de exportação explicitamente nos jobs backend/frontend; o job de integração existente descobre os testes novos de browser/wheel.
  - Verificação: `python -X utf8 -m unittest tests.test_browser_smoke.BrowserSmokeTests.test_export_downloads_deterministic_workbook_from_installed_wheel tests.test_browser_smoke.BrowserSmokeTests.test_export_rejects_invalid_draft_without_downloading -v`: 2/2 OK; `python -X utf8 -m unittest discover -s tests -p 'test_*.py' -v` em `frontend/`: **10/10 OK** (oito cenários de regressão e dois da exportação, móvel/desktop, wheel instalada); build de frontend e wheel durante setup OK. Backend 189/189, frontend Vitest 66/66, lint, type-check, `validate_specs.py`, 35 testes de governança e `validate_issue_links.py` OK. Execução remota da CI depende da PR e permanece na Etapa 10; não foi alegada aqui.

## Etapa 10 — Gates locais, PR e evidências remotas

- [x] Executar suíte completa, validadores e matriz individual de aceite.
  - Ação: [`matriz-aceite.md`](./matriz-aceite.md) confronta individualmente os sete critérios de `spec.md` com evidências de domínio, API, frontend, wheel instalada/browser, REA e gates; o encerramento administrativo é registrado após o merge.
  - Verificação: suíte backend **189/189 OK**, Vitest **66/66 OK**, browser Chromium contra wheel instalada **10/10 OK** em 375px/1280px; `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high` (0 vulnerabilidades); `validate_specs.py`, 35 testes de governança e `validate_issue_links.py` OK; `git diff --check` OK; `git fsck --no-reflogs` sem erro de integridade (apenas objetos dangling). CI com quatro jobs verdes na SHA final `a4f2c99c777caeb68edf9f77e05ef96f9988b964` ([run 50862354513](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50862354513)).
- [x] Abrir PR para `main` com `Closes #15` e confirmar jobs na SHA final.
  - Ação: [PR #16](https://github.com/CarlosEGoulart/Log3DLoader/pull/16) aberta como draft para `main` com `Closes #15` e promovida a pronta após os checks.
  - Verificação: PR criada via API do GitHub (HTTP 201); `validate`, `backend`, `frontend` e `integration` concluídos com `success` na SHA final `a4f2c99c777caeb68edf9f77e05ef96f9988b964` ([run 50862354513](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50862354513)).
- [x] Merge e encerramento administrativo no padrão da `002`/`004`/`005`/`006` (evidência na própria branch, sem branch separada de encerramento).
  - Ação: merge commit da PR #16 preservou os commits por etapa; a atualização documental de encerramento é feita na **mesma branch** da SPEC 007, depois do merge, sem nova issue ou branch.
  - Verificação: API GitHub confirmou PR #16 `merged=true`, merge commit `23702c6dfc4a17ba914224e35d8325d11a9c1dab`; issue #15 `closed` com `state_reason=completed`. `git checkout main` e `git pull --ff-only origin main` avançaram para esse merge; árvore `main...origin/main` limpa e validadores local/remoto OK.
  - Correção pós-merge: a PR documental #17 revelou um novo advisory alto de `parse5` no gate `npm audit`; `frontend/package.json` e `package-lock.json` atualizam `jsdom` para `^31.3.0` (que depende de `parse5` corrigido). Após a atualização, `npm audit --audit-level=high` encontrou 0 vulnerabilidades, Vitest **66/66**, lint, type-check e browser/wheel **10/10** passaram localmente. O resultado remoto da PR corretiva deve ser confirmado antes de seu merge.

## Plano de execução frontend

### Jornada do usuário

Montar ou editar a composição no planejador existente, executar **Export xlsx**, ver feedback de sucesso ou erro e baixar o arquivo `load-plan.xlsx` gerado pela API.

### Telas e componentes

Planejador de carga da `002`–`005` acrescido da ação de exportação (botão) e do feedback acessível; nenhuma tela nova.

### Estados de loading, vazio, sucesso e erro

Estados existentes preservados; novo estado informativo ao disparar o download e feedback explícito de sucesso/erro; composição inválida mostra o erro estruturado da API sem gerar arquivo.

### Contrato com a API

Rota de exportação documentada em OpenAPI que retorna o workbook como anexo binário com `Content-Disposition`; frontend dispara o download a partir da resposta e não recalcula o workbook.

### Internationalização

Textos `en`/`pt-BR` com paridade de chaves; botão, feedback de sucesso/erro e mensagens de erro localizados; nomes de colunas do workbook permanecem em inglês.

### Acessibilidade e responsividade

Labels, status anunciados (`role="status"`), foco visível, operação por teclado; largura móvel 375px e desktop sem overflow horizontal.

### Testes frontend

Componentes para ação de download, estados e i18n; browser com API real e wheel instalada validando download e conteúdo, incluindo viewport móvel/desktop e regressão das jornadas da `002`–`006`.

### Type-check, lint e build

`npm test`, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high`; backend `unittest`, validadores e CI com jobs das duas camadas e integração.

### Critérios de aceite visuais e funcionais

Feedback inequívoco de sucesso/erro; arquivo só é anunciado quando a API responde com o workbook; erros da API nunca produzem download.

## Componentes e arquivos esperados

- `backend/src/log3dloader/domain/`: geração determinística do workbook XLSX.
- `backend/src/log3dloader/api/`: rota de exportação, headers binários e schemas.
- `backend/tests/unit/domain/` e `backend/tests/api/`: determinismo, colunas, `Loading Order` e regressões.
- `frontend/src/`: ação de exportação, feedback e i18n; `frontend/src/tests/` e `frontend/tests/`: componentes e browser/wheel.
- `.github/workflows/spec-governance.yml`: preservar gates e acrescentar verificações da 007 se necessário.
- `specs/007-exportacao-load-plan/`: spec, plano, matriz e evidência REA quando verificadas.
