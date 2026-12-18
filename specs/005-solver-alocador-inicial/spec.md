# Especificação 005 — Solver alocador inicial determinístico

## Rastreabilidade

- **Issue:** [#11](https://github.com/CarlosEGoulart/Log3DLoader/issues/11)
- **Estado:** Validada; solver first-fit decrescente por volume com plano aprovado explicitamente pelo usuário antes da Etapa 2. PR #12 com `Closes #11`; todos os critérios verificados localmente e pela CI remota (run 50307765093 verde em `52b685c`).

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

- Investigar o fluxo Pack, `/api/pack` e tie-breaking observável do oracle com REA, delimitando alvo, cenários, Evidence IDs e cobertura, distinguindo observado, inferido e desconhecido. A política de desempate do Log3DLoader é decisão própria do projeto, não equivalência com o oracle. **Executada na Etapa 2** ([`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md)): o oracle marca peças que não cabem com `placed:false` e diagnósticos estáveis (`OVERSIZE_ITEM`, `OVERWEIGHT_TOTAL`, `NO_SPACE_LEFT`) com `suggested_vehicle`, sem coordenada externa na API — o placement fora do container com destaque é decisão própria do Log3DLoader. O resultado do oracle é determinístico para a mesma request, mas **não** invariante sob permutação da entrada; o core adota ordem canônica própria.
- TDD de domínio, API e frontend, integração browser com API real e wheel instalada, regressão da `002`/`003`/`004`, lint, type-check, build, audit, governança e CI.

## Fora de escopo

- Prova exata do mínimo (`006`), edição manual completa (`011`), visualização 3D (`010`), persistência (`009`), planilha (`007`/`008`), PDF (`012`) e regras de ERP/Millpar.
- Alterações em `SCRIPTS_P2P` e integrações externas.

## Entradas e saídas

- **Entradas:** template de container, itens com quantidade e atributos físicos validados pela `002`; opcionalmente dependências e grupos da `004` como contexto, sem alterar a factibilidade física.
- **Saídas:** distribuição por container (índice, peças com posição/orientação, peso e ocupação), contagem total de containers usados, peças alocadas fora do container com destaque, e status explícito de optimalidade não provada.
- **Erros:** composição malformada em `422` estruturado; composição infactível para o solver aloca as peças excedentes fora do container com diagnóstico explícito, sem perda silenciosa (comportamento do oracle confirmado na entrevista).

## Regras confirmadas

- Resultado reproduzível para a mesma entrada normalizada, com testes de permutação/regressão.
- Nenhuma peça perdida, duplicada ou alocada acima do payload; containers respeitam a validação física da `003`.
- Óptimo não provado é informado explicitamente; o solver nunca promete mínimo.
- Uma mesma spec entrega domínio, API, UI executável, integração real, testes das duas camadas e CI.

## Decisões da entrevista — confirmadas

1. **Algoritmo:** first-fit decrescente por volume (maior peça primeiro no container com espaço), com ordem canônica de item, container, posição e orientação nos empates. Edição manual do resultado é capacidade de spec futura; nesta spec o resultado do solver é somente leitura no workspace.
2. **Infactibilidade (comportamento do oracle, observado pelo usuário em `https://cargoloader.pl/`):** caixas que não cabem em nenhum container são alocadas **fora do container** (apoio no chão, ao lado, destacadas visualmente), sem perda silenciosa nem recusa global da composição. A posição externa é determinística e a resposta marca explicitamente as peças fora do container. A verificação da Etapa 2 ([`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md)) observou que a API do oracle marca essas peças com `placed:false` e código de diagnóstico (`OVERSIZE_ITEM`, `OVERWEIGHT_TOTAL`, `NO_SPACE_LEFT`) sem coordenada externa; o placement fora com destaque visual permanece decisão própria do Log3DLoader, inspirada no comportamento observado na UI.
3. **Integração:** o resultado do Run packing **preenche os placements do rascunho no `PhysicalWorkspace`** existente, reaproveitando inspeção, seleção e correção; peças fora do container ficam destacadas como no oracle.
4. **Orientação/empilhamento:** o solver usa todas as orientações permitidas de cada peça e empilha respeitando `allow_items_above`/`allow_items_below`, reaproveitando as regras físicas da `003` como política de factibilidade.
5. **Marcação do excedente:** placements fora do container usam `container_index` `0` com flag explícita e código estável `piece_outside_container`; o workspace destaca essas peças (apoio no chão, cor distinta), sem misturá-las às peças internas nos totais de ocupação.
6. **Múltiplos containers:** o `PhysicalWorkspace` ganha seletor por container exibindo um container por vez com esquemas 2D; o solver abre containers conforme necessário (`1..N` idênticos).

## Perguntas em aberto

_(nenhuma; decisões desta rodada registradas acima antes da aprovação final do plano)_

## Critérios de aceite

- [x] Mesma entrada normalizada produz exatamente a mesma distribuição de peças, posições e orientação, com testes de reproduzibilidade.
- [x] Todas as peças declaradas recebem posição sem perda nem duplicação; as que não couberem em nenhum container ficam fora, destacadas e sem exceder o payload de nenhum container.
- [x] Cada peça dentro de um container respeita limites, payload, colisão e políticas de empilhamento da validação física da `003`, usando as orientações permitidas da peça.
- [x] Peças fora do container são marcadas com `container_index` `0`/flag e código estável `piece_outside_container`, destacadas no workspace e excluídas da ocupação dos containers.
- [x] Quando o mínimo não é demonstrado, o resultado informa explicitamente que a optimalidade não foi provada, sem promessa de mínimo.
- [x] A API expõe o solver em rota versionada com contrato documentado em OpenAPI, sem alterar as rotas das specs anteriores.
- [x] O frontend oferece a ação Run packing com estados de loading, vazio, sucesso e erro, resumo por container e i18n en/pt-BR acessível.
- [x] Testes de domínio, API, browser com wheel instalada, lint, type-check, build, audit e CI passam sem regressão das specs 002–004.
- [x] Evidência REA do fluxo Pack/`/api/pack` separa observado, inferido e desconhecido, com IDs e limitações.

## Plano de execução frontend

- **Jornada:** cadastrar/validar a composição, executar Run packing, revisar resumo por container, inspecionar placements no workspace físico (que passa a exibir o resultado do solver) e corrigir a carga quando infactível.
- **Telas/estados:** ação e resumo no planejador; vazio, carregando, sucesso, peças fora do container e erro de rede; workspace físico com seletor de container quando `N > 1`.
- **Contrato:** rota dedicada do solver; frontend não recalcula alocação localmente e exibe ocupação/peso da API.
- **i18n e acessibilidade:** `en`/`pt-BR`, labels, status anunciados, teclado e viewport móvel.
- **Testes e gates:** Vitest, integração API real, browser contra wheel, lint, type-check, build e CI.
- **Critérios visuais/funcionais:** resumo por container inequívoco, avisos de optimalidade não provada visíveis, sem alegar mínimo ou rota física.
