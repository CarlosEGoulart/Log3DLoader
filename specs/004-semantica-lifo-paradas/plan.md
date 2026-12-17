# Plano de execução — 004

## Rastreabilidade

- **Issue:** [#9](https://github.com/CarlosEGoulart/Log3DLoader/issues/9)
- **Especificação:** `specs/004-semantica-lifo-paradas/spec.md`
- **Estado:** Validada; Etapas 1–10 verificadas com testes RED e implementações GREEN em commits separados, CI remota verde e PR #10 mergeada com `Closes #9`.

## Pré-requisitos e dependências

- `002` e `003` validadas, PRs mergeadas, issues #3/#5 fechadas; `main` limpa após PR #8 (reversão do commit documental indevido `7e1bf5b`).
- Branch `feat/004-semantica-lifo-paradas` criada a partir dessa `main`; issue #9 criada antes destes arquivos.
- O usuário confirmou dependências declaradas separadamente, apoiada `>=` suporte com empates permitidos, análise parcial com placements ausentes e endpoint dedicado; aprovou explicitamente o modelo por pares de peças, o contrato `coverage`/`valid` e o plano antes da Etapa 2.

## Estratégia de testes

1. Converter cada critério aprovado em testes de domínio, API e UI; capturar falhas RED causadas por comportamento ausente, sem confundir falha ambiental.
2. Implementar o mínimo para GREEN, refatorar e executar suites completas, inclusive regressão da `002`/`003`.
3. Usar fixtures de grupos iguais/distintos, apoios e dependências declaradas independentes, arestas na ordem certa/errada, ciclo intra/intergrupo, referências inválidas, composição vazia, peças não alocadas e permutação da entrada (após aprovação do modelo de pares).
4. Testar contrato OpenAPI, `200`/`422`, browser móvel/desktop com backend real e wheel instalada; CI com backend, frontend, integração e governança.
5. Antes do aceite executar lint, type-check, build, npm audit, validadores local/remoto, governança, `git diff --check`, `git fsck` e matriz individual de critérios.

## Estratégia de commits

- Cada etapa **concluída** corresponde a commit atômico `[SPEC 004][Etapa N] descrição` com escopo explícito; testes RED e implementação GREEN em commits separados.
- Adicionar apenas caminhos explícitos da etapa, nunca `git add -A`; revisar `git diff --cached --check` e `git diff --cached --stat` antes de cada commit.
- Marcar checklist somente após a verificação correspondente e registrar a evidência no mesmo commit. Não misturar alterações de specs futuras, nem fazer push direto em `main`.
- CI e evidência remota só são marcadas após execução na SHA publicada; merge preserva commits por etapa, issue #9 fecha pelo `Closes #9` e estado `Validada` só após merge/fechamento.

## Etapa 1 — Issue, branch, refinamento e rastreabilidade

- [x] Reverter o commit indevido da `main` pelo processo de PR.
  - Ação: reverter exclusivamente `7e1bf5b`, executar validadores e publicar/mergear a PR #8.
  - Verificação: [CI 50039705929](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50039705929) verde (4/4); PR #8 mergeada em `208a68984a9c3f778d0f5895edc2a23d3f5f63d4`; `git pull --ff-only` e `git status` confirmaram `main` limpa.
- [x] Criar branch e issue canônica #9 antes dos documentos.
  - Ação: criar `feat/004-semantica-lifo-paradas` da `main` corrigida e criar/reutilizar issue com objetivo, escopo, limites, frontend e critérios reais.
  - Verificação: `git status --short --branch` confirmou a branch limpa; API retornou [#9](https://github.com/CarlosEGoulart/Log3DLoader/issues/9) aberta, com título `[SPEC 004]` e marcador `log3dloader-spec-id: 004`; os arquivos foram criados depois.
- [x] Confirmar decisões pendentes e obter aprovação explícita do plano materializado.
  - Ação: respostas registradas: dependências adicionais, regra `apoiada >= suporte`, empates permitidos, análise parcial e rota dedicada. Apresentar modelo proposto de arestas por peças, resultado `coverage`/`valid`, testes, riscos e plano para aprovação.
  - Verificação: após as três respostas da entrevista, o usuário respondeu “aprovo! marque os campos da Etapa 1 como concluído antes de iniciar a Etapa 2” à proposta explícita de pares de peças, `coverage=partial/complete`, `valid=false` em parcial e plano. Spec/índice/roadmap passam juntos a `Em implementação`; nenhuma tarefa da Etapa 2 foi marcada.
- [x] Validar e publicar documentação de refinamento.
  - Ação: conferir identidade de issue em spec/plano/índice/roadmap e executar validadores; commit e push apenas na branch, sem alterações de implementação.
  - Verificação: commits `bfbd853` (issue, plano e roadmap) e `02ff822` (decisões) foram publicados apenas na branch; revisão e aprovação explícitas na conversa. Em `02ff822`, `validate_specs.py`, `validate_issue_links.py`, 35 testes de governança e `git diff --check` passaram; repetidos antes de marcar esta etapa. A atualização aprovada da Etapa 1 será publicada na mesma branch após revisão do índice, sem push direto em `main`.

## Etapa 2 — Investigação REA focalizada

- [x] Observar controle LIFO/`stop_group` no oracle, se acessível.
  - Ação: carregar skill REA; definir cenários sintéticos e limites, registrar Evidence IDs sem dados operacionais.
  - Verificação: [`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md) registra alvo público, dois cenários sintéticos de packing, Evidence IDs `ev_18b7c1fbfe79940f42ad6cd2348d414df57010f49ca56de1d6ab3be7988075e3`, `ev_ee3bcf26ad0dcea77a13366a985241a6cc6559fcc5d71469938af501ac0a7088`, `ev_58221acab0aea79544305ca39f83daedf3e1e4f98d773be855933f8b5d71ff0c` e `ev_c0dea36ac0fa10c625bbff51fbe08027fa7b85e6b7e48f9b02fa918384d53f5f`, cobertura/limites e separação **observado/inferido/desconhecido**. `/api/pack` recebeu `lifo_enabled=true` e `stop_group` 1/2 nos itens; não se observou regra temporal de descarga, dependências/ciclos nem paridade com o core. Bundle REA exportado fora do Git, processo de browser encerrado; validadores local/remoto, 35 testes de governança e `git diff --check` passaram antes de marcar.

## Etapa 3 — Testes RED do domínio LIFO

- [x] Cobrir grupos, desempates, dependências, ciclos e cobertura incompleta conforme decisões aprovadas.
  - Ação: testar arestas de apoio e pares declarados separadamente, conflito entre grupos, empate sem precedência implícita, ciclo intra/intergrupo, refs inexistentes/self/duplicadas, parcial com arestas conhecidas, permutação da entrada, imutabilidade e núcleo independente.
  - Verificação: `backend/tests/unit/domain/test_unloading.py` contém 15 testes do contrato `UnloadingDependency(piece, target)`, `validate_unloading(composition, placements, dependencies)`, grupos, `coverage` e violations. Com `PYTHONPATH=backend/src`, `python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -v` executou **106 testes: 91 anteriores OK, 15 novos ERROR** exclusivamente por `ModuleNotFoundError: No module named 'log3dloader.domain.unloading'` no `setUp` (falha RED esperada, sem módulo falso ou falha ambiental). Execução independente das suítes anteriores por `python -X utf8 -m unittest api.test_compositions api.test_physical_placements unit.domain.test_architecture unit.domain.test_cargo unit.domain.test_composition unit.domain.test_container unit.domain.test_orientation unit.domain.test_physical_validation unit.domain.test_units -q` com `PYTHONPATH=backend/src;backend/tests`: **91 testes OK**. Validação local/remota das specs, 35 testes de governança e `git diff --check` passaram. Não há implementação GREEN nesta etapa; os testes novos só passarão na Etapa 4.

## Etapa 4 — Implementação GREEN do domínio

- [x] Implementar tipos e validador puros com ordenação/diagnósticos determinísticos.
  - Ação: reutilizar `CargoItem`, `PieceRef` e `Placement`, evitar duplicar validação física e não inferir acesso pela porta.
  - Verificação: `backend/src/log3dloader/domain/unloading.py` implementa arestas declaradas e de suporte deduplicadas por origem, grupos descendentes/refs canônicas, diagnóstico de referências e ciclos por componentes fortemente conexos reaproveitando `_cycles` da camada de domínio físico (sem executar `validate_placements`), `coverage` completo/parcial e `valid=false` em parcial ou violation. Exportações em `domain/__init__.py`; não interpreta coordenadas como acesso pela porta. `PYTHONPATH=backend/src; python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -v`: **106 testes OK** (15 testes da Etapa 3 GREEN; 91 regressões da `002`/`003` OK). `python -X utf8 -m unittest discover -s .agents/tests -p 'test_*.py' -v`: **35 OK**; `validate_specs.py`, `validate_issue_links.py` e `git diff --check` passaram. Nenhum endpoint ou UI foi alterado nesta etapa.

## Etapa 5 — Testes RED da API

- [x] Testar contrato aprovado, OpenAPI, validação recuperável e erro `422`.
  - Ação: testar `POST /api/v1/compositions/validate-unloading` com campos separados de placements/dependências, grupos, `coverage`, `valid` e violations; comparar com rotas existentes e preservar schema prévio.
  - Verificação: `backend/tests/api/test_unloading.py` contém 10 testes HTTP: composição vazia, grupos/refs canônicos, conflito corrigível, suporte separado de dependência com deduplicação, parcial com conflito conhecido, refs inválidas/self/ciclo, `422` de shape/domínio, OpenAPI de request/response/erro e regressões da `002`/`003`. `PYTHONPATH=backend/src;backend/tests; python -X utf8 -m unittest api.test_unloading -q` falhou **RED**: 9 testes falharam ao chamar o novo `POST` com **405 Method Not Allowed** (incluindo 6 subcasos `422`) e 1 falhou com `KeyError` da rota ausente em OpenAPI; nenhuma falha de fixture/ambiente. A descoberta completa `PYTHONPATH=backend/src; python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -q`: **116 testes, 14 falhas + 1 erro** restritos aos 10 novos testes/subcasos. Execução isolada das suítes anteriores (`api.test_compositions`, `api.test_physical_placements` e módulos `unit.domain.test_*` existentes): **106 OK**. Governança **35 OK**, validadores local/remoto e `git diff --check` passaram. Nenhuma rota/schema/mapeamento GREEN foi implementado nesta etapa.

## Etapa 6 — Implementação GREEN da API

- [x] Adicionar schemas/mappers/rota e atualizar OpenAPI.
  - Ação: converter pares de `PieceRef` e placements para domínio, serializar grupos/coverage/violations sem quebrar `/validate-placements`.
  - Verificação: `schemas.py` define request de descarga com `placements` da `003` e `dependencies` separadas obrigatórias, response tipado com grupos, `coverage`, `valid`, violations e descrições OpenAPI sem alegar ordem física de carregamento; `mappers.py` converte pares e preserva paths de erro, serializa refs/fields por origem; `routes.py` expõe `POST /api/v1/compositions/validate-unloading` sem executar a validação física nem modificar `/validate-placements`. Os 10 testes RED da Etapa 5 ficaram GREEN (`python -X utf8 -m unittest api.test_unloading -v`, `PYTHONPATH=backend/src;backend/tests`); suíte completa backend `python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -q`, `PYTHONPATH=backend/src`: **116 OK**, inclusive regressões `002`/`003`, `200` de conflitos/partial e `422` estruturado para shape/domínio. Governança **35 OK**; validadores local/remoto e `git diff --check` passaram antes da marcação. Frontend/CI não alterados nesta etapa.

## Etapa 7 — Testes RED do frontend

- [x] Testar jornada de edição, ordem e warnings nos dois locales, estados, acessibilidade e concorrência.
  - Ação: escrever testes da edição de dependências separadas dos suportes, correção de grupos, parcial+conflito simultâneos, respostas da API, viewport móvel e teclado.
  - Verificação: `frontend/src/tests/UnloadingWorkspace.test.tsx` contém 10 testes de vazio, grupos em ordem da API e correção no editor, dependências separadas de suportes, parcial e conflito simultâneos com foco, preservação de placements, cobertura completa, loading/422/rede, `pt-BR`, respostas obsoletas e teclado em 375 px. `npm test -- --run src/tests/UnloadingWorkspace.test.tsx --reporter=dot`: **10 falhas RED**, todas na busca pela região acessível `Unloading order` ausente; não houve erro de compilação ou fixture. `npm test -- --run src/tests/App.test.tsx src/tests/PhysicalWorkspace.test.tsx`: **34 testes anteriores OK**; execução da suíte frontend completa: **34 OK + 10 falhas RED** restritas ao arquivo novo. `npm run type-check`, `npm run lint`, 35 testes de governança, validadores local/remoto e `git diff --check` passaram. Nenhuma UI, cliente HTTP ou i18n GREEN foi implementado nesta etapa. O teste DOM em 375 px cobre teclado, não comprova ausência de overflow visual; isso permanece para a Etapa 9.

## Etapa 8 — Implementação GREEN do frontend

- [x] Integrar painel LIFO e cliente HTTP ao editor/workspace existente.
  - Ação: permitir declarar par origem/alvo por peça, manter rascunho e suportes independentes, i18n en/pt-BR, seleção de grupos/peças e descarte de resposta obsoleta.
  - Verificação: `UnloadingWorkspace.tsx` integra ao `PhysicalWorkspace` os placements existentes com dependências declaradas separadas (incluir/editar/remover), invalidação e descarte de respostas antigas após edição de item, container, placement ou dependência, ordem e violations exibidas exclusivamente da resposta da API; aviso seleciona a peça da tabela. `client.ts`/`types.ts` adicionam contrato tipado do endpoint dedicado; `CargoItemEditor.tsx` rotula e explica grupo de parada; `messages.ts` inclui textos `en`/`pt-BR`, `styles.css` adapta painel e controles à largura móvel. `npm test -- --reporter=dot --silent`: **45 OK** (10 RED da Etapa 7 ficaram GREEN, 1 teste novo de edição independente e 34 regressões); `npm run lint`, `npm run type-check`, `npm run build` passaram. Backend: **116 OK**; governança: **35 OK**; `validate_specs.py`, `validate_issue_links.py` e `git diff --check` passaram. Integração em browser com API real/wheel, auditoria, CI remoto e prova visual de ausência de overflow continuam reservadas à Etapa 9.

## Etapa 9 — Integração e CI

- [x] Exercitar API real e wheel instalada em browser móvel/desktop e atualizar CI quando necessário.
  - Ação: cobrir correção de conflito, ordem, estados e regressão da `003`.
  - Verificação: `frontend/tests/test_browser_smoke.py` acrescenta `test_unloading_workspace_detects_conflict_and_corrects_against_installed_wheel`, que em 375 px e 1280 px contra backend real com wheel instalada percorre: estado vazio, grupos 5/1 decrescentes com refs, conflito `group_order_conflict` com `coverage=partial` e HTTP 200, correção do grupo de A sem perder rascunho (resultado obsoleto descartado), segunda validação parcial sem conflito, placements das três peças promovendo para `valid=true` e painel pt-BR sem overflow horizontal. A primeira execução da suíte falhou de forma intermitente na contagem do conflito após `Save item` (React ainda não desmontara o relatório obsoleto); corrigido com `wait_for(state="detached")` na mensagem anterior, sem alterar produção. `python -X utf8 -m unittest discover -s tests -p 'test_*.py' -q` em `frontend`: **6 testes OK** (5 regressões `002`/`003` + 1 novo). CI: `spec-governance.yml` acrescenta o step `Verify unloading workspace contract` no job `frontend` e renomeia o step de integração para incluir o workspace de descarga. Demais gates: frontend **45 OK**, lint, type-check e build verdes, `npm audit --audit-level=high` **0 vulnerabilidades**, backend **116 OK**, governança **35 OK**, `validate_specs.py`, `validate_issue_links.py` e `git diff --check` passaram. Confirmação dos jobs na SHA publicada fica na Etapa 10.

## Etapa 10 — Gates locais, PR e evidências remotas

Padrão da `002`: toda a evidência (matriz, aceite, estados `Validada`) é registrada em commits na própria branch `feat/004-semantica-lifo-paradas`, sem branch separada de encerramento. Merge, fechamento da issue e sincronização de `main` são controles administrativos posteriores.

- [x] Executar suíte completa, validadores e matriz individual de aceite.
  - Ação: verificar cada caixa de `spec.md` com teste/inspeção e evidência.
  - Verificação: [`matriz-aceite.md`](./matriz-aceite.md) liga os 9 critérios de `spec.md`, na ordem original, a testes de domínio, API, UI, browser e à evidência REA da Etapa 2; os 9 critérios foram marcados em `spec.md` após a CI verde de `a3230b8`.
- [x] Abrir PR para `main` com `Closes #9` e confirmar jobs na SHA final.
  - Ação: publicar apenas commits das etapas verificadas; não alterar estado para `Validada` antes do merge/fechamento.
  - Verificação: [PR #10](https://github.com/CarlosEGoulart/Log3DLoader/pull/10) aberta com `Closes #9` em `a3230b8`; [run 50068141482](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50068141482) verde nos quatro jobs `validate`, `backend`, `frontend` e `integration` na SHA coincidente com a PR.
- [x] Merge e encerramento administrativo.
  - Ação: merge preservando commits, verificar issue #9 fechada, sincronizar `main` com `git pull --ff-only` e árvore limpa; atualizar estados de spec/índice/roadmap somente após confirmação.
  - Verificação: PR #10 mergeada preservando os commits por etapa; issue #9 fechada pelo `Closes #9`; `main` sincronizada com árvore limpa; estados de `spec.md`, `specs/README.md` e `docs/specs.md` atualizados para `Validada` após a confirmação; roadmap consultado sem criar issue futura.

### Verificação da Etapa 10

- Matriz [`matriz-aceite.md`](./matriz-aceite.md) cobre os 9 critérios de `spec.md` na ordem original, ligando cada um a testes de domínio, API, UI, browser e à evidência REA da Etapa 2, com limites explícitos (CI remota pendente na última linha; semântica interna do solver LIFO do oracle permanece desconhecida).
- Gates locais reexecutados nesta etapa: backend **116 OK**, Vitest **45 OK**, browser/wheel **6 OK**, governança **35 OK**, `npm run lint`, `npm run type-check`, `npm run build` verdes, `npm audit --audit-level=high` **0 vulnerabilidades**, `validate_specs.py` e `validate_issue_links.py` OK, `git fsck --no-reflogs` sem corrupção (somente objetos pendentes inofensivos).

## Plano de execução frontend

### Jornada do usuário

Editar `Loading Order` como grupo de parada no cadastro existente, declarar dependências de descarga entre peças (separadas dos suportes), revisar sequência de descarga, posicionar peças quando necessário, validar LIFO, localizar avisos e corrigir o grupo ou a dependência, sem perder rascunho.

### Telas e componentes

Editor existente com explicação do campo; formulário acessível de pares de peças para dependências adicionais, painel de ordem efetiva, resumo por grupo e lista de violations com ação de foco na peça/grupo. Não apresentar animação de porta ou promessa de ordem física de carregamento.

### Estados de loading, vazio, sucesso e erro

Composição vazia, grupo sem dependência validada, `coverage=partial` com aviso de placements ausentes (inclusive se há conflito conhecido), loading, ordem válida, conflitos recuperáveis e falha HTTP/rede. Invalidar resultados após editar composição, grupo, dependência ou placement; descartar resposta antiga.

### Contrato com a API

Endpoint aprovado: `POST /api/v1/compositions/validate-unloading` recebe composição da `002`, placements da `003` e pares de `PieceRef` de dependência separados; `200` com grupos/refs/`coverage`/`valid`/violations, `422` para shape. Campos técnicos serão estabilizados pelos testes RED e OpenAPI sem alterar a semântica aprovada; não recalcular LIFO localmente.

### Internationalização

Textos `en`/`pt-BR` com paridade de chaves; grupos numéricos e códigos/fields técnicos estáveis, explicações de invalidade e cobertura parcial localizadas.

### Acessibilidade e responsividade

Labels do grupo, leitura da sequência em texto, foco em aviso acionável, status com anúncio acessível, navegação por teclado; largura móvel 375px e desktop sem overflow horizontal.

### Testes frontend

Componentes para edição de pares de dependência, ordem, parcial, conflitos, estados, i18n e concorrência; browser com API real e wheel instalada, incluindo viewport móvel/desktop e regressão da edição da `002`/`003`.

### Type-check, lint e build

`npm test`, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high`; backend `unittest`, validadores e CI com jobs das duas camadas e integração.

### Critérios de aceite visuais e funcionais

Ordem dos grupos inequívoca e estável, avisos identificam refs e permitem correção, tela bilíngue acessível, API como autoridade; não converter sequência de entrega em geometria de retirada.

## Componentes e arquivos esperados

- `backend/src/log3dloader/domain/`: tipos imutáveis e validador LIFO.
- `backend/src/log3dloader/api/`: schemas, mappers e rota versionada.
- `backend/tests/unit/domain/` e `backend/tests/api/`: políticas, ordenação, erros e regressões.
- `frontend/src/`: editor, painel, cliente tipado e i18n; `frontend/src/tests/` e `frontend/tests/`: componentes e browser/wheel.
- `.github/workflows/spec-governance.yml`: preservar gates e acrescentar testes da 004 se necessário.
- `specs/004-semantica-lifo-paradas/`: spec, plano, matriz e evidência REA quando verificadas.
