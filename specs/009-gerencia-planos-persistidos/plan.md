# Plano de execução — 009

## Rastreabilidade

- **Issue:** [#20](https://github.com/CarlosEGoulart/Log3DLoader/issues/20)
- **Especificação:** `specs/009-gerencia-planos-persistidos/spec.md`
- **Estado:** Validada e encerrada; [PR #21](https://github.com/CarlosEGoulart/Log3DLoader/pull/21) mergeada em `0b63dab6df310a0a28186e9158281b60b964f55a`, issue #20 fechada como `completed`. Os quatro jobs passaram na SHA documental final `94d9a936f7a8f6afa184b5bae062ee91a114cda8` ([run 51349820401](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/51349820401)); entrevista e plano aprovados antes da issue, branch e documentos. Nenhuma outra spec em implementação.

## Dependências e decisões

- SPEC 002 e SPEC 003–008 validadas; branch `feat/009-gerencia-planos-persistidos` derivada de `main` sincronizada e limpa.
- Persistir somente nome/container/cargas manuais; conflito de nome/revisão retorna 409, sem overwrite; biblioteca integrada à página atual.
- Proposta técnica para execução: SQLite fora do Git em diretório de dados local com caminho configurável, ID estável, normalização `casefold` de nome, revisão monotônica e transações. Fixar detalhes do contrato durante o TDD antes de GREEN.

## Estratégia de testes

1. Escrever testes RED do domínio/armazenamento, confirmar falha por capacidade ausente, implementar mínimo GREEN e refatorar; repetir na API e no frontend.
2. Cobrir plano vazio e múltiplas cargas, dimensões/decimais, orientações, grupo de parada, Unicode/casefold, duplicação, revisão obsoleta, concorrência, reinício, falha atômica, 404/409/422 e OpenAPI.
3. Cobrir painel vazio, loading, todos os comandos, rascunho não salvo, conflito e rede indisponível em `en`/`pt-BR` com teclado, 375px/1280px e wheel instalada.
4. Rodar suíte completa, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high`, validadores e quatro jobs CI em SHA final.

## Estratégia de commits

- Um commit atômico `[SPEC 009][Etapa N] descrição` por etapa verificada; commits RED e GREEN separados.
- `git add --` com caminhos explícitos; nunca `git add -A`. Verificar índice (`git diff --cached --check` e `git diff --cached --stat`) e marcar o checklist somente após executar a verificação da tarefa e registrar evidência.
- Não fazer merge enquanto implementação, matriz de aceite, documentação e CI da **última SHA da PR** não estiverem concluídas. A confirmação de merge, issue fechada e `main` limpa é factual e posterior ao merge, não uma antecipação documental.

## Etapa 1 — Rastreabilidade e aprovação

- [x] Criar issue canônica antes dos documentos, branch, spec/plano, índice e roadmap e validar rastreabilidade.
  - Ação: [issue #20](https://github.com/CarlosEGoulart/Log3DLoader/issues/20) criada pelo `create_spec_issue.py` com marcador `009` e escopo aprovado **antes** de `spec.md`/`plan.md`; branch exclusiva `feat/009-gerencia-planos-persistidos` criada da `main` limpa em `767198ef21209f4bd106b1961ddc8cd799527aed`. Entrevista fixou composição manual, conflito 409 e painel na tela atual; o usuário selecionou **“Aprovo o plano”** na pergunta explícita sobre TDD, REA, CI e merge após documentação completa.
  - Verificação: criação retornou `{"number":20,"url":"https://github.com/CarlosEGoulart/Log3DLoader/issues/20"}`; `git status --short --branch` confirmou branch sem alterações preexistentes; `validate_specs.py`, `validate_issue_links.py` e 35 testes de governança OK. `spec.md`, `plan.md`, índice e roadmap registram a mesma issue; esta etapa contém somente documentos.

## Etapa 2 — REA focal

- [x] Observar salvar/abrir no oracle público e limitar afirmações ao que foi realmente visto.
  - Ação: [`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md) registra duas capturas públicas em Chromium sem login: clique em `Save plan Free account` (`ev_a7eb199d26859169e0062936fa410484576b7f37a76e9e0ecbcacf73851bd641`) e menu `Tools` → `My plans Free account` (`ev_2c101bf4a497f60165fbb357cfbfc62b068a905247b513140cb698f74692d7c0`).
  - Verificação: ambas as ações abriram diálogo de conta gratuita sem salvar ou abrir plano; URLs permaneceram `/app`, navegadores temporários encerrados (`terminated-owned-process`). Observado, inferido e desconhecido separados, cobertura limitada à experiência pública; nenhum dado operacional, login ou chamada autenticada.

## Etapa 3 — Testes RED de domínio/SQLite

- [x] Cobrir persistência, identidade, normalização, conflito e reinício.
  - Ação: `backend/tests/unit/domain/test_plan_repository.py` contém 10 contratos para round-trip, plano vazio, normalização Unicode, ordenação, revisão, duplicação, exclusão, IDs ausentes e escrita concorrente.
  - Verificação: `PYTHONPATH=backend/src python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -q` executou 228 testes; somente os 10 novos falharam, todos por `ModuleNotFoundError: No module named 'log3dloader.storage'`; 218 testes existentes passaram. `python -X utf8 -m py_compile backend/tests/unit/domain/test_plan_repository.py` passou.

## Etapa 4 — Domínio/SQLite GREEN

- [x] Persistir plano íntegro em banco local configurável e transações atômicas.
  - Ação: `backend/src/log3dloader/storage/plans.py` implementa planos imutáveis, round-trip fiel em JSON/SQLite, nome com chave `casefold` única, ID UUID, timestamps UTC, revisão monotônica e transações com `BEGIN IMMEDIATE` para mutações concorrentes; conexão e banco são locais ao caminho informado.
  - Verificação: `PYTHONPATH=backend/src python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -q` passou com 228 testes, incluindo os 10 contratos RED da Etapa 3; validar também governança local/remota e índice antes do commit.

## Etapa 5 — Testes RED da API

- [x] Cobrir CRUD, OpenAPI, 404/409/422 e reinício.
  - Ação: `backend/tests/api/test_plans.py` contém seis jornadas HTTP com banco isolado por teste e contrato para `create_app(database_path=...)`, CRUD, dados manuais, recuperação, erros e OpenAPI.
  - Verificação: `PYTHONPATH=backend/src python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -q` rodou 234 testes; 228 passaram e os seis novos falharam por `TypeError: create_app() got an unexpected keyword argument 'database_path'` (RED esperado).

## Etapa 6 — API GREEN

- [x] Expor CRUD versionado e tipos sem alterar rotas existentes.
  - Ação: `api/plans.py` expõe criar/listar/obter/salvar/renomear/duplicar/excluir sob `/api/v1/plans`; `schemas.py` tipa requests/responses; `create_app(database_path=...)` configura banco por instância, com padrão no diretório de dados local (ou `LOG3DLOADER_DATA_DIR`), sem escrever no Git no import.
  - Verificação: `PYTHONPATH=backend/src python -X utf8 -m unittest discover -s backend/tests -p 'test_*.py' -q` passou com 234 testes, incluindo seis HTTP; o teste de versão `0` revelou validação 422 correta, então o cenário de conflito foi corrigido para usar revisão positiva obsoleta `1` após salvar revisão `2`. Executar validadores antes de marcar commit.

## Etapa 7 — Testes RED do frontend

- [x] Cobrir jornada da biblioteca, rascunho, conflito, i18n e acessibilidade.
  - Ação: `frontend/src/tests/PlanLibrary.test.tsx` contém quatro jornadas iniciais de carregamento/vazio, criar/salvar, confirmação de descarte e conflito preservando rascunho; ampliar na Etapa 8 para duplicar/renomear/excluir, teclado e idiomas.
  - Verificação: `npm test -- --reporter=dot` executou 80 testes: 76 anteriores passaram e os quatro novos falharam por não existir o botão acessível `Open plan library` (RED esperado).

## Etapa 8 — Frontend GREEN

- [x] Integrar biblioteca na página atual à API real.
  - Ação: `components/PlanLibrary.tsx` contém painel recolhível carregado sob demanda para não interferir nos fluxos existentes, CRUD tipado em `api/client.ts`, nome/revisão, confirmação nativa antes de abrir com alterações não salvas ou excluir, erro/conflito sem limpar rascunho, respostas de lista obsoletas descartadas; `App.tsx` integra editor e restauração; dicionários `en`/`pt-BR` e CSS responsivo adicionados. Sete jornadas frontend cobrem carregamento/vazio, CRUD, confirmação, conflito, falha de rede e idioma.
  - Verificação: `npm test -- --reporter=dot` passou 83/83, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high` (zero vulnerabilidades) e suíte backend 234/234 passaram. Rodar novamente após última correção de estilo e controles antes do commit.

## Etapa 9 — Browser, CI e documentação de aceite

- [x] Exercitar CRUD e reinício com wheel instalada e preparar CI; verificar critérios locais individualmente.
  - Ação: `frontend/tests/test_browser_smoke.py` usa a aplicação servida pela wheel instalada em Chromium 375px/1280px, banco efêmero externo via `LOG3DLOADER_DATA_DIR`, API real e reinício de uvicorn; `backend/README.md` descreve uso, armazenamento e contratos; `.github/workflows/spec-governance.yml` executa explicitamente testes backend/frontend/browser da 009; `matriz-aceite.md` liga seis critérios a evidências sem antecipar CI remota. Corrigido o teardown Windows para substituir `type(self).api` após reinício, permitindo encerrar processo e limpar instalação.
  - Verificação: backend **234/234**, frontend **84/84**, browser/wheel **13/13**, governança **35/35**, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high` (0 vulnerabilidades), `validate_specs.py`, `validate_issue_links.py` e `git diff --check` passaram. CI da última SHA, publicação de PR e merge permanecem **pendentes na Etapa 10**.

## Etapa 10 — PR, gates finais e encerramento

- [x] Publicar PR com `Closes #20` somente após implementação e documentação completas na mesma branch.
  - Ação: PR [#21](https://github.com/CarlosEGoulart/Log3DLoader/pull/21) aberta **em draft** com `Closes #20` após commits das Etapas 1–9, matriz de aceite e documentação operacional. Em revisão final, impedir falso feedback de sucesso quando um segundo aviso de descarte é cancelado durante uma resposta tardia; a CI é reexecutada após cada commit de revisão. Revisar diff, índice, matriz e checklist técnico; exigir quatro jobs verdes na SHA documental final.
  - Verificação: os quatro jobs `validate`, `backend`, `frontend`, `integration` passaram na HEAD `94d9a936f7a8f6afa184b5bae062ee91a114cda8` ([run 51349820401](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/51349820401)); prova [publicada na PR antes do merge](https://github.com/CarlosEGoulart/Log3DLoader/pull/21#issuecomment-7995361250), HEAD reconfirmada após tirar de draft, com `mergeable_state: clean`. Seis critérios da matriz verificados; backend 234/234, frontend 85/85, browser/wheel 13/13, governança 35/35, lint/type-check/build/audit e validadores local/remoto OK.
- [x] Confirmar merge, fechamento e sincronização sem antecipar a evidência.
  - Ação: merge **por merge commit**, preservando commits por etapa; [PR #21](https://github.com/CarlosEGoulart/Log3DLoader/pull/21) mergeada em `0b63dab6df310a0a28186e9158281b60b964f55a`, issue #20 fechada pela PR; checkout/pull `--ff-only` da `main`.
  - Verificação: API GitHub retornou PR `closed` com `merged_at`, issue #20 `closed/completed` e `main` remota na mesma SHA do merge; `git status --short --branch` mostrou `main...origin/main` limpa. Após o merge, validadores local/remoto, 35 testes de governança, backend 234/234 e frontend 85/85 passaram. Registro administrativo feito **após** os fatos, sem atribuir a nova SHA administrativa ao gate pré-merge.

## Plano de execução frontend

### Jornada do usuário

Na tela atual, criar plano nomeado a partir do rascunho, abrir da biblioteca, editar e salvar com revisão, duplicar, renomear e excluir. Ao abrir outro plano com modificações não salvas, exigir confirmação explícita; conflitos mantêm o rascunho atual e permitem recarregar.

### Telas e componentes

Painel de biblioteca integrado ao planejador existente: lista com ações por plano, formulário de nome e confirmação de descarte/exclusão; nenhuma nova rota. O editor manual, import/export e workspace físico permanecem.

### Estados de loading, vazio, sucesso e erro

Biblioteca vazia, carregamento, sucesso, erro de rede, 404 de plano removido, 409 de nome/revisão e confirmação pendente; botões protegidos de ação dupla e respostas antigas descartadas.

### Contrato com a API

Consumir CRUD versionado `/api/v1/plans`, enviar revisão esperada ao alterar/excluir; tratar respostas tipadas e erros 404/409/422 sem sobrescrever o rascunho. O backend é a fonte autoritativa de ID/revisão.

### Internationalização

Mensagens e rótulos `en`/`pt-BR` com paridade; IDs/códigos estáveis não traduzidos.

### Acessibilidade e responsividade

Lista/ações acessíveis por teclado, foco restaurado após diálogo, avisos anunciados, nomes rotulados e contraste adequado; 375px e 1280px sem overflow horizontal.

### Testes frontend

Vitest para ações, estado não salvo, diálogo, concorrência, i18n e falhas; browser/wheel com API real e banco temporário para criar/abrir/salvar/duplicar/renomear/excluir e recuperar após reinício.

### Type-check, lint e build

`npm test`, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high` e quatro jobs de CI.

### Critérios de aceite visuais e funcionais

Biblioteca funcional (não placeholder), com nome/revisão identificáveis, confirmação explícita e feedback contextual, sem bloquear o fluxo manual já entregue.
