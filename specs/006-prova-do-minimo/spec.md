# Especificação 006 — Prova do mínimo em casos pequenos

## Rastreabilidade

- **Issue:** [#13](https://github.com/CarlosEGoulart/Log3DLoader/issues/13)
- **Estado:** Em refinamento; branch criada da `main` e issue canônica materializada antes destes documentos; entrevista guiada iniciada após autorização do usuário para iniciar a spec 006.

## Objetivo

Demonstrar, no resultado do solver, se o número de containers usado é o mínimo para composições pequenas definidas por benchmark: retornar `proven` somente quando o mínimo for demonstrado dentro de um orçamento explícito e `not_proven` explícito caso contrário, mantendo solução factível, conservação e reprodutibilidade integral. Estende a vertical slice da `005` (domínio, API e frontend bilíngue) com indicador de prova e explicação do limite da prova.

## Contexto e dependências

- `002-editor-cargas-containers` (**Validada**, issue #3): itens, canonicalização e totais que alimentam o solver.
- `003-validacao-fisica-composicao` (**Validada**, issue #5): regras físicas autoritativas (limites, colisão, apoio, payload, empilhamento e ciclos) como política de factibilidade da busca exata.
- `004-semantica-lifo-paradas` (**Validada**, issue #9): grupos de parada e dependências de descarga permanecem contexto; a prova não inventa ordem física de carregamento nem rota pela porta.
- `005-solver-alocador-inicial` (**Validada**, issue #11): solver first-fit decrescente por volume com ordem canônica, `optimality="not_proven"` sempre, peças excedentes fora com `piece_outside_container` e painel "Packing"/"Empacotamento". A `006` estende esse resultado com a prova do mínimo.
- `docs/specs.md`: modo exato para carga pequena definida por benchmark; orçamento de tempo explícito; `proven` somente com prova do menor número de containers; `not_proven` explícito quando a prova não fechar; solução factível em todos os casos. **Foco REA obrigatório:** limites e status de optimalidade do oracle.

## Escopo da vertical slice

### Domínio

- Busca exata determinística que decide a factibilidade de alocar a composição em `k` containers idênticos (prova de infactibilidade para `k-1` e factibilidade para `k`), demonstrando o número mínimo de containers para cargas pequenas.
- Orçamento de prova explícito com limite documentado e determinístico; quando esgotado, o resultado é `not_proven` sem travar ou falhar.
- `optimality`: `proven` somente quando o mínimo é demonstrado; `not_proven` nos demais casos; nenhuma resposta promete mínimo fora da prova.
- Solução factível e conservação de peças/peso da `005` mantidos em todos os casos; núcleo puro, sem ERP, oracle ou heurísticas de rota física.

### API

- Extensão documentada em OpenAPI que preserva o contrato da `005`: enum de `optimality` (`proven`/`not_proven`) e parâmetros opcionais de prova/budget conforme decisão da entrevista.
- `422` estruturado permanece para composição malformada; rotas das `002`/`003`/`004`/`005` inalteradas.

### Frontend

- Indicador `proven`/`not_proven` no resultado do empacotamento (painel da `005`) com budget/contagem explorada e explicação do limite da prova.
- Bilíngue `en`/`pt-BR`, estados acessíveis, teclado, foco/labels e mobile/desktop; frontend não recalcula a prova localmente.

### Evidência e verificação

- Investigar limites e status de optimalidade do oracle com REA (exposição de optimalidade em `/api/pack`, limites declarados na UI), delimitando alvo, cenários, Evidence IDs e cobertura, distinguindo observado, inferido e desconhecido. A política de prova do Log3DLoader é decisão própria do projeto, não equivalência com o oracle.
- TDD de domínio, API e frontend, integração browser com API real e wheel instalada, regressão da `002`–`005`, lint, type-check, build, audit, governança e CI.

## Fora de escopo

- Prova do mínimo para cargas grandes (sem garantia de desempenho além do benchmark).
- Prova de mínimo com objetivos múltiplos (peso, volume, estabilidade).
- Edição manual completa (`011`), visualização 3D (`010`), persistência (`009`), planilha (`007`/`008`), PDF (`012`) e regras de ERP/Millpar.
- Alterações em `SCRIPTS_P2P` e integrações externas.

## Entradas e saídas

- **Entradas:** composição da `005` (template de container e itens validados pela `002`); parâmetros opcionais de prova/budget conforme decisão da entrevista.
- **Saídas:** distribuição por container (índice, peças com posição/orientação, peso e ocupação), peças fora do container com destaque, `optimality` (`proven`/`not_proven`) e dados da prova (orçamento/contagem explorada e explicação do limite) quando aplicável.
- **Erros:** composição malformada em `422` estruturado (como na `005`); orçamento esgotado produz `not_proven` explícito, nunca erro nem resultado silencioso.

## Regras confirmadas

- Resultados `proven` e `not_proven` reprodutíveis para a mesma entrada normalizada (budget determinístico; medição de tempo é informativa, não critério de decisão — a confirmar na entrevista).
- `proven` somente com o número mínimo de containers demonstrado; `not_proven` nunca promete mínimo.
- Solução factível, conservação de peças/peso e regras físicas da `003` mantidas em todos os casos.
- Uma mesma spec entrega domínio, API, UI executável, integração real, testes das duas camadas e CI.

## Decisões da entrevista — confirmadas

_(a preencher durante a entrevista guiada)_

## Perguntas em aberto

- Orçamento autoritativo da prova: contagem determinística de configurações exploradas vs. tempo de parede (o roadmap exige "orçamento de tempo explícito"; a reprodutibilidade da `005` exige determinismo).
- Gatilho do modo exato e tamanho do benchmark: automático dentro de um limite de peças/containers definido por teste vs. parâmetro explícito da request vs. ambos.
- Contrato da API: extensão de `POST /api/v1/compositions/pack` (enum `optimality` + parâmetros opcionais) vs. rota dedicada de prova.

## Critérios de aceite

- [ ] Composições pequenas dentro do benchmark retornam `optimality="proven"` somente quando o número mínimo de containers é demonstrado; caso contrário `"not_proven"` com explicação explícita.
- [ ] Resultados `proven` e `not_proven` são reprodutíveis para a mesma entrada normalizada (budget determinístico).
- [ ] Todos os casos conservam peças/peso e a factibilidade física da `003`, sem perda silenciosa.
- [ ] A prova respeita o orçamento explícito; quando esgotado, o resultado é `not_proven` sem travar ou falhar.
- [ ] A API documenta a extensão em OpenAPI sem quebrar rotas e contratos das specs `002`–`005`.
- [ ] O frontend exibe `proven`/`not_proven` com budget e explicação do limite da prova, acessível em `en`/`pt-BR`.
- [ ] Testes de domínio, API, browser com wheel instalada, lint, type-check, build, audit, validadores e CI passam sem regressão das specs `002`–`005`.
- [ ] Evidência REA dos limites de optimalidade do oracle separa observado, inferido e desconhecido, com IDs e limitações.

## Plano de execução frontend

- **Jornada:** cadastrar/validar a composição, executar Run packing, ver o indicador `proven`/`not_proven` com budget e explicação do limite da prova, e corrigir a carga quando infactível.
- **Telas/estados:** painel de empacotamento da `005` com o novo indicador; estados de vazio, carregando, sucesso, limite da prova alcançado e erro.
- **Contrato:** rota dedicada ou extensão de `/pack` conforme decisão da entrevista; frontend exibe o status da API sem recalcular a prova.
- **i18n e acessibilidade:** `en`/`pt-BR`, status anunciados, labels, teclado e viewport móvel.
- **Testes e gates:** Vitest, integração API real, browser contra wheel, lint, type-check, build e CI.
- **Critérios visuais/funcionais:** indicador inequívoco, explicação do limite da prova visível, nunca prometer mínimo em `not_proven`.
