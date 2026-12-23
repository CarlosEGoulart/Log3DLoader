# Plano de execução — 008

## Rastreabilidade

- **Issue:** [#18](https://github.com/CarlosEGoulart/Log3DLoader/issues/18)
- **Especificação:** `specs/008-importacao-load-plan/spec.md`
- **Estado:** Validada e encerrada; [PR #19](https://github.com/CarlosEGoulart/Log3DLoader/pull/19) mergeada em `3df306731a80366f6e2d1cac924c461770d376e2`, issue #18 fechada como `completed`. Os quatro jobs passaram na SHA documental final `f7a30b707585b6493eec69d4b34aba5315f6c4e3` ([run 51329383260](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/51329383260)). Branch `feat/008-importacao-load-plan-xlsx` criada da `main` em `423525c46cfdb44412776fb6ddaf3ef591069403`. A entrevista definiu preview e aplicação; o limite de upload de 5 MiB e a evolução do formato para preservar todas as orientações foram confirmados. O usuário aprovou explicitamente este plano revisado, incluindo o limite descompactado de 50 MiB, antes da Etapa 2.

## Pré-requisitos e dependências

- `002` e `007` validadas e mergeadas; issue #18 criada antes dos documentos. Nenhuma outra spec em implementação.
- Evolução da coluna `Orientation` aprovada para preservar a lista inteira em ordem canônica (arquivos antigos com orientação única continuam válidos), antes dos testes/implementação. Limites aprovados: 5 MiB (5.242.880 bytes) de upload e 50 MiB descompactados.

## Estratégia de testes

1. Converter cada critério em testes RED do domínio, API e frontend, provar falha pelo comportamento ausente, implementar o mínimo para GREEN e refatorar.
2. Cobrir XLSX exportado pela 007 com zero/uma/múltiplas linhas, unidades exatas, Loading Order, controles de empilhamento, cabeçalhos/células alterados, múltiplos erros acumulados, duplicatas, quantidades/totais inconsistentes, arquivo truncado, arquivo grande e ZIP expandido.
3. Testar round-trip completo das orientações ao evoluir o exportador da 007 com múltiplos valores na mesma célula, preservando as 15 colunas, e importação de workbooks anteriores com uma orientação. Verificar determinismo da exportação após a mudança.
4. Testar OpenAPI e códigos HTTP, uploads multipart reais, preservação do rascunho até aplicar, erros e resposta obsoleta, i18n/teclado/375px e 1280px em browser contra wheel instalada.
5. Rodar suíte completa backend/frontend, regressão 002–007, lint, type-check, build, audit, validadores e CI; evidenciar cada critério na matriz de aceite antes do merge.

## Estratégia de commits

- Uma etapa concluída por commit atômico `[SPEC 008][Etapa N] descrição` com escopo explícito; etapas RED e GREEN em commits separados.
- Usar `git add --` com caminhos específicos, nunca `git add -A`; conferir `git diff --cached --check` e `git diff --cached --stat`. Marcar o checklist somente após a verificação de cada tarefa, registrando a evidência no mesmo commit.
- Não mesclar antes de **toda** implementação, documentação, aceite, validadores e CI da SHA final estarem concluídos na mesma PR com `Closes #18`. Preparar a documentação de encerramento e todos os checkboxes verificáveis antes do merge; confirmar issue fechada e `main` limpa após o merge, sem presumir o resultado.

## Etapa 1 — Refinamento, issue, branch e plano

- [x] Registrar criação da issue e branch e validar rastreabilidade.
  - Ação: issue #18 com escopo real, branch `feat/008-importacao-load-plan-xlsx`, documentos da 008 e índice/roadmap sincronizados.
  - Verificação: `create_spec_issue.py` retornou `{"number": 18, "url": "https://github.com/CarlosEGoulart/Log3DLoader/issues/18"}` antes da criação destes arquivos; `git status --short --branch` confirmou a branch da 008 sem mudanças preexistentes; `validate_specs.py` e `validate_issue_links.py` passaram, assim como os 35 testes de governança. `spec.md`, `plan.md`, índice e roadmap contêm a mesma issue. A aprovação, ainda pendente naquele momento, foi obtida na tarefa seguinte.
- [x] Aprovar explicitamente o plano revisado de round-trip e limites.
  - Ação: registrar decisão do usuário de preservar todas as orientações, mantendo 15 colunas e importando arquivos antigos; solicitar aprovação explícita deste plano, inclusive teto de descompactação de 50 MiB.
  - Verificação: após a revisão de `spec.md`/`plan.md` no commit `a052970`, o usuário selecionou **“Aprovo o plano”** à pergunta explícita sobre `specs/008-importacao-load-plan/plan.md`, que descrevia coluna `Orientation` com múltiplos valores, compatibilidade antiga, 5 MiB de upload e 50 MiB descompactados. Nenhuma implementação antecedeu essa aprovação.

## Etapa 2 — Evidência REA focal

- [x] Investigar upload, preview e erros de oracle acessível, delimitando evidência.
  - Ação: inspeção REA da documentação pública renderizada `https://cargoloader.pl/developers` em Chromium temporário, com busca focal por upload, XLSX, preview, limites e erros, sem login ou chamada autenticada. [`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md) separa observado, inferido e desconhecido, com Evidence IDs e limites.
  - Verificação: captura `ev_6dfebf5355c295e859beb177a4faef761b789f55e65d6ecc9487c4bab9830f31`, DOM SHA-256 `eec34bb0f1eae6ec0feb7749581241804b14bdd7a014ba395cc022d8f9fa5608` (33.134 bytes) e processo temporário encerrado; buscas negativas restritas à página, `parse-cargo` JSON/imagem, preview JPG e tabela pública de erros registrados com IDs no documento. O comportamento de upload XLSX no aplicativo permanece desconhecido; Etapa 3 não iniciada.

## Etapa 3 — Testes RED do domínio

- [x] Escrever testes para parsing, round-trip completo, validação de células e limites.
  - Ação: `backend/tests/unit/domain/test_import.py` adiciona 15 testes RED com fixtures XLSX produzidas pelo exportador 007: composição vazia, arquivo legado com orientação única, múltiplos itens/unidades/ordem/empilhamento, lista de orientações canônica e determinismo sem alterar as 15 colunas; cabeçalho/container ausentes, erros simultâneos por célula, totais/dimensões inconsistentes, identificadores duplicados, orientações inválidas/duplicadas/vazias, aba/coluna extra, ZIP inválido/truncado, upload >5 MiB, >1.000 linhas e ZIP >50 MiB descompactados.
  - Verificação: `PYTHONPATH=backend/src python -X utf8 -m unittest backend.tests.unit.domain.test_import -v` executou **15 RED esperados**: 14 erros `ModuleNotFoundError: No module named 'log3dloader.domain.importer'` e uma falha do exportador legado, que devolve só `standard_0` em vez de `standard_0,turn_up_0,turn_side_90`. A suíte de regressão descoberta em `backend/tests`, excluindo apenas `test_import`, passou **189/189**; `backend.tests.unit.domain.test_export` passou **11/11**. Fixture ZIP de expansão verificada separadamente: 56.112 bytes comprimidos e 52.446.369 descompactados, acima do limite aprovado; não houve falha ambiental. Etapa 4 não iniciada.

## Etapa 4 — Domínio GREEN

- [x] Evoluir exportador da 007 e implementar importador XLSX seguro e normalização para composição manual.
  - Ação: `domain/export.py` agora emite todas as orientações canônicas separadas por vírgula na coluna `Orientation` (valor único inalterado) e inclui dimensões do container no bloco da primeira linha para round-trip de composição vazia sem acrescentar coluna de carga. `domain/importer.py` valida previamente arquivo até 5 MiB, ZIP até 50 MiB descompactados e estrutura/membros exatos do workbook, rejeitando caminhos perigosos, duplicatas e arquivos inválidos. Lê no máximo 1.000 cargas, acumula diagnósticos por célula (tipos, fórmulas, cabeçalhos, totais, container, duplicatas e orientações), devolve somente `CompositionDraft` íntegro; arquivos da 007 com itens e cabeçalho antigo continuam legíveis. Arquivo legado vazio sem dimensões recebe `missing_container` explícito, sem inventar dados. `test_export.py` atualiza as expectativas antigas de orientação para o contrato aprovado e `test_import.py` adiciona regressões para cabeçalho legado, fórmulas e membros ZIP perigosos.
  - Verificação: `PYTHONPATH=backend/src python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -q`: **207/207 OK** (189 testes anteriores e 18 testes novos), incluindo 29/29 em `test_import` + `test_export`; `validate_specs.py` OK, testes de governança **35/35 OK**, `validate_issue_links.py` OK e `git diff --check` sem erros. A API e os testes HTTP pertencem às Etapas 5/6 e ainda não foram iniciados.

## Etapa 5 — Testes RED da API

- [x] Cobrir multipart, OpenAPI, preview, erros estruturados e limites.
  - Ação: `backend/tests/api/test_import.py` acrescenta 11 testes HTTP com upload multipart real (`files=`), usando XLSX da API de exportação: preview normalizado de container, cargas, orientações e totais; composição vazia; formato original com uma orientação; múltiplos erros por célula sem preview; ZIP inválido; limites de upload 5 MiB, ZIP expandido 50 MiB e 1.000 linhas; ausência do arquivo/JSON incorreto; contrato OpenAPI com request binário, limites e respostas 200/413/422; regressão das rotas de exportação e validação. O contrato RED usa `POST /api/v1/compositions/import/preview`, resposta `CompositionResponse` e erros `{error: "load_plan_import_failed", details: [{sheet, cell, code, reason}]}` (413 para limites de bytes e 422 para demais erros).
  - Verificação: `PYTHONPATH=backend/src python -X utf8 -m unittest backend.tests.api.test_import -v` confirmou **11 RED esperados**: dez falhas por `405 Method Not Allowed` no POST de preview ausente e um `KeyError` pela rota ausente no OpenAPI. Descoberta de `backend/tests`: **217** testes; os **207** anteriores, excluindo apenas `api.test_import`, passaram. `python -X utf8 -m py_compile backend/tests/api/test_import.py`, `validate_specs.py`, `validate_issue_links.py` e **35/35** testes de governança passaram; nenhuma implementação GREEN da Etapa 6 foi iniciada.

## Etapa 6 — API GREEN

- [x] Expor preview versionado sem persistir ou aplicar no servidor.
  - Ação: `POST /api/v1/compositions/import/preview` aceita o campo `file` em `multipart/form-data`, lê no máximo 5 MiB + 1 byte e delega ao importador do domínio (limite ZIP descompactado 50 MiB e 1.000 cargas). Responde com `CompositionResponse` existente e não persiste nem aplica dados. `LoadPlanImportError` é mapeado a `{error: "load_plan_import_failed", details: [{sheet, cell, code, reason}]}` com 413 para limites de bytes e 422 para conteúdo inválido; schemas tipados e OpenAPI documentam corpo, limites e respostas. `python-multipart` virou dependência de produção. Os testes RED da Etapa 5 foram alinhados à serialização exata já estabelecida pela API (decimais como strings) e aos metadados adicionais gerados pelo OpenAPI, sem alterar os contratos anteriores.
  - Verificação: após `python -m pip install -e 'backend[dev]'`, `PYTHONPATH=backend/src python -X utf8 -m unittest backend.tests.api.test_import -q`: **11/11 OK**; `PYTHONPATH=backend/src python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -q`: **218/218 OK**. `validate_specs.py` e `validate_issue_links.py` OK; testes de governança **35/35 OK**. Aviso não bloqueante emitido por Starlette para o TestClient/httpx da versão instalada; frontend e CI pertencem às próximas etapas.

## Etapa 7 — Testes RED do frontend

- [x] Cobrir seleção, preview, aplicar, erro, cancelamento e i18n.
  - Ação: `frontend/src/tests/ImportPlanner.test.tsx` adiciona dez contratos de componente com `fetch` simulado: seletor XLSX acessível e estado vazio; POST multipart real via `FormData` sem `Content-Type` manual; loading sem alterar rascunho; preview de container/cargas, aplicação explícita e atômica de dimensões, quantidade e orientações; composição vazia; diagnósticos com aba/célula e limite 413 sem aplicar; invalidação por edição, arquivo substituído ou cancelamento (inclusive respostas tardias); paridade `en`/`pt-BR`, teclado e viewport móvel de 375px. Usa a resposta tipada com decimais serializados como strings conforme API da 002.
  - Verificação: `npm test -- src/tests/ImportPlanner.test.tsx` confirmou **10 RED esperados**: ausência da região acessível `Import load plan` (oito casos) ou do seletor `Selecionar load-plan.xlsx` em pt-BR (dois casos), sem falhas ambientais. `npm test -- src/tests/App.test.tsx src/tests/ExportPlanner.test.tsx src/tests/PhysicalWorkspace.test.tsx src/tests/UnloadingWorkspace.test.tsx src/tests/PackingWorkspace.test.tsx`: **66/66 OK**; `npm run lint` e `npm run type-check` OK; validadores local/remoto de specs/issues e **35/35** testes de governança OK. Nenhuma implementação GREEN da Etapa 8 foi iniciada.

## Etapa 8 — Frontend GREEN

- [x] Integrar upload/preview e ação explícita ao editor existente.
  - Ação: `api/client.ts` envia `FormData` com campo `file` ao preview versionado sem forçar `Content-Type`; `api/types.ts` tipa diagnósticos com aba/célula/código/causa. `ImportControl.tsx` acrescenta seletor rotulado e preview acessível de container/cargas (inclusive vazio), erros anunciados e contextualizados, loading, cancelamento e ação explícita de aplicação, com paridade de mensagens `en`/`pt-BR` e layout móvel. Serial/`AbortController` descartam respostas tardias em troca de arquivo, cancelamento, edição e desmontagem. `App.tsx` só na aplicação substitui container e cargas juntos, limpa a edição anterior, atualiza composição normalizada e invalida resultados físicos anteriores; alterações no formulário de carga invalidam o preview antes de salvar. Confirmação acessível após aplicar não permanece como preview aplicável. O teste RED da Etapa 7 ganhou a verificação da confirmação pós-aplicação e uma correspondência de texto mais tolerante à composição dos elementos HTML.
  - Verificação: `npm test`: **76/76 OK** (seis arquivos, incluindo os **10/10** de importação); `npm run lint`, `npm run type-check` e `npm run build` OK. Regressão backend **218/218 OK**; `validate_specs.py`, `validate_issue_links.py` e testes de governança **35/35 OK**; `git diff --check` sem erros. Testes browser/wheel com API real, auditoria e CI permanecem para as Etapas 9/10.

## Etapa 9 — Integração real e CI

- [x] Exercitar importação ponta a ponta em browser com wheel instalada e atualizar CI.
  - Ação: `frontend/tests/test_browser_smoke.py` executa no Chromium a exportação da API real e o upload multipart à API instalada como wheel, verificando orientações completas, preview de container/cargas, preservação do rascunho até aplicar por teclado, troca atômica e arquivo inválido com diagnósticos `Cargo!C3`/`Cargo!L3` sem alteração dos dados; ambas as jornadas passam em **375px/1280px**, sem overflow e com troca para `pt-BR`. Atualizada a expectativa antiga do teste browser de exportação para as seis orientações aprovadas. `.github/workflows/spec-governance.yml` inclui testes explícitos de importação nos jobs `backend`, `frontend` e `integration`, além da descoberta integral em cada camada.
  - Verificação: `python -X utf8 -m unittest discover -s tests -p 'test_browser_smoke.py' -v` em `frontend/`: **12/12 OK** contra a wheel e os servidores reais; comando de seleção dos dois testes importados com `PYTHONPATH=tests`: **2/2 OK**. Backend **218/218 OK**, frontend **76/76 OK**, governança **35/35 OK**, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high` (**0 vulnerabilidades**) e validadores local/remoto OK; `git diff --check` sem erros. Após corrigir a sincronização browser, CI da implementação verde nos quatro jobs em `f01c096f5d1849eb3b6dca76c0695dcd2a2daf9f` ([run 51326046105](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/51326046105)).

## Etapa 10 — Aceite antes do merge e encerramento administrativo

- [x] Verificar individualmente critérios, completar matriz e documentação final.
  - Ação: [`matriz-aceite.md`](./matriz-aceite.md) mapeia os sete critérios de `spec.md` a provas de domínio, API, frontend, browser/wheel e REA; `backend/README.md` documenta a jornada de preview/aplicação, o endpoint multipart, limites, diagnósticos e a limitação do arquivo 007 vazio. Os sete critérios foram verificados localmente e o critério 6 também na CI da implementação. Registrar o aceite técnico no índice e roadmap na própria branch, conforme as specs 004–006, sem antecipar o merge ou o fechamento da issue.
  - Verificação: suíte backend **218/218**, frontend **76/76**, browser Chromium com wheel instalada **12/12**, governança **35/35**, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high` (**0 vulnerabilidades**), `validate_specs.py` e `validate_issue_links.py` OK; `git diff --check` sem erros. CI remota e fechamento administrativo pertencem às duas tarefas seguintes.
- [x] Abrir PR com `Closes #18` e confirmar os quatro jobs na SHA publicada.
  - Ação: [PR #19](https://github.com/CarlosEGoulart/Log3DLoader/pull/19) criada originalmente em draft da branch `feat/008-importacao-load-plan-xlsx` para `main`, com `Closes #18`, depois da documentação e matriz locais completas.
  - Verificação: CI `validate`, `backend`, `frontend`, `integration` concluída com sucesso na SHA documental final `f7a30b707585b6493eec69d4b34aba5315f6c4e3` ([run 51329383260](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/51329383260)), além da CI anterior verde em `f01c096f5d1849eb3b6dca76c0695dcd2a2daf9f` ([run 51326046105](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/51326046105)).
  - Correção da CI: na SHA `d95685db18107c2ff5555a68e17b0205460c3077`, [run 51325169271](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/51325169271) passou em `validate`, `backend` e `frontend`, mas `integration` falhou: o teste browser leu `Quantity=1` imediatamente após clicar em editar, antes do efeito React apresentar `Quantity=3`. O teste passou a aguardar o valor renderizado com `expect(...).to_have_value`; os quatro jobs passaram depois na SHA final.
- [x] Mesclar **somente** após implementação e documentação completas e confirmar encerramento.
  - Ação: merge da PR #19 com os commits por etapa preservados em `3df306731a80366f6e2d1cac924c461770d376e2`; issue #18 fechada pela PR com `Closes #18`. Checkout de `main`, `git pull --ff-only origin main` e confirmação de árvore limpa; nenhum novo branch ou issue de correção documental.
  - Verificação: API GitHub confirmou PR #19 `closed`/`merged: true` em `2026-12-23T12:33:17Z`, commit de merge `3df306731a80366f6e2d1cac924c461770d376e2`, issue #18 `closed`/`completed`; `main` sincronizada com `origin/main` e sem alterações. Validadores `validate_specs.py`, 35 testes de governança e `validate_issue_links.py` OK após o merge; backend 218/218 e frontend 76/76 OK no `main`.

## Plano de execução frontend

### Jornada do usuário

No planejador existente, selecionar `load-plan.xlsx`, aguardar preview de container e cargas, revisar e acionar **Aplicar** para substituir o rascunho inteiro. O formulário manual continua utilizável; sem nova tela obrigatória.

### Telas e componentes

Planejador existente com campo de arquivo, painel de preview de container/cargas, lista de diagnósticos e botão **Aplicar**; nenhuma tela nova.

### Estados de loading, vazio, sucesso e erro

Vazio (nenhum arquivo), loading (upload/validação), sucesso (preview com aplicação disponível), erro (diagnósticos, sem aplicação) e arquivo/resposta obsoletos (descartados). Composição vazia importada é preview válido com zero cargas.

### Contrato com a API

Enviar arquivo por `multipart/form-data` ao endpoint versionado de preview; consumir composição normalizada (container e cargas) ou lista de diagnósticos com aba, célula e causa. O cliente descarta respostas de uploads antigos; nenhuma aplicação/persistência no backend e atualização do editor somente após ação explícita.

### Internationalização

Textos `en`/`pt-BR` com paridade; nomes da aba e das colunas permanecem em inglês.

### Acessibilidade e responsividade

Campo de arquivo rotulado, erros associados e anunciados, foco e botões nativos navegáveis por teclado; preview legível sem overflow horizontal em 375px e desktop 1280px.

### Testes frontend

Vitest para seleção, estados, erros, preview/aplicar e resposta obsoleta; browser com API real e wheel instalada, dois idiomas e viewports.

### Type-check, lint e build

`npm test`, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high` e quatro jobs CI.

### Critérios de aceite visuais e funcionais

Container e cargas são visíveis antes de confirmar; nenhum erro altera o rascunho, e aplicar um preview válido substitui os dados de forma atômica, com confirmação acessível.

## Componentes e arquivos esperados

- `backend/src/log3dloader/domain/`: importador XLSX com limites e diagnósticos e ajuste do exportador da 007 para múltiplas orientações; `backend/src/log3dloader/api/`: endpoint multipart e schemas OpenAPI.
- `backend/tests/unit/domain/`, `backend/tests/api/`: round-trip aprovado, estrutura, segurança e regressões.
- `frontend/src/`: cliente, componente de importação, integração no editor, i18n; `frontend/src/tests/` e `frontend/tests/`: testes de componente e browser/wheel.
- `.github/workflows/spec-governance.yml`: novos testes explícitos e manutenção dos quatro jobs.
- `specs/008-importacao-load-plan/`: spec, plano, matriz de aceite e evidência REA.
