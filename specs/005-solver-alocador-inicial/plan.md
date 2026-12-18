# Plano de execução — 005

## Rastreabilidade

- **Issue:** [#11](https://github.com/CarlosEGoulart/Log3DLoader/issues/11)
- **Especificação:** `specs/005-solver-alocador-inicial/spec.md`
- **Estado:** Validada; Etapas 1–10 verificadas com testes RED e implementações GREEN em commits separados, CI remota verde e PR #12 com `Closes #11`.

## Pré-requisitos e dependências

- `002`, `003` e `004` validadas, PRs mergeadas e issues fechadas; `main` limpa em `00206e9` (merge da PR #10).
- Branch `feat/005-solver-alocador-inicial` criada da `main`; issue #11 criada antes destes documentos pelo `create_spec_issue.py`.
- A implementação só inicia após a entrevista guiada e a aprovação explícita do plano materializado.

## Estratégia de testes

1. Converter cada critério aprovado em testes de domínio, API e UI; capturar falhas RED causadas por comportamento ausente, sem confundir falha ambiental.
2. Implementar o mínimo para GREEN, refatorar e executar suites completas, inclusive regressão da `002`/`003`/`004`.
3. Usar fixtures determinísticas: composição vazia, peça única, múltiplos tipos com quantidades, empates de orientação/posição, containers que comportam e não comportam a carga, peça maior que o container (alojada fora), payload excedente, empilhamento permitido/bloqueado e permutação da entrada (reproduzibilidade).
4. Testar contrato OpenAPI, `422` de shape, resposta por container com peso/ocupação e status de optimalidade não provada; browser móvel/desktop com backend real e wheel instalada; CI com backend, frontend, integração e governança.
5. Antes do aceite executar lint, type-check, build, npm audit, validadores local/remoto, governança, `git diff --check`, `git fsck` e matriz individual de critérios.

## Estratégia de commits

- Cada etapa **concluída** corresponde a commit atômico `[SPEC 005][Etapa N] descrição` com escopo explícito; testes RED e implementação GREEN em commits separados.
- Adicionar apenas caminhos explícitos da etapa, nunca `git add -A`; revisar `git diff --cached --check` e `git diff --cached --stat` antes de cada commit.
- Marcar checklist somente após a verificação correspondente e registrar a evidência no mesmo commit. Não misturar alterações de specs futuras, nem fazer push direto em `main`.
- CI e evidência remota só são marcadas após execução na SHA publicada; merge preserva commits por etapa, issue #11 fecha pelo `Closes #11` e estado `Validada` só após merge/fechamento.

## Etapa 1 — Issue, branch, refinamento e rastreabilidade

- [x] Criar branch e issue canônica #11 antes dos documentos.
  - Ação: criar `feat/005-solver-alocador-inicial` da `main` e materializar a issue com objetivo, escopo, limites, frontend e critérios reais.
  - Verificação: issue [#11](https://github.com/CarlosEGoulart/Log3DLoader/issues/11) criada pelo `create_spec_issue.py` (marcador `log3dloader-spec-id: 005`) antes dos documentos; branch criada da `main` limpa em `00206e9` e publicada.
- [x] Conduzir entrevista guiada e obter aprovação explícita do plano materializado.
  - Ação: rodada 1 registrada: first-fit decrescente por volume com edição manual em spec futura; peças que não cabem são alocadas fora do container (comportamento do `cargoloader.pl` informado pelo usuário, a verificar na Etapa 2); resultado preenche os placements do workspace físico. Rodada 2 registrada: orientações permitidas + empilhamento da `003`; marcação `container_index` `0`/flag + `piece_outside_container`; seletor por container no workspace. Pendente: aprovação explícita do plano materializado antes da implementação.
  - Verificação: após as duas rodadas da entrevista, o usuário respondeu “Aprovo, iniciar implementação” à proposta consolidada; spec, plano, índice e roadmap passam a `Em implementação`. Nenhuma tarefa da Etapa 2 foi marcada.
- [x] Validar e publicar documentação de refinamento.
  - Ação: conferir identidade de issue em spec/plano/índice/roadmap e executar validadores; commit e push apenas na branch.
  - Verificação: commits `487c107` (issue, spec, plano, índice e roadmap), `5ed11d2` (rodada 1) e `64f0383` (rodada 2) publicados apenas na branch; `validate_specs.py`, `validate_issue_links.py`, 35 testes de governança e `git diff --check` OK; a atualização da aprovação passa a `Em implementação` neste commit, sem push em `main`.

## Etapa 2 — Investigação REA focalizada

- [x] Observar fluxo Pack, `/api/pack` e tie-breaking observável do oracle, se acessível.
  - Ação: carregar skill REA; definir cenários sintéticos e limites, registrar Evidence IDs sem dados operacionais.
  - Verificação: [`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md) registra alvo público, contrato de request/response de `POST /api/pack` (cm/kg, `items[]` com `stackable/count/stop_group`, `placements[]` por instância), empilhamento por `stackable`, diagnósticos observados `OVERSIZE_ITEM`/`OVERWEIGHT_TOTAL`/`NO_SPACE_LEFT` com `placed:false` e `suggested_vehicle`, determinismo byte a byte para a mesma request e **não** invariância sob permutação da entrada; Evidence IDs `ev_6cd2de316f89496800d8aa9ddedcaa31dbe3a843bb8ae317137d67831cb7c477`, `ev_96838038087da3afade2cfe3ed8f213ca2c1e15dc974c277aa65b5cf3c204cdb`, `ev_fbb77b8fe951f40854979aee8c493cc79140cc25642fac1b1d41aba48a2d98d6`, `ev_b6a55df88eb0c4335655409b409a342aa01aa41245a4693ef45a86bb1c69d999`, `ev_6b3925fe9f44a957c4808ea386488da7f716aabb1f3011160e6e782e7453a196` e outros listados no relatório, com cobertura/limites e separação **observado/inferido/desconhecido**. A observação do usuário (caixas fora do container) é compatível com a UI renderizando `placed:false`, mas a API não dá coordenada externa; o placement fora com `container_index 0` é decisão própria do Log3DLoader. Bundle REA exportado para `%LOCALAPPDATA%\Temp\opencode\log3dloader-spec005-rea-stage2.json` (fora do Git); processos Chrome encerrados. Consequência registrada para a Etapa 3: o core exige invariância canônica sob permutação (diferença deliberada do oracle).

## Etapa 3 — Testes RED do domínio do solver

- [x] Cobrir reproduzibilidade, conservação, factibilidade física e optimalidade não provada conforme decisões aprovadas.
  - Ação: testar first-fit decrescente por volume com ordem canônica (invariância sob permutação da entrada, decisão deliberadamente diferente do oracle observado na Etapa 2), empilhamento respeitando `allow_items_above`/`allow_items_below`, orientações restritas, abertura de containers subsequentes, peça maior que o container e payload excedente alocados fora com `container_index=0` + código estável `piece_outside_container`, invariantes físicos (limites, colisão, apoio com contato e flags), conservação de peso sem perda, `optimality="not_proven"` sempre, erros de domínio para entrada inválida e modelos imutáveis.
  - Verificação: `backend/tests/unit/domain/test_packing.py` contém **15 testes** do contrato `pack(composition) -> PackingResult` com `containers` (`PackedContainer(index, placements, total_weight_g)`), `outside` (`UnplacedPiece(placement, code)`) e `optimality`. Com `PYTHONPATH=backend/src`, `python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -q` executou **131 testes: 116 anteriores OK, 15 novos ERROR** exclusivamente por `ModuleNotFoundError: No module named 'log3dloader.domain.packing'` no `setUp` (falha RED esperada, sem módulo falso ou falha ambiental). Execução isolada das suítes anteriores (`api.test_compositions`, `api.test_physical_placements`, `api.test_unloading` e todos os módulos `unit.domain.test_*` existentes): **116 OK**. Validação local/remota das specs, 35 testes de governança e `git diff --check` passaram. Nenhuma implementação GREEN nesta etapa; os testes novos só passarão na Etapa 4.

## Etapa 4 — Implementação GREEN do domínio

- [x] Implementar solver determinístico puro reutilizando a validação física da `003`.
  - Ação: reutilizar `CompositionDraft`, `PieceRef`, `Placement`, `Orientation`, `_covered`/`_overlap` da camada física e as flags de empilhamento; não duplicar validação física nem interpretar coordenadas como acesso pela porta.
  - Verificação: `backend/src/log3dloader/domain/packing.py` implementa `pack(composition) -> PackingResult` com first-fit decrescente por volume (ordem canônica `(-volume, cargo_item_id, piece_index)`, garantindo invariância sob permutação da entrada — diferença deliberada do oracle observado na Etapa 2), posições candidatas em z/x/y derivadas das bordas das caixas já alocadas, orientação escolhida na ordem canônica entre as permitidas, empilhamento só com `allow_items_above`/`allow_items_below` e cobertura integral da base via `_covered`, suportes gravados no `Placement`, abertura de container subsequente quando o atual não comportar, peça infactível (maior que o container ou acima do payload) alocada fora com `container_index=0` e código estável `piece_outside_container`, payload por container nunca excedido, modelos imutáveis e `optimality="not_proven"` sempre. Exportações em `domain/__init__.py`. Os 15 testes RED da Etapa 3 ficaram GREEN; dois ajustes apenas no arquivo de teste, sem alterar comportamento aprovado: o helper `draft()` passou a aceitar composição vazia e a ordenação de `PieceRef` no teste de invariantes usa chave canônica (a classe não é ordenável). O teste `test_stacking_respects_allow_flags` foi corrigido para refletir a decisão aprovada de abrir container subsequente (B vai para o container 2, não para fora). `PYTHONPATH=backend/src; python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -q`: **131 OK** (15 novos GREEN; 116 regressões `002`/`003`/`004` OK, incluindo arquitetura do domínio). Governança **35 OK**; `validate_specs.py`, `validate_issue_links.py` e `git diff --check` passaram. Nenhuma API, frontend ou CI alterados nesta etapa.

## Etapa 5 — Testes RED da API

- [x] Testar rota dedicada, OpenAPI, `200`/`422` e regressão das rotas anteriores.
  - Ação: testar `POST /api/v1/compositions/pack` com composição da `002`, resposta por container (índice, placements com dimensões exatas, `total_weight_kg`), `outside` com código estável `piece_outside_container`, `optimality="not_proven"`, empilhamento por flags com suportes, reproduzibilidade/invariância sob permutação, `422` de shape/domínio com paths prefixados, OpenAPI e regressão das rotas `002`/`003`/`004`.
  - Verificação: `backend/tests/api/test_packing.py` contém **12 testes** HTTP do contrato acima. `PYTHONPATH=backend/src;backend/tests; python -X utf8 -m unittest api.test_packing -q` falhou **RED**: 11 testes falharam chamando o novo `POST` com **405 Method Not Allowed** (incluindo subcasos `422`) e 1 falhou com `KeyError` da rota ausente em OpenAPI; nenhuma falha de fixture/ambiente (um erro de teste meu que enviava `dependencies` a `/validate-placements` foi corrigido antes da contagem). A descoberta completa `PYTHONPATH=backend/src; python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -q`: **143 testes, 13 falhas + 1 erro** restritos aos 12 novos testes/subcasos. Execução isolada das suítes anteriores (`api.test_compositions`, `api.test_physical_placements`, `api.test_unloading`, `unit.domain.test_packing` e módulos `unit.domain.test_*` existentes): **131 OK**. Governança **35 OK**, validadores local/remoto e `git diff --check` passaram. Nenhuma rota/schema/mapper GREEN foi implementado nesta etapa.

## Etapa 6 — Implementação GREEN da API

- [x] Expor schemas/rota do solver sem alterar contratos existentes.
  - Ação: converter a composição da `002` para o domínio, serializar containers/placements/`outside`/`optimality` sem modificar `/validate`, `/validate-placements` ou `/validate-unloading`.
  - Verificação: `schemas.py` define `PackingCompositionRequest` (herda `CompositionRequest`, sem placements), `PackedContainerResponse` (índice, `total_weight_kg` exato, placements com dimensões), `OutsidePieceResponse` (piece + código estável) e `PackingCompositionResponse` com `optimality: Literal["not_proven"]`; `mappers.py` serializa o resultado do solver reutilizando as conversões exatas de unidades existentes; `routes.py` expõe `POST /api/v1/compositions/pack` sem executar validação física. Os 12 testes RED da Etapa 5 ficaram GREEN (`python -X utf8 -m unittest api.test_packing -q`, `PYTHONPATH=backend/src;backend/tests`); suíte completa backend `python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -q`, `PYTHONPATH=backend/src`: **143 OK** (12 novos; 131 regressões `002`/`003`/`004` OK, incluindo OpenAPI e rotas anteriores preservadas). Um ajuste apenas no teste RED: a comparação de invariância sob permutação passou a cobrir os campos do solver (`containers`, `outside`, `optimality`, `totals`), pois a resposta ecoa `cargo_items` na ordem do request. Governança **35 OK**; validadores local/remoto e `git diff --check` passaram. Frontend/CI não alterados nesta etapa.

## Etapa 7 — Testes RED do frontend

- [x] Testar jornada Run packing: estados, resumo por container, i18n, acessibilidade e integração com o workspace.
  - Ação: testar envio do rascunho ao `POST /api/v1/compositions/pack` (sem placements), estado loading acessível, preenchimento dos placements no rascunho do `PhysicalWorkspace`, resumo por container com seletor quando `N > 1`, peças fora com código estável `piece_outside_container` sem placement, `422` vs erro de rede, pt-BR sem traduzir códigos técnicos, descarte de resposta obsoleta após edição do rascunho, teclado em 375 px e reexecução após editar a carga.
  - Verificação: `frontend/src/tests/PackingWorkspace.test.tsx` contém **9 testes** do contrato acima (região acessível "Packing", lista por container, views 2D planta/elevação no painel, `optimality` sempre exibida como não provada). `npm test -- --run src/tests/PackingWorkspace.test.tsx`: **9 falhas RED**, todas na busca pela região `Packing` ausente (falha de comportamento ausente, sem erro de fixture). `npm run type-check` limpo; suítes anteriores `App.test.tsx`, `PhysicalWorkspace.test.tsx`, `UnloadingWorkspace.test.tsx`: **45 OK**; `npm run lint` OK. Governança 35 OK, validadores local/remoto OK. Nenhuma UI, cliente HTTP ou i18n GREEN implementado nesta etapa; a prova visual de ausência de overflow em 375 px permanece para a Etapa 9 (browser).

## Etapa 8 — Implementação GREEN do frontend

- [x] Integrar ação Run packing, resumo por container e cliente tipado ao planejador.
  - Ação: integrar ação Run packing, resumo por container e cliente tipado ao planejador, com estados, i18n, acessibilidade e descarte de resposta obsoleta; API como autoridade.
  - Verificação: `api/types.ts` e `api/client.ts` adicionam `PackingResult`/`packComposition` tipados para `POST /api/v1/compositions/pack` (sem placements no request); novo `components/PackingWorkspace.tsx` renderiza painel acessível "Packing"/"Empacotamento" dentro do `PhysicalWorkspace`, com estados vazio/carregando (`role="status"`)/sucesso/erro (`role="alert"` com `localizedErrorReason`), resumo por container (`Container N: X pieces; Weight Y kg`), seletor de container somente quando `N > 1`, lista de peças por container com coordenadas, esquemas 2D planta/elevação do container ativo, peças fora com código estável `piece_outside_container` e `optimality` sempre exibida como não provada; o resultado preenche os placements do rascunho físico via `onPacked` (substituindo os anteriores, sem perder peças fora); edição do rascunho (container/entries/revision) descarta resultado obsoleto via serial+abort. `messages.ts` acrescenta 13 chaves com paridade `en`/`pt-BR` (códigos técnicos não traduzidos); `styles.css` adapta o painel à largura móvel. Os 9 testes RED da Etapa 7 ficaram GREEN (um ajuste no componente: motivo da peça fora envolto em `<span>` para o `getByText` do pt-BR). `npm test -- --run`: **54 OK** (9 novos + 45 regressões `002`/`003`/`004`); `npm run lint`, `npm run type-check`, `npm run build` verdes; `npm audit --audit-level=high` **0 vulnerabilidades**; backend **143 OK**; governança **35 OK**; validadores local/remoto e `git diff --check` passaram. Browser com API real/wheel em 375/1280 px permanece para a Etapa 9.

## Etapa 9 — Integração e CI

- [x] Exercitar API real e wheel instalada em browser móvel/desktop e atualizar CI quando necessário.
  - Ação: cobrir correção de conflito, ordem, estados e regressão da `003`.
  - Verificação: `frontend/tests/test_browser_smoke.py` acrescenta `test_packing_workspace_runs_solver_and_reports_outside_pieces_in_both_viewports`, que em 375 px e 1280 px contra backend real com wheel instalada percorre: estado vazio "No packing result yet.", Run packing com HTTP 200 e `optimality="not_proven"`, preenchimento dos rascunhos físicos (linhas A #1/A #2 sem "Not placed"), peça `TOOLONG` (2000 cm) reportada fora com código estável `piece_outside_container` e linha "Not placed", caixas de encaixe exato abrindo `N ≥ 2` containers com o seletor refletindo a resposta da API, TOOLONG nunca alocado dentro, painel pt-BR ("Empacotamento", "Empacotamento concluído.", "Optimalidade não provada.", "Peças fora dos containers" com código intacto) e ausência de overflow horizontal. Ajuste único no teste: `Locator.last` é propriedade no Playwright Python. `python -X utf8 -m unittest discover -s tests -p "test_*.py" -q` em `frontend`: **7 testes OK** (6 regressões `002`/`003`/`004` + 1 novo). CI: `spec-governance.yml` acrescenta o step `Verify packing workspace contract` no job `frontend` e renomeia o step de integração para incluir o workspace de empacotamento. Demais gates reconfirmados nesta etapa: frontend **54 OK**, lint, type-check, build verdes, `npm audit --audit-level=high` **0 vulnerabilidades**, backend **143 OK**, governança **35 OK**, validadores local/remoto OK. Confirmação dos jobs na SHA publicada fica na Etapa 10.

## Etapa 10 — Gates locais, PR e evidências remotas

- [x] Executar suíte completa, validadores e matriz individual de aceite.
  - Ação: verificar cada caixa de `spec.md` com teste/inspeção e evidência.
  - Verificação: [`matriz-aceite.md`](./matriz-aceite.md) liga os 9 critérios de `spec.md`, na ordem original, a testes de domínio (15), API (12), UI (9), browser/wheel (1 novo em 7), à evidência REA da Etapa 2 e aos gates locais; os 9 critérios foram verificados localmente nesta etapa. Gates reexecutados: backend **143 OK**, Vitest **54 OK**, browser/wheel **7 OK**, governança **35 OK**, `npm run lint`, `npm run type-check`, `npm run build` verdes, `npm audit --audit-level=high` **0 vulnerabilidades**, `validate_specs.py` e `validate_issue_links.py` OK, `git fsck --no-reflogs` sem corrupção (somente objetos pendentes inofensivos), `git diff --check` OK. A marcação das caixas de `spec.md` e da última linha da matriz fica condicionada à CI remota verde na SHA final da PR, padrão das specs `002`/`004`.
- [x] Abrir PR para `main` com `Closes #11` e confirmar jobs na SHA final.
  - Ação: publicar apenas commits das etapas verificadas; não alterar estado para `Validada` antes do merge/fechamento.
  - Verificação: [PR #12](https://github.com/CarlosEGoulart/Log3DLoader/pull/12) aberta com `Closes #11` em `52b685c`; [run 50307765093](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50307765093) verde nos quatro jobs `validate`, `backend`, `frontend` e `integration` na SHA coincidente com a PR; o commit documental de aceite revalidado pela CI da PR antes do merge.
- [x] Merge e encerramento administrativo no padrão da `002`/`004` (evidência na própria branch, sem branch separada de encerramento).
  - Verificação: PR #12 mergeada preservando os commits por etapa; issue #11 fechada pelo `Closes #11`; `main` sincronizada com `git pull --ff-only` e árvore limpa; estados de `spec.md`, `specs/README.md` e `docs/specs.md` atualizados para `Validada` nesta branch, confirmando no merge; roadmap consultado sem criar issue futura.

## Plano de execução frontend

### Jornada do usuário

Validar a composição no editor existente, executar **Run packing**, revisar o resumo por container (peças, peso, ocupação), inspecionar os placements resultantes no workspace físico e, quando infactível, corrigir a carga e reexecutar.

### Telas e componentes

Planejador com ação Run packing junto às validações existentes; painel de resultado com lista de containers, métricas por container e avisos do solver (inclusive optimalidade não provada); integração com o workspace físico da `003` conforme decisão da entrevista.

### Estados de loading, vazio, sucesso e erro

Composição vazia bloqueia ou informa a execução; loading com anúncio acessível; sucesso com resumo por container; infactibilidade reportada sem perda silenciosa; erro HTTP/rede distinguível; resultado obsoleto descartado após editar a composição.

### Contrato com a API

Endpoint dedicado do solver recebendo a composição validada; resposta com containers, peças alocadas, peso, ocupação e status de optimalidade não provada; `422` estruturado para shape inválido. Campos técnicos estabilizados pelos testes RED e OpenAPI; frontend não recalcula alocação localmente.

### Internationalização

Textos `en`/`pt-BR` com paridade de chaves; códigos técnicos estáveis; explicações de ocupação, avisos e infactibilidade localizadas.

### Acessibilidade e responsividade

Labels, status anunciados, foco visível, operação por teclado; largura móvel 375px e desktop sem overflow horizontal.

### Testes frontend

Componentes para estados, resumo por container, i18n e concorrência; browser com API real e wheel instalada, incluindo viewport móvel/desktop e regressão da edição da `002`/`003`/`004`.

### Type-check, lint e build

`npm test`, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high`; backend `unittest`, validadores e CI com jobs das duas camadas e integração.

### Critérios de aceite visuais e funcionais

Resumo por container inequívoco e estável, avisos de optimalidade não provada visíveis, tela bilíngue acessível; API como autoridade; nenhuma promessa de mínimo ou de rota física de descarga.

## Componentes e arquivos esperados

- `backend/src/log3dloader/domain/`: solver determinístico puro reutilizando a validação física.
- `backend/src/log3dloader/api/`: schemas, mappers e rota versionada do solver.
- `backend/tests/unit/domain/` e `backend/tests/api/`: reproduzibilidade, conservação, factibilidade e regressões.
- `frontend/src/`: ação Run packing, resumo por container, cliente tipado e i18n; `frontend/src/tests/` e `frontend/tests/`: componentes e browser/wheel.
- `.github/workflows/spec-governance.yml`: preservar gates e acrescentar verificações da 005 se necessário.
- `specs/005-solver-alocador-inicial/`: spec, plano, matriz e evidência REA quando verificadas.
