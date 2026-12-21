# Plano de execução — 006

## Rastreabilidade

- **Issue:** [#13](https://github.com/CarlosEGoulart/Log3DLoader/issues/13)
- **Especificação:** `specs/006-prova-do-minimo/spec.md`
- **Estado:** Validada tecnicamente; branch criada da `main` em `9e103c8` (merge da PR #12); issue #13 criada antes destes documentos pelo `create_spec_issue.py`; entrevista e plano aprovados explicitamente, Etapas 1–9 verificadas. Etapa 10: CI verde na PR #14, commit documental ainda sujeito à CI final e merge/fechamento pendentes.

## Pré-requisitos e dependências

- `002`, `003`, `004` e `005` validadas, PRs mergeadas e issues fechadas; `main` limpa em `9e103c8`.
- Branch `feat/006-prova-do-minimo` criada da `main`; issue [#13](https://github.com/CarlosEGoulart/Log3DLoader/issues/13) criada antes destes documentos.
- A entrevista guiada e a aprovação explícita do plano estão concluídas; Etapas 1–9 foram executadas e verificadas. A Etapa 10 está em verificação final.

## Estratégia de testes

1. Converter cada critério aprovado em testes de domínio, API e UI; capturar falhas RED causadas por comportamento ausente, sem confundir falha ambiental.
2. Implementar o mínimo para GREEN, refatorar e executar suites completas, inclusive regressão da `002`/`003`/`004`/`005`.
3. Usar fixtures determinísticas: composição vazia, peça única, cargas pequenas dentro do benchmark com mínimo demonstrável (`proven`), cargas onde a prova não fecha dentro do orçamento (`not_proven` com explicação), peça maior que o container, payload excedente, empilhamento permitido/bloqueado, permutação da entrada (reprodutibilidade) e orçamento esgotado sem travamento.
4. Testar contrato OpenAPI da extensão, `422` de shape, enum `optimality` (`proven`/`not_proven`), dados da prova (budget/contagem/explicação) e regressão dos contratos da `005`; browser móvel/desktop com backend real e wheel instalada; CI com backend, frontend, integração e governança.
5. Antes do aceite executar lint, type-check, build, npm audit, validadores local/remoto, governança, `git diff --check`, `git fsck` e matriz individual de critérios.

## Estratégia de commits

- Cada etapa **concluída** corresponde a commit atômico `[SPEC 006][Etapa N] descrição` com escopo explícito; testes RED e implementação GREEN em commits separados.
- Adicionar apenas caminhos explícitos da etapa, nunca `git add -A`; revisar `git diff --cached --check` e `git diff --cached --stat` antes de cada commit.
- Marcar checklist somente após a verificação correspondente e registrar a evidência no mesmo commit. Não misturar alterações de specs futuras, nem fazer push direto em `main`.
- CI e evidência remota só são marcadas após execução na SHA publicada; merge preserva commits por etapa, issue #13 fecha pelo `Closes #13` e estado `Validada` só após merge/fechamento.

## Etapa 1 — Issue, branch, refinamento e rastreabilidade

- [x] Criar branch e issue canônica #13 antes dos documentos.
  - Ação: criar `feat/006-prova-do-minimo` da `main` e materializar a issue com objetivo, escopo, limites, frontend e critérios reais.
  - Verificação: issue [#13](https://github.com/CarlosEGoulart/Log3DLoader/issues/13) confirmada pelo validador remoto (título e marcador da SPEC 006); `git merge-base main HEAD` = `9e103c8` e branch `feat/006-prova-do-minimo` publicada em `origin`. A issue foi criada antes dos documentos materializados no commit `1ec1203`.
- [x] Conduzir entrevista guiada e obter aprovação explícita do plano materializado.
  - Ação: rodada 1 registrada: budget determinístico de configurações exploradas como critério autoritativo (duração informativa, sem corte por tempo de parede); modo exato automático dentro do benchmark; extensão de `/compositions/pack` sem rota nova. Rodada 2 registrada: benchmark ≤ 12 peças totais (constante nomeada); objeto técnico `proof` (`budget`/`explored`/`completed`) com explicação humanizada via i18n do frontend; resultado provado vem da busca exata, com fallback first-fit + `not_proven` quando o budget esgota.
  - Verificação: respostas registradas em `ee12e26`; usuário respondeu “Aprovo, iniciar desenvolvimento” à proposta consolidada e confirmou “Plano aprovado”; confirmação documental em `ca85f8c`. A execução da Etapa 1 foi autorizada em seguida; nenhuma etapa posterior foi iniciada.
- [x] Validar e publicar documentação de refinamento.
  - Ação: conferir identidade de issue em spec/plano/índice/roadmap e executar validadores; commit e push apenas na branch.
  - Verificação: commits `1ec1203` (issue, spec, plano, índice e roadmap), `ee12e26` (entrevista) e `ca85f8c` (aprovação) publicados em `origin/feat/006-prova-do-minimo`; `git ls-remote` confirmou `ca85f8c27cc7c0f6e81a6634f254eab93e24a1f4`. `validate_specs.py` e `validate_issue_links.py` OK, 35 testes de governança OK, `git diff --check` OK e árvore limpa antes deste registro de evidências.

## Etapa 2 — Investigação REA focalizada

- [x] Observar limites e status de optimalidade do oracle, se acessível.
  - Ação: carregar skill REA; definir cenários sintéticos e limites (exposição de optimalidade em `/api/pack`, mensagens da UI sobre mínimo/otimalidade), registrar Evidence IDs sem dados operacionais.
  - Verificação: análise estática do bundle shipped `index-C37qh9z8.js` (2 552 707 bytes, HTTP 200) e das páginas `cargoloader.pl`, registrada em `evidencia-rea-etapa-2.md` com observado/inferido/desconhecido e limitações; sem dados operacionais. Oracle não expõe veredicto `proven`/`not_proven`; expõe `max_time_s` (default 5, máx 10 s) e contagem de `candidates`/`exact runs` como diagnóstico. Decisão de prova do Log3DLoader permanece própria. Etapa 3 não iniciada.

## Etapa 3 — Testes RED do domínio da prova

- [x] Cobrir prova exata determinística, budget explícito, `proven`/`not_proven` e conservação conforme decisões aprovadas.
  - Ação: novo `backend/tests/unit/domain/test_packing_proof.py` com 17 testes RED cobrindo benchmark ≤ 12 peças (constante `BENCHMARK_MAX_PIECES`), budget determinístico (`EXACT_PROOF_BUDGET`, parâmetro `proof_budget`), objeto `proof {budget, explored, completed}`, `proven` somente com mínimo demonstrado, fallback first-fit + `not_proven` quando o budget esgota, reprodutibilidade/invariância sob permutação, conservação e invariantes físicos da `003`, peça oversize/payload fora do container e boundary 12/13 peças. Teste da `005` que exigia `not_proven` incondicional alinhado ao enum ampliado.
  - Verificação: commit `06ca36e`; suíte backend `160` testes com `17` erros RED causados por comportamento ausente (`AttributeError: ... no attribute 'BENCHMARK_MAX_PIECES'`), sem falha ambiental; `git diff --cached --check` OK. Etapa 4 (GREEN) não iniciada.

## Etapa 4 — Implementação GREEN do domínio

- [x] Implementar busca exata determinística reutilizando o solver e a validação física da `003`.
  - Ação: `packing.py` enumera posições, orientações e ordens de colocação para suportes menores, com poda segura por volume/payload e orçamento determinístico de placements; `ProofInfo` registra `budget`/`explored`/`completed`, com fallback first-fit em budget esgotado. Teste adicional confirmou RED para topo maior que os apoios e outro confirmou RED para budget inválido; ambos ficaram GREEN. A compatibilidade mínima de schema (`optimality` ampliado), tipo frontend e asserção browser foi ajustada para que o novo domínio não quebre a rota existente; objeto `proof` na API e indicador na UI permanecem nas Etapas 5–8.
  - Verificação: suíte backend 162/162 OK; Vitest 54/54, frontend lint/type-check/build OK; browser com wheel instalada 7/7 OK (executado antes das últimas correções internas de budget/poda); `validate_specs.py` OK, governança 35/35 OK e `validate_issue_links.py` OK; diff conferido. Nenhuma etapa posterior marcada como concluída.

## Etapa 5 — Testes RED da API

- [x] Testar extensão do contrato do solver, OpenAPI, `422` e regressão das rotas anteriores.
  - Ação: `backend/tests/api/test_packing_proof.py` acrescenta 7 cenários HTTP: mínimo provado com distribuição e peso, conservação de peça fora, fallback fora do benchmark, composição vazia, reprodutibilidade por permutação, documentação OpenAPI com `ProofResponse` obrigatório (`budget`, `explored`, `completed`) sem novo campo de request e regressão `422`/rota de validação.
  - Verificação: suíte backend com 169 testes; 6 RED (5 `KeyError: 'proof'` na resposta, 1 ausência de `proof` no schema OpenAPI) exatamente pelo contrato ainda não implementado; teste de `422`/rota anterior GREEN. Etapa 6 ainda não iniciada.

## Etapa 6 — Implementação GREEN da API

- [x] Expor schemas/rota da prova sem alterar contratos existentes.
  - Ação: adicionar `ProofResponse` obrigatório (`budget`, `explored`, `completed`) ao `PackingCompositionResponse` e mapear os três campos do `PackingResult.proof` na resposta da rota existente; `optimality` continua com `proven`/`not_proven`, sem novo campo de request nem rota nova. A explicação localizada e o indicador pertencem às Etapas 7–8.
  - Verificação: os 6 RED da Etapa 5 passaram a GREEN; suíte backend 169/169 OK, Vitest 54/54 OK, browser contra wheel instalada 7/7 OK, frontend lint/type-check/build OK; `validate_specs.py`, 35 testes de governança e `validate_issue_links.py` OK. Etapa 7 não iniciada.

## Etapa 7 — Testes RED do frontend

- [x] Testar indicador `proven`/`not_proven`, budget/explicação, i18n, acessibilidade e integração com o painel da `005`.
  - Ação: acrescentar seis testes RED em `frontend/src/tests/PackingWorkspace.test.tsx` com respostas `proof` sintéticas: mínimo provado sem texto contraditório, limite esgotado sem promessa de mínimo, prova não tentada, localização `en`/`pt-BR` sem nova requisição, anúncio acessível por `role="status"` com teclado em 375px e descarte de resultado obsoleto após edição com reexecução.
  - Verificação: `npm test -- src/tests/PackingWorkspace.test.tsx -t "packing proof indicator"`: 6 falhas RED por indicador/budget/explicação ausentes ou status não anunciado; os 9 testes existentes da `005` passaram isoladamente (`-t "SPEC 005"`); `npm run lint`, `npm run type-check` e `git diff --check` OK. Etapa 8 não iniciada.

## Etapa 8 — Implementação GREEN do frontend

- [x] Integrar indicador de prova, budget e explicação do limite ao painel de empacotamento.
  - Ação: tipar `PackingProof` no cliente; exibir status anunciado de `proven`/`not_proven`, contagem/budget da API e explicações localizadas para prova concluída, limite esgotado, prova não tentada e busca incompleta; substituir descrição contraditória e destacar o indicador com estilo responsivo. Atualizar fixture da `005` para o contrato obrigatório e alinhar asserção do browser ao status autoritativo da API. Sem novo cálculo de optimalidade no frontend.
  - Verificação: os 6 RED da Etapa 7 ficaram GREEN; Vitest 60/60, backend 169/169, browser com wheel instalada 7/7, frontend lint/type-check/build e `validate_specs.py`, governança 35/35 e `validate_issue_links.py` OK. A Etapa 9 de novos cenários de integração e CI permanece aberta.

## Etapa 9 — Integração e CI

- [x] Exercitar API real e wheel instalada em browser móvel/desktop e atualizar CI quando necessário.
  - Ação: novo cenário em `frontend/tests/test_browser_smoke.py` percorre 375px/1280px contra backend empacotado em wheel e frontend construído: `proven` com `proof`/mínimo e status acessível, edição invalida o resultado, 13 peças retornam `not_proven` sem busca e preservam peças, troca de idioma mantém contagem e status sem nova requisição, sem overflow horizontal. Workflow mantém jobs completos e adiciona teste focal de prova em domínio/API; identifica explicitamente o contrato frontend e browser da prova.
  - Verificação: browser com wheel 8/8 OK em ambos os viewports; suíte backend 169/169, Vitest 60/60, testes focais de prova backend 26/26 e painel frontend 15/15 OK; lint, type-check, build, `validate_specs.py`, 35 testes de governança e `validate_issue_links.py` OK. Configuração CI verificada localmente; execução remota na SHA da PR ainda pendente da Etapa 10.

## Etapa 10 — Gates locais, PR e evidências remotas

- [x] Executar suíte completa, validadores e matriz individual de aceite.
  - Ação: matriz em `matriz-aceite.md` liga individualmente os oito critérios a testes e evidência; revisão REA ancora os limites **declarados na documentação** em IDs de inspeção da página pública e delimita o desconhecido sobre runtime.
  - Verificação: backend 169/169, Vitest 60/60, browser/wheel 8/8, governança 35/35, lint/type-check/build OK, audit 0 vulnerabilidades, validadores local/remoto OK, `git diff --check` OK e `git fsck --no-reflogs` sem erros (objetos pendentes apenas); CI com quatro jobs verdes em `f43db5fd78521f7a1b3fcd8b84f3f15bd1b7ef05` ([run 50808891699](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50808891699)).
- [x] Abrir PR para `main` com `Closes #13` e confirmar jobs na SHA publicada.
  - Ação: PR draft [#14](https://github.com/CarlosEGoulart/Log3DLoader/pull/14) aberta para `main` com `Closes #13`; removê-la do modo draft somente depois de reconfirmar os checks no último commit documental.
  - Verificação: quatro checks (`validate`, `backend`, `frontend`, `integration`) concluídos com sucesso em `f43db5fd78521f7a1b3fcd8b84f3f15bd1b7ef05` ([run 50808891699](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50808891699)); o último commit documental requer nova verificação antes do merge.
- [ ] Merge e encerramento administrativo no padrão da `002`/`004`/`005` (evidência na própria branch, sem branch separada de encerramento).

## Plano de execução frontend

### Jornada do usuário

Validar a composição no editor existente, executar **Run packing**, ver o indicador `proven`/`not_proven` com o budget/contagem explorada e a explicação do limite da prova, revisar o resumo por container e, quando infactível, corrigir a carga e reexecutar.

### Telas e componentes

Painel de empacotamento da `005` acrescido do indicador de optimalidade provada/não provada, contagem/budget da busca e explicação do limite; integração com o workspace físico existente já entregue na `005`.

### Estados de loading, vazio, sucesso e erro

Estados da `005` preservados (vazio, carregando, sucesso, erro de rede/`422`); novo estado informativo quando a prova não fecha dentro do orçamento (`not_proven` com explicação), nunca um erro; resultado obsoleto descartado após editar a composição.

### Contrato com a API

Extensão documentada em OpenAPI do contrato da `005`: enum `optimality` (`proven`/`not_proven`) e objeto técnico `proof` (`budget`, `explored`, `completed`), sem novos parâmetros na requisição; frontend gera a explicação localizada a partir desses dados e não recalcula a prova localmente.

### Internationalização

Textos `en`/`pt-BR` com paridade de chaves; códigos técnicos estáveis; explicações de provado/não provado, budget e limite da prova localizadas.

### Acessibilidade e responsividade

Labels, status anunciados, foco visível, operação por teclado; largura móvel 375px e desktop sem overflow horizontal.

### Testes frontend

Componentes para indicador, budget/explicação, i18n e concorrência; browser com API real e wheel instalada, incluindo viewport móvel/desktop e regressão do empacotamento da `005` e da edição da `002`–`004`.

### Type-check, lint e build

`npm test`, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high`; backend `unittest`, validadores e CI com jobs das duas camadas e integração.

### Critérios de aceite visuais e funcionais

Indicador `proven`/`not_proven` inequívoco, budget e explicação do limite visíveis, tela bilíngue acessível; API como autoridade; nenhuma promessa de mínimo fora da prova.

## Componentes e arquivos esperados

- `backend/src/log3dloader/domain/`: busca exata determinística reutilizando solver e validação física.
- `backend/src/log3dloader/api/`: schemas, mappers e extensão da rota do solver.
- `backend/tests/unit/domain/` e `backend/tests/api/`: prova, budget, reprodutibilidade e regressões.
- `frontend/src/`: indicador de prova, budget, i18n e cliente tipado; `frontend/src/tests/` e `frontend/tests/`: componentes e browser/wheel.
- `.github/workflows/spec-governance.yml`: preservar gates e acrescentar verificações da 006 se necessário.
- `specs/006-prova-do-minimo/`: spec, plano, matriz e evidência REA quando verificadas.
