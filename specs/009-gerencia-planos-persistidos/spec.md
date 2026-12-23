# Especificação 009 — Gerência de planos persistidos

## Rastreabilidade

- **Issue:** [#20](https://github.com/CarlosEGoulart/Log3DLoader/issues/20)
- **Estado:** Validada e encerrada pela [PR #21](https://github.com/CarlosEGoulart/Log3DLoader/pull/21), mergeada em `0b63dab6df310a0a28186e9158281b60b964f55a`; issue #20 fechada como `completed`. Seis critérios verificados localmente e quatro jobs verdes na última SHA documental `94d9a936f7a8f6afa184b5bae062ee91a114cda8` ([run 51349820401](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/51349820401), [registro pré-merge](https://github.com/CarlosEGoulart/Log3DLoader/pull/21#issuecomment-7995361250)). Issue criada antes destes documentos; branch `feat/009-gerencia-planos-persistidos` criada de `main` limpa. Entrevista guiada e plano de execução aprovados explicitamente antes de implementar.

## Objetivo

Persistir e recuperar planos locais sem autenticação, com CRUD em SQLite e biblioteca de planos funcional no frontend existente. O editor manual permanece utilizável; nenhuma operação substitui ou descarta silenciosamente o rascunho atual.

## Contexto e dependências

- SPEC 002 validada: contrato de container, cargas, validação e até 1.000 tipos de carga.
- SPEC 003–008 validadas: manter intactos contratos existentes de validação, solver, XLSX e a experiência manual.
- `docs/specs.md`: capacidade 009 compreende CRUD SQLite e biblioteca de planos na própria vertical slice. A visualização/edição 3D e o redesign de navegação pertencem a capacidades posteriores.

## Decisões confirmadas na entrevista

1. Persistir **nome, container e cargas manuais completas**, com orientações, empilhamento, quantidade e grupo de parada; não persistir placements, prova nem resultado do solver.
2. Rejeitar nomes repetidos sem distinção de caixa e gravações com revisão desatualizada com HTTP 409, sem sobrescrever dados.
3. Entregar a biblioteca como painel na página atual, sem criar rota antecipada.
4. O usuário aprovou explicitamente o plano que inclui issue antes dos documentos, REA focal, TDD domínio/API/frontend, browser com wheel, CI e merge somente depois de implementação e documentação completas.

## Escopo da vertical slice

### Domínio e armazenamento

- Representar plano com identificador estável, nome, composição manual, revisão e datas de criação/alteração; normalizar/validar os dados com as regras existentes.
- SQLite em caminho de dados local configurável e fora do Git; inicialização idempotente, consultas determinísticas, alterações atômicas, recuperação após reinício e isolamento entre bancos configurados.
- Normalizar nomes para comparação sem distinção de caixa; tratar nome vazio, duplicado e revisão obsoleta sem perda silenciosa. Testar concorrência e falhas de armazenamento sem gravar composição parcial.

### API

- CRUD versionado sob `/api/v1/plans`: criar, listar, obter, atualizar/salvar, renomear, duplicar e excluir, com OpenAPI tipado; exigir revisão esperada nas operações que alteram um plano existente.
- Responder 404 para ID inexistente, 409 para nome/revisão conflitante e 422 para entrada inválida. Não alterar contratos das APIs de composição existentes.
- Configurar caminho do banco sem embutir dados operacionais, credenciais ou dados do usuário no wheel/Git. Sem contas ou sync remoto.

### Frontend

- Painel de biblioteca na página atual: listar, criar, abrir, salvar, duplicar, renomear e excluir; feedback por operação, estados vazios, loading, sucesso, erro e conflito.
- Abrir/substituir somente com confirmação quando houver alterações não salvas; guardar identidade e revisão do plano aberto, recarregar conflitos sem sobrescrever rascunho local.
- `en`/`pt-BR`, teclado, foco e anúncios acessíveis; responsivo em 375px e 1280px, sem overflow. Manter o editor, importação/exportação e packing funcionais.

### Evidências e testes

- Investigar com REA somente o fluxo público de salvar/abrir e as limitações de conta do oracle, distinguindo observado, inferido e desconhecido; não importar regras de terceiros para o núcleo.
- TDD com falhas RED esperadas no armazenamento, API e frontend; testes GREEN e regressões; browser real com wheel instalada e banco efêmero verificando ciclo após reinício; quatro jobs CI, audit e validadores.

## Fora de escopo

- Autenticação, colaboração, sincronização em nuvem, contas, persistência de resultados do solver, placements ou 3D; rotas novas e redesign visual pertencem a outras specs.
- Alterações de integrações externas, regras de cliente ou armazenamento de arquivos sensíveis no repositório.

## Entradas e saídas

- **Entrada:** nome e composição manual fornecidos pelo usuário, ID e revisão esperada nas mutações aplicáveis.
- **Saída:** plano persistido/atualizado, lista ordenada ou plano recuperado; erros estruturados 404/409/422 sem efeitos parciais.

## Critérios de aceite

- [x] Criar e recuperar um plano preserva nome, container, cargas, grandezas, orientações e grupo de parada, inclusive composição vazia; dados sobrevivem ao reinício e não vão para o Git.
- [x] Listar, salvar, duplicar, renomear e excluir funcionam de forma atômica; IDs estáveis, revisão monotônica e ordem de listagem determinística.
- [x] Nome duplicado sem distinção de caixa ou revisão antiga devolve 409 sem perda de dados; IDs ausentes devolvem 404, dados inválidos 422; OpenAPI documenta cada contrato.
- [x] O painel bilíngue executa todas as ações reais contra API, preserva o rascunho em erros/conflitos e exige confirmação antes de descartar alterações não salvas.
- [x] REA focal documenta Evidence IDs e limites sem presumir acesso a recursos autenticados.
- [x] Testes backend, frontend e browser/wheel móvel/desktop, regressões, lint, type-check, build, audit, validadores local/remoto e os quatro jobs de CI passam na SHA documental final antes do merge. Última SHA `94d9a936f7a8f6afa184b5bae062ee91a114cda8`, quatro jobs verdes no [run 51349820401](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/51349820401), confirmados **antes** do merge na [PR #21](https://github.com/CarlosEGoulart/Log3DLoader/pull/21#issuecomment-7995361250).
