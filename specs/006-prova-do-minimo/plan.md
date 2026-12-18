# Plano de execução — 006

## Rastreabilidade

- **Issue:** [#13](https://github.com/CarlosEGoulart/Log3DLoader/issues/13)
- **Especificação:** `specs/006-prova-do-minimo/spec.md`
- **Estado:** Aprovada; branch criada da `main` em `9e103c8` (merge da PR #12); issue #13 criada antes destes documentos pelo `create_spec_issue.py`; entrevista concluída em duas rodadas e plano aprovado explicitamente. Execução da Etapa 1 aguarda nova autorização do usuário.

## Pré-requisitos e dependências

- `002`, `003`, `004` e `005` validadas, PRs mergeadas e issues fechadas; `main` limpa em `9e103c8`.
- Branch `feat/006-prova-do-minimo` criada da `main`; issue [#13](https://github.com/CarlosEGoulart/Log3DLoader/issues/13) criada antes destes documentos.
- A entrevista guiada e a aprovação explícita do plano estão concluídas; a execução da Etapa 1 e das seguintes aguarda autorização separada do usuário.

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

- [ ] Criar branch e issue canônica #13 antes dos documentos.
  - Ação: criar `feat/006-prova-do-minimo` da `main` e materializar a issue com objetivo, escopo, limites, frontend e critérios reais.
  - Verificação: a registrar.
- [ ] Conduzir entrevista guiada e obter aprovação explícita do plano materializado.
  - Ação: rodada 1 registrada: budget determinístico de configurações exploradas como critério autoritativo (duração informativa, sem corte por tempo de parede); modo exato automático dentro do benchmark; extensão de `/compositions/pack` sem rota nova. Rodada 2 registrada: benchmark ≤ 12 peças totais (constante nomeada); objeto técnico `proof` (`budget`/`explored`/`completed`) com explicação humanizada via i18n do frontend; resultado provado vem da busca exata, com fallback first-fit + `not_proven` quando o budget esgota. Aprovação explícita recebida; execução aguarda autorização separada.
  - Verificação: usuário respondeu “Aprovo, iniciar desenvolvimento” à proposta consolidada e confirmou “Plano aprovado”; solicitou aguardar autorização para executar a Etapa 1. Checklist permanece aberto até essa execução e sua verificação.
- [ ] Validar e publicar documentação de refinamento.
  - Ação: conferir identidade de issue em spec/plano/índice/roadmap e executar validadores; commit e push apenas na branch.
  - Verificação: a registrar.

## Etapa 2 — Investigação REA focalizada

- [ ] Observar limites e status de optimalidade do oracle, se acessível.
  - Ação: carregar skill REA; definir cenários sintéticos e limites (exposição de optimalidade em `/api/pack`, mensagens da UI sobre mínimo/otimalidade), registrar Evidence IDs sem dados operacionais.
  - Verificação: a registrar.

## Etapa 3 — Testes RED do domínio da prova

- [ ] Cobrir prova exata determinística, budget explícito, `proven`/`not_proven` e conservação conforme decisões aprovadas.
  - Ação: a registrar.
  - Verificação: a registrar.

## Etapa 4 — Implementação GREEN do domínio

- [ ] Implementar busca exata determinística reutilizando o solver e a validação física da `003`.
  - Ação: a registrar.
  - Verificação: a registrar.

## Etapa 5 — Testes RED da API

- [ ] Testar extensão do contrato do solver, OpenAPI, `422` e regressão das rotas anteriores.
  - Ação: a registrar.
  - Verificação: a registrar.

## Etapa 6 — Implementação GREEN da API

- [ ] Expor schemas/rota da prova sem alterar contratos existentes.
  - Ação: a registrar.
  - Verificação: a registrar.

## Etapa 7 — Testes RED do frontend

- [ ] Testar indicador `proven`/`not_proven`, budget/explicação, i18n, acessibilidade e integração com o painel da `005`.
  - Ação: a registrar.
  - Verificação: a registrar.

## Etapa 8 — Implementação GREEN do frontend

- [ ] Integrar indicador de prova, budget e explicação do limite ao painel de empacotamento.
  - Ação: a registrar.
  - Verificação: a registrar.

## Etapa 9 — Integração e CI

- [ ] Exercitar API real e wheel instalada em browser móvel/desktop e atualizar CI quando necessário.
  - Ação: a registrar.
  - Verificação: a registrar.

## Etapa 10 — Gates locais, PR e evidências remotas

- [ ] Executar suíte completa, validadores e matriz individual de aceite.
- [ ] Abrir PR para `main` com `Closes #13` e confirmar jobs na SHA final.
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
