# Especificação 005 — Solver alocador inicial determinístico

## Rastreabilidade

- **Issue:** [#11](https://github.com/CarlosEGoulart/Log3DLoader/issues/11)
- **Estado:** Em refinamento; entrevista guiada iniciada após aprovação do usuário para materializar issue, spec e plano.

## Objetivo

Distribuir todas as peças declaradas em `1..N` containers idênticos de forma determinística e factível, preservando conservação de peças e peso, com desempate canônico e indicação explícita quando o número mínimo de containers não foi provado. O resultado deve ser reproduzível para a mesma entrada normalizada e servirá de base para as specs posteriores de prova do mínimo, ajuste manual e PDF.

## Contexto e dependências

- `002-editor-cargas-containers` (**Validada**, issue #3): `CargoItem` com `loading_order` inteiro `>=1`, canonicalização, totais e editor.
- `003-validacao-fisica-composicao` (**Validada**, issue #5): regras físicas autoritativas (limites, colisão, apoio, payload, empilhamento e ciclos) reaproveitadas pelo solver como política de factibilidade.
- `004-semantica-lifo-paradas` (**Validada**, issue #9): grupos de parada e dependências de descarga; o solver não inventa ordem física de carregamento nem rota pela porta.
- `docs/specs.md`: o solver abre outro container quando o atual não comportar a peça, preserva conservação, produz resultado reproduzível, usa ordem canônica nos empates e informa explicitamente quando o mínimo não foi provado. **Foco REA obrigatório:** fluxo Pack, `/api/pack` e tie-breaking observável.

## Escopo da vertical slice

### Domínio

- Solver determinístico que aloca todas as peças declaradas em containers idênticos, reutilizando as regras físicas da `003` como verificação de factibilidade.
- Política explícita de escolha e abertura de container, ordem canônica de iteração (item, container, posição, orientação) e desempate determinístico testável.
- Conservação de peças e peso; resposta informa por container as peças alocadas, posições, orientações e ocupação.
- Núcleo puro e reutilizável, sem ERP, oracle ou heurísticas de rota física.

### API

- Rota versionada dedicada para o solver, com request da composição validada e response estruturada por container, ocupação, peso e status de optimalidade não provada.
- OpenAPI documentado; `422` estruturado para composição malformada; rotas das `002`/`003`/`004` preservadas.

### Frontend

- Ação **Run packing** no planejador: botão com estados de loading, vazio, sucesso e erro; resumo por container com contagem de peças, peso e ocupação; avisos do solver.
- Integração com o workspace físico existente para inspecionar o resultado; bilíngue `en`/`pt-BR`, teclado, foco/labels e mobile/desktop.

### Evidência e verificação

- Investigar o fluxo Pack, `/api/pack` e tie-breaking observável do oracle com REA, delimitando alvo, cenários, Evidence IDs e cobertura, distinguindo observado, inferido e desconhecido. A política de desempate do Log3DLoader é decisão própria do projeto, não equivalência com o oracle.
- TDD de domínio, API e frontend, integração browser com API real e wheel instalada, regressão da `002`/`003`/`004`, lint, type-check, build, audit, governança e CI.

## Fora de escopo

- Prova exata do mínimo (`006`), edição manual completa (`011`), visualização 3D (`010`), persistência (`009`), planilha (`007`/`008`), PDF (`012`) e regras de ERP/Millpar.
- Alterações em `SCRIPTS_P2P` e integrações externas.

## Entradas e saídas

- **Entradas:** template de container, itens com quantidade e atributos físicos validados pela `002`; opcionalmente dependências e grupos da `004` como contexto, sem alterar a factibilidade física.
- **Saídas:** distribuição por container (índice, peças com posição/orientação, peso e ocupação), contagem total de containers usados e status explícito de optimalidade não provada.
- **Erros:** composição malformada em `422` estruturado; composição infactível para o solver tem comportamento documentado na entrevista (não alocar e reportar, sem perda silenciosa).

## Regras confirmadas

- Resultado reproduzível para a mesma entrada normalizada, com testes de permutação/regressão.
- Nenhuma peça perdida, duplicada ou alocada acima do payload; containers respeitam a validação física da `003`.
- Óptimo não provado é informado explicitamente; o solver nunca promete mínimo.
- Uma mesma spec entrega domínio, API, UI executável, integração real, testes das duas camadas e CI.

## Decisões da entrevista — confirmadas

_(a preencher durante a entrevista guiada)_

## Perguntas em aberto

- Algoritmo e limites de escala do solver inicial (heurística determinística vs. busca exata) e orçamento de tempo por container.
- Comportamento quando a composição é infactível para a heurística: alocar parcialmente com diagnóstico ou recusar com erro de domínio?
- Como o resultado do packing se apresenta no workspace físico da `003` (substituir placements do rascunho ou manter separado)?

## Critérios de aceite

- [ ] Mesma entrada normalizada produz exatamente a mesma distribuição de peças, posições e orientação, com testes de reproduzibilidade.
- [ ] Todas as peças declaradas são alocadas sem perda, duplicação ou excedente de peso por container.
- [ ] Cada container respeita limites, payload, colisão e políticas de empilhamento da validação física da `003`.
- [ ] Quando o mínimo não é demonstrado, o resultado informa explicitamente que a optimalidade não foi provada, sem promessa de mínimo.
- [ ] A API expõe o solver em rota versionada com contrato documentado em OpenAPI, sem alterar as rotas das specs anteriores.
- [ ] O frontend oferece a ação Run packing com estados de loading, vazio, sucesso e erro, resumo por container e i18n en/pt-BR acessível.
- [ ] Testes de domínio, API, browser com wheel instalada, lint, type-check, build, audit e CI passam sem regressão das specs 002–004.
- [ ] Evidência REA do fluxo Pack/`/api/pack` separa observado, inferido e desconhecido, com IDs e limitações.

## Plano de execução frontend

- **Jornada:** cadastrar/validar a composição, executar Run packing, revisar resumo por container, inspecionar placements no workspace físico e corrigir a carga quando infactível.
- **Telas/estados:** ação e resumo no planejador; vazio, carregando, sucesso, infactibilidade e erro de rede.
- **Contrato:** rota dedicada do solver; frontend não recalcula alocação localmente e exibe ocupação/peso da API.
- **i18n e acessibilidade:** `en`/`pt-BR`, labels, status anunciados, teclado e viewport móvel.
- **Testes e gates:** Vitest, integração API real, browser contra wheel, lint, type-check, build e CI.
- **Critérios visuais/funcionais:** resumo por container inequívoco, avisos de optimalidade não provada visíveis, sem alegar mínimo ou rota física.
