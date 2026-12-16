# Plano de execução — 003

## Rastreabilidade

- **Issue:** [#5](https://github.com/CarlosEGoulart/Log3DLoader/issues/5)
- **Especificação:** `specs/003-validacao-fisica-composicao/spec.md`
- **Estado:** Validada; Etapa 10 verificada, PR #6 mergeada e issue #5 fechada.

## Pré-requisitos

- `002` validada, PR mergeada, issue #3 fechada e `main` limpa.
- Issue #5 criada antes de `spec.md` e `plan.md`; branch `feat/003-validacao-fisica-composicao` criada a partir de `main`.
- O usuário autorizou executar a Etapa 10 e, depois, o merge; `003` foi validada após verificações finais, merge e fechamento da issue.
- Disponibilidade do oracle/artefato para REA ou registro explícito da limitação; não assumir política do oracle como regra do core.

## Dependências

- `002-editor-cargas-containers` — modelos, orientações, editor e API da composição inicial.
- `004`–`013` não são dependências da `003`; solver, LIFO, planilha, 3D e PDF não serão antecipados.

## Estratégia de testes

1. Transformar cada critério de `spec.md` em cenários de domínio, API e UI antes da implementação correspondente.
2. Executar a suíte e registrar RED pelo comportamento ausente, não por erro de expectativa, instalação ou mock incorreto.
3. Implementar o mínimo para GREEN e refatorar preservando todos os contratos da `002`.
4. Usar fixtures com dimensões assimétricas, contato de face, colisão positiva, mosaico de dois suportes com e sem lacuna, ciclos explícitos e pesos em limites exatos.
5. Executar backend, Vitest, lint, type-check, build, testes com API real, browser móvel/desktop e wheel instalada fora da árvore; verificar regressões da `002`.
6. Antes do estado `Validada`, confirmar `validate_specs.py`, testes de governança, `validate_issue_links.py`, npm audit, Git, CI remota e matriz individual de critérios.

## Estratégia de commits

- Uma etapa concluída corresponde a um commit atômico `[SPEC 003][Etapa N] descrição`, com caminhos explícitos; nunca usar `git add -A`.
- Testes RED e implementação GREEN ficam em commits separados. `git diff --cached --check` e `git diff --cached --stat` são revisados antes de cada commit.
- Checklist só é marcado depois da verificação, com evidência no item. Correções de CI ainda não validadas não fecham etapas antecipadamente.
- A etapa final separa verificação local/PR de evidência remota e merge; só atualizar `Validada` após critérios e jobs verdes, e verificar fechamento da issue depois do merge.

## Etapa 1 — Issue, aprovação documental e rastreabilidade

- [x] Confirmar a issue canônica #5 antes da criação dos documentos.
  - Ação: consultar título, marcador `log3dloader-spec-id: 003`, escopo e entrega frontend sem criar duplicata.
  - Verificação: a issue [#5](https://github.com/CarlosEGoulart/Log3DLoader/issues/5) foi criada antes dos arquivos; leitura remota confirmou título `[SPEC 003]`, marcador único, escopo e entrega frontend. O título e o corpo foram normalizados em UTF-8 após a criação.
- [x] Materializar `spec.md` e `plan.md` completos e registrar a issue no índice e roadmap.
  - Ação: usar #5 e a mesma URL em ambos os documentos e `specs/README.md`; atualizar apenas a linha `003` em `docs/specs.md`.
  - Verificação: ambos os validadores e 35 testes de governança passaram; URL #5 coincide nos dois documentos, índice e roadmap, sem materializar `004`–`013`.
- [x] Registrar o limite da aprovação e revisar o commit documental.
  - Ação: manter `003` em `Aprovada` sem iniciar código; revisar diff e usar staging explícito somente dos quatro documentos.
  - Verificação: índice Git revisado com quatro documentos somente (`git diff --cached --stat` e `git diff --cached --check` sem erros); nenhuma implementação incluída. O usuário poderá revisar os arquivos antes de autorizar a Etapa 2.

## Etapa 2 — Investigação REA e baseline da capacidade

- [x] Investigar overrides, drag e erros de factibilidade no oracle quando o alvo estiver disponível.
  - Ação: carregar a skill REA, delimitar alvo e tempo, observar somente comportamento realmente acessível; registrar Evidence IDs, cobertura e limitações.
  - Verificação: [`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md) identifica os cenários de runtime público, Evidence IDs e cobertura parcial: peso acima do payload observado (`ev_8fb2a9d0c967b8436e1f13ee15b8ec109a126731db6f0aa69a689a3817281741`, `ev_76f214912da61c1c2874ad74644c668b190900337d82978b30ff20e50790582f`); canvas observado e click sem seleção (`ev_0ec063c4db328cf47ecb32df080499a7fe469eb27dad197d6ac98ec1b4bdf508`, `ev_c8389377d8bfb0c86d6f7cf9fa80395ebc2dbe926fc6c6ff17609f369be67110`); overrides e drag permanecem desconhecidos. Bundle REA exportado fora do Git.
- [x] Confirmar diferenças entre oracle e política própria da `003`.
  - Ação: comparar somente comportamentos sustentados pelas evidências; não incorporar regra operacional ou pacote externo ao core.
  - Verificação: tabela comparativa no relatório separa observado/inferido/desconhecido; `spec.md` registra IDs e limitações. A política própria de apoio integral, placements manuais e violations não é atribuída ao oracle. Validadores local/remoto e 35 testes de governança aprovados após a documentação.

## Etapa 3 — Testes RED do domínio físico

- [x] Testar identidade por `(cargo_item_id, piece_index)` e expansão da quantidade.
  - Ação: cobrir composição vazia, peças sem placement, duplicatas, IDs inexistentes/fora de faixa e imutabilidade.
  - Verificação: `test_physical_validation.py` cobre vazio, ausência, expansão, duplicata, referência fora de faixa/desconhecida, container 2 e imutabilidade. RED verificado: import do módulo físico ausente.
- [x] Testar bounds, orientação e colisão com fixtures assimétricas.
  - Ação: cobrir seis orientações, limites exatos, coordenadas negativas, interseção positiva e contato de face/aresta.
  - Verificação: os seis casos de orientação, faces exatamente no limite, excedentes/negativos por eixo e pares com toque/colisão constam dos testes. A matriz da `002` não mudou; RED pelo módulo físico ausente.
- [x] Testar peso por peça e total.
  - Ação: cobrir payload igual, excesso por peça, excesso agregado e peças não alocadas ainda incluídas no peso.
  - Verificação: fixtures incluem peso igual ao payload, excesso por peça + total e duas peças cujo total excede mesmo com uma não alocada; RED pelo módulo físico ausente.
- [x] Testar apoio, controles e ciclos.
  - Ação: piso, suporte único, mosaico de suportes, lacuna, topo desalinhado, IDs inválidos, arestas duplicadas, autorreferência, `allow_items_above/below` independentes e ciclo explícito.
  - Verificação: fixtures incluem piso, suporte único, mosaico contíguo, lacunas X/Y, altura divergente, apoio sem área, referências inexistentes/duplicadas, autorreferência, flags independentes e ciclo geometricamente impossível; RED pelo módulo físico ausente.
- [x] Testar catálogo e ordenação de violations.
  - Ação: exigir código, field, referência, motivo inglês e ordem estável sob permutação da entrada.
  - Verificação: testes exigem codes, fields, reason inglês, refs envolvidas, imutabilidade e igualdade da ordem sob permutação da entrada; `Loading Order` não muda o resultado. `py_compile` passou; discovery backend: 74 testes, 50 da `002` passaram, 24 erros RED exclusivamente `ModuleNotFoundError: log3dloader.domain.physical`, zero outras falhas. Essa é uma falha esperada da funcionalidade ausente, não de ambiente ou mock.

## Etapa 4 — Implementação GREEN do domínio

- [x] Implementar referências, placements e violations imutáveis no core.
  - Ação: manter mm/g inteiros, container index 1, referências e orientações sem Pydantic/FastAPI no domínio.
  - Verificação: `PieceRef`, `Placement`, `PhysicalViolation`, `PhysicalValidationResult` e `validate_placements` em `backend/src/log3dloader/domain/physical.py`, exportados em `domain/__init__.py`; testes de identidade/imutabilidade, arquitetura e 75 testes backend passaram.
- [x] Implementar bounds, colisão e payload.
  - Ação: usar extents de `Orientation`, interseção estritamente positiva e somatório de peças declaradas.
  - Verificação: subtestes das seis orientações e limites exatos/negativos/excedentes por eixo, contato sem volume, colisão positiva e peso individual/agregado, inclusive peça não alocada, passaram em `test_physical_validation.py`.
- [x] Implementar apoio integral e grafo explícito.
  - Ação: validar contatos diretos e união retangular sem arredondamento, controles de empilhamento e detectar ciclos independente da validade geométrica.
  - Verificação: cobertura exata por faixas X e união de intervalos Y, piso, apoio único/mosaico, lacuna X/Y, flags independentes, referências inválidas e ciclos explícitos passaram; o grafo detecta ciclos mesmo quando o contato geométrico falha.
- [x] Consolidar relatório determinístico.
  - Ação: retornar `valid`, violações estruturadas em ordem canônica e totais, sem mutar tipos da `002`.
  - Verificação: `python -X utf8 -m unittest discover -s backend/tests -p "test_*.py" -q` passou (75 testes); frontend 22 Vitest + 3 browser, governança 35, validadores local/remoto, lint, type-check, build e auditoria npm passaram. Teste adicional confirmou RED→GREEN da canonicalização de placements e da exportação pública. `git diff --check` sem erros.

## Etapa 5 — Testes RED da API de placements

- [x] Escrever contrato HTTP/OpenAPI do endpoint novo.
  - Ação: testar request com composição da `002`, placements numéricos em mm, respostas exatas e preservação dos endpoints anteriores.
  - Verificação: `backend/tests/api/test_physical_placements.py` cobre rota `POST /api/v1/compositions/validate-placements`, request e response OpenAPI, schema de campos em mm inteiros, decimais canônicos e preservação das rotas da `002`; `py_compile` e fixtures de peso/dimensões/ordenação conferidas contra o domínio existente. OpenAPI falha especificamente pela rota ausente.
- [x] Testar `200` válido, `200` com violations e `422` de payload malformado.
  - Ação: cobrir paths aninhados por peça/campo, orientações e suportes, violações em inglês, erros de forma e decimais.
  - Verificação: cenários de composição vazia, placements válidos, ausência, colisão, orientação proibida, bounds, container, suporte e payload exigem `200` com violations estruturadas e paths por peça; campos obrigatórios, formato, coordenadas fracionárias/booleanas, índice e orientação inválidos e erros preexistentes exigem `422`. Discovery backend: 89 testes descobertos; 75 preexistentes passaram, 14 novos testes RED apresentaram 20 diagnósticos (subtests incluídos), todos `405` da rota ainda ausente ou `KeyError` do OpenAPI, sem falhas em fixtures ou regressão; 35 testes de governança passaram. Testes e implementação GREEN permanecem em commits separados.

## Etapa 6 — Implementação GREEN da API

- [x] Implementar schemas, mappers e rota `POST /api/v1/compositions/validate-placements`.
  - Ação: mapear cm/kg para mm/g, validar schema, converter IDs/suportes e serializar relatório, mantendo `/api/v1/compositions/validate` intacto.
  - Verificação: schemas de request/response e rota documentados no OpenAPI; mappers reutilizam conversões exatas da `002` e chamam `validate_placements` no domínio. `python -X utf8 -m unittest discover -s backend/tests -p "test_*.py" -q`: 90 testes passaram, incluindo o contrato da Etapa 5 e um teste RED→GREEN adicional de ordenação de suportes.
- [x] Garantir erros estáveis e independência da camada.
  - Ação: distinguir `422` estrutural de `200` com violations e preservar os caminhos/reasons em inglês.
  - Verificação: casos `200` válido/inválido, `422` de schema e domínio, caminhos por peça/campo/suporte, `total_weight_kg`/`unit_weight_kg`, diagnósticos ingleses, respostas canônicas e regressões das rotas da `002` passaram; verificação RED→GREEN específica dos paths de peso. 35 testes de governança e validadores local/remoto passaram; frontend existente: 22 Vitest, 3 browser, lint, type-check e build passaram; npm audit: zero vulnerabilidades. Workspace novo permanece reservado às Etapas 7–8.

## Etapa 7 — Testes RED do workspace frontend

- [x] Testar expansão dos tipos e formulário por peça.
  - Ação: identidade estável, índice, orientação, X/Y/Z, supports e ausência de posição, incluindo edição de uma entre peças iguais.
  - Verificação: `frontend/src/tests/PhysicalWorkspace.test.tsx` exige expansão estável 1..N, não posicionamento implícito, edição isolada de peça idêntica, orientação, X/Y/Z inteiros, suportes explícitos, remoção e teclado; RED pela região `Physical workspace` ainda ausente.
- [x] Testar estados, i18n, violations e esquemas 2D.
  - Ação: cobertura de vazio/loading/valid/invalid/falha, seleção/realce acessível, planta, elevação, localização e controle de respostas obsoletas.
  - Verificação: testes exigem vazio, loading, válido, inválido físico, `422`, erro de rede, destaque selecionável, vistas de planta/elevação, alternativa textual, paridade `en`/`pt-BR` e descarte de resposta obsoleta. `npm run lint` e `npm run type-check` passaram; 22 testes Vitest existentes passaram, 9 novos falham exclusivamente pela região ausente (incluindo o teste de teclado).
- [x] Escrever integração real e browser móvel/desktop.
  - Ação: enviar placements para FastAPI real, corrigir uma violation, verificar sem overflow e testar wheel instalada.
  - Verificação: `frontend/tests/test_browser_smoke.py` instala a wheel e inicia API/web reais; novo caso em 375px/1280px exige colisão, correção X=1000 mm e ausência de overflow. `unittest discover -s frontend/tests`: 3 testes existentes passam, novo teste falha somente aguardando `Physical workspace` (2 subtests). Fixture colisão→válido verificada diretamente contra FastAPI real; `py_compile` do teste browser, 90 testes backend e 35 de governança passaram. CI deliberadamente vermelha não será acionada antes da Etapa 8.

## Etapa 8 — Implementação GREEN do workspace frontend

- [x] Integrar formulário, lista e tabela por peça ao editor da `002`.
  - Ação: associar a posição à identidade estável, fornecer seletores de orientação/suporte e preservar quantidade e rascunho.
  - Verificação: `frontend/src/components/PhysicalWorkspace.tsx` expande tipos por `(id, 1..quantity)`, mantém placements explícitos independentes, seleciona orientation/suportes e edita/remove por peça; 34 testes Vitest passam, incluindo teclado, quantidade, imutabilidade do outro placement e payload real da API.
- [x] Renderizar violations e destaques em planta/elevação 2D.
  - Ação: associar código/campo/peça aos esquemas com legenda textual, sem duplicar cálculos de factibilidade.
  - Verificação: planta e elevação SVG usam posições/dimensões retornadas pela API, seleção realça peça, tabela e alternativa textual identificam peças inclusive sem posição; i18n completo `en`/`pt-BR` para todos os códigos físicos, com código técnico intacto. Teste extra verifica extents orientados da API e erro `422` localizado. Browser com wheel instalada: 4 testes passaram em 375px/1280px, incluindo correção de colisão sem overflow; o teste legado passou a identificar a tabela `Dimensions` por nome acessível.
- [x] Implementar estados e cliente HTTP tipado.
  - Ação: distinguir válido/inválido/erro de rede, invalidar resultados obsoletos e chamar a API real.
  - Verificação: cliente tipado chama `POST /api/v1/compositions/validate-placements`; workspace separa loading, vazio, válido, violations físicas e falha `422`/rede, preserva rascunho e aborta/descarta respostas antigas após edição ou pedido novo. `npm test -- --run` 34/34, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high` (0 vulnerabilidades), 90 testes backend, 4 browser/wheel e 35 de governança passaram. Validadores local/remoto e `git diff --check` passaram.

## Etapa 9 — Integração e endurecimento

- [x] Verificar domínio/API/frontend em conjunto.
  - Ação: teste browser com API real e wheel instalada, mobile/desktop, revisões de acessibilidade, responsividade e paridade `en`/`pt-BR`.
  - Verificação: 5 testes browser com API real e wheel instalada passaram. Em 375px/1280px: colisão→correção→válido, cenário com `out_of_bounds`, `piece_unplaced`, `piece_over_payload` e `total_over_payload`, seleção por teclado, planta/elevação, tradução `en`→`pt-BR`, códigos estáveis e sem overflow; rotas/visualização da `002` continuam funcionais.
- [x] Auditar independência, desempenho razoável e compatibilidade retroativa.
  - Ação: verificar ausência de conceitos de veículo/ERP, determinismo de relatório, regressões da `002` e dados sensíveis.
  - Verificação: teste RED reproduziu 44.850 pares examinados para 300 peças separadas; sweep X com janela ativa passou em GREEN (menos de 3.000 chamadas a `_overlap`), sem alterar violations dos 90 testes anteriores. Caso denso continua potencialmente quadrático em pares candidatos: não se promete limite global. `grep` no core/frontend não encontrou ERP, TOTVS, TSW, Millpar ou termos de veículos; inspeção do diff sem dados sensíveis ou integrações externas. Backend 91, frontend 34, browser 5, governança 35 testes, lint/type-check/build e npm audit (0 vulnerabilidades) passaram.
- [x] Atualizar CI para os novos testes sem reduzir os gates existentes.
  - Ação: garantir cobertura backend, frontend, auditoria npm, browser/wheel e governança.
  - Verificação: `.github/workflows/spec-governance.yml` preserva os jobs existentes de governança, backend, frontend, auditoria npm e browser/wheel; adiciona verificações focadas de domínio/API (41 testes) e workspace (12 testes), executadas localmente e verdes. Suítes completas e validadores local/remoto passaram; CI remota será verificada na Etapa 10 após PR.

## Etapa 10A — Gates locais e PR

- [x] Executar suites e validadores e preparar matriz de critérios.
  - Ação: backend, frontend, browser, build, lint, type-check, npm audit, governança, validadores local/remoto, `git diff --check` e `git fsck`.
  - Verificação: 91 testes backend, 34 Vitest, 5 browser/wheel e 35 governança passaram; lint, type-check, build, npm audit (0), validadores local/remoto e `git diff --check` passaram. `git fsck --no-reflogs` exit 0, apenas dangling objects. Os 17 critérios têm evidência individual em [`matriz-aceite.md`](./matriz-aceite.md); CI remota permanece pendente.
- [x] Publicar PR com `Closes #5`, mantendo `003` em `Em implementação`.
  - Ação: push da branch documental/evoluída, PR para `main` e confirmação de CI iniciada.
  - Verificação: API GitHub confirmou `main` como branch padrão e issue #5 aberta; PR [#6](https://github.com/CarlosEGoulart/Log3DLoader/pull/6) foi criada na SHA `3a3520eed0ca45fd7a38e31da9e0b8ef2bda4275` com `Closes #5` e matriz resumida. Workflow [49853258520](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49853258520) iniciou em `in_progress` para essa SHA; spec, índice e roadmap seguem `Em implementação`.

## Etapa 10B — CI remota e encerramento

- [x] Confirmar jobs remotos e corrigir falhas antes do aceite.
  - Ação: conferir SHA do run, jobs backend/frontend/integração/governança e reexecutar gates após correções.
  - Verificação: [run 49853258520](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49853258520) `success` na SHA do código `3a3520eed0ca45fd7a38e31da9e0b8ef2bda4275`; [run 49853702731](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49853702731) `success` em `d8e44f1`; [run 49854197403](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49854197403) `success` em `73834051040f3aaf36df910bfb557b2e06cdb1ec`. Jobs `validate`, `backend`, `frontend`, `integration` todos `success` nos três. PR #6 aberta e issue #5 ainda aberta.
- [x] Verificar todos os critérios e atualizar spec, plano, índice, roadmap e issue.
  - Ação: registrar matriz, evidência remota e sincronizar estado `Validada` somente com critérios confirmados.
  - Verificação: os 17 critérios foram verificados na [matriz de aceite](./matriz-aceite.md); [CI final 49854762774](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49854762774) verde com quatro jobs na SHA `692580e`; PR #6 mergeada em `0dc6e4d` e issue #5 fechada automaticamente. Spec, índice e roadmap sincronizados como `Validada`; validadores local/remoto passaram e a CI da atualização documental será conferida antes de sua merge.
- [x] Publicar evidência documental final e confirmar nova CI.
  - Ação: criar commit documental específico, push e verificar jobs na nova SHA antes do merge.
  - Verificação: commit documental `7383405` publicado; [run 49854197403](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49854197403) `success` e [run final 49854762774](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49854762774) `success` na SHA `692580e`, ambos com quatro jobs verdes. PR #6 com `Closes #5`, base `main`, merge concluído.

## Merge e encerramento administrativo

Depois de CI final verde, fazer o merge preservando os commits por etapa. Verificar PR mergeada, issue #5 fechada pelo vínculo `Closes #5`, selecionar `main`, executar `git pull --ff-only`, confirmar árvore limpa e consultar `docs/specs.md` para a próxima capacidade elegível. Não criar issue ou arquivos futuros nessa etapa. Antes de abrir a PR, confirmar que `main` é a branch padrão do GitHub.

## Plano de execução frontend

### Jornada do usuário

1. Abrir o editor da `002`; visualizar todos os tipos e respectivas peças.
2. Selecionar peça não alocada; informar container 1, orientação e X/Y/Z em mm, com suportes quando elevada.
3. Validar a composição; visualizar totais, estado e violations por peça/campo.
4. Selecionar violation, localizar peça na tabela/planta/elevação e corrigir o placement.
5. Alternar idioma sem perder o rascunho.

### Telas e componentes

- Workspace inserido na jornada existente, sem duplicar o cadastro de carga.
- Tabela por peça e formulário numérico com orientação/suportes.
- Lista de violations com ação de focar peça, planta X/Y e elevação X/Z em SVG não interativo.
- Resumo global e status com anúncios acessíveis.

### Estados de loading, vazio, sucesso e erro

- Vazio para composição sem tipos; não alocado para peça sem posição; loading para request em curso.
- Sucesso para composição física válida; invalidade com lista de violations; erro para falha HTTP/rede.
- Invalidar resultado depois de editar tipo, container ou placement; descartar respostas antigas.

### Contrato com a API

- `POST /api/v1/compositions/validate-placements` recebe composição da `002` e placements por peça.
- cm/kg numéricos, origem mm inteira, orientações e suportes estruturados; `200` com `valid`, placements/totais/violations; `422` para schema.
- `Loading Order` permanece metadado, nunca fonte de coordenadas; UI não recalcula regras de domínio.

### Internationalização

- `en`/`pt-BR` completos com paridade de chaves, locale persistido e rascunho preservado.
- IDs, códigos e nomes técnicos em inglês; mensagens acessíveis e instruções localizadas.

### Acessibilidade e responsividade

- Labels, `<fieldset>` e descrições de posição/suportes, associações `aria-describedby` às violations, foco e controle por teclado.
- Resumo textual dos esquemas e indicação visual que não depende apenas de cor; SVG com título/descrição.
- Tabela e painéis responsivos sem rolagem horizontal da página em 375 px e desktop.

### Testes frontend

- Edição por peça, suportes, orientações, quantidade e invalidação de rascunho.
- Paridade i18n, estados, realce por violation, seleção por teclado e rótulos/announcements.
- Integração API real, browser móvel/desktop e wheel de produção instalada.

### Type-check, lint e build

- `npm run type-check`, `npm run lint`, `npm test`, `npm run build` e `npm audit --audit-level=high`.
- Backend `unittest`, governança e validadores locais/remotos; CI executa ambas as camadas e integração.

### Critérios de aceite visuais e funcionais

- Todas as peças são identificáveis e editáveis; violations informam o que corrigir sem ocultar a peça afetada.
- Planta e elevação apresentam apenas placements existentes, com extents e destaque coerentes com a API.
- Jornada funciona em `en`/`pt-BR`, teclado, viewport móvel/desktop e wheel na mesma origem.

## Componentes e arquivos esperados

- `backend/src/log3dloader/domain/`: referências, placements, geometria, apoio, violations e validação pura.
- `backend/src/log3dloader/api/`: schemas, mappers, rota versionada e OpenAPI.
- `backend/tests/unit/domain/` e `backend/tests/api/`: fixtures/contrato/arquitetura.
- `frontend/src/`: workspace, formulário/tabela, SVGs, status, cliente tipado e i18n.
- `frontend/src/tests/` e `frontend/tests/`: componentes, API real, browser/wheel.
- `.github/workflows/spec-governance.yml`: gates novos sem remover os existentes.
- `specs/003-validacao-fisica-composicao/`: spec, plan e registro de evidências REA sem dados operacionais.

## Verificação final pelos critérios de aceite

- [x] Relacionar individualmente cada critério de `spec.md` a testes, evidências e resultado da CI.
  - Ação: publicar matriz na PR e registrar evidências no plano/issue.
  - Verificação: os 17 critérios foram relacionados individualmente em `matriz-aceite.md` e marcados após verificação; [run final 49854762774](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49854762774) verde; PR #6 mergeada e issue #5 fechada pelo vínculo `Closes #5`.
