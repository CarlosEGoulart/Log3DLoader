# Especificação 004 — Semântica LIFO por grupo de parada

## Rastreabilidade

- **Issue:** [#9](https://github.com/CarlosEGoulart/Log3DLoader/issues/9)
- **Estado:** Validada; modelo de dependências por pares de peças e plano aprovados explicitamente pelo usuário antes da Etapa 2. PR #10 mergeada com `Closes #9`; todos os critérios verificados localmente e pela CI remota (run 50068141482 verde em `a3230b8`).

## Objetivo

Interpretar `loading_order` como grupo de parada e entregar uma vertical slice de validação de dependências de descarga, API e interface bilíngue que exponha a ordem efetiva e ajude a corrigir conflitos. Não se trata de encontrar placements, executar o solver ou simular a retirada física pela porta.

## Contexto e dependências

- `002-editor-cargas-containers` (**Validada**, issue #3): `CargoItem.loading_order` é inteiro `>=1`, até `1_000_000` no contrato HTTP; editor, canonicalização e totais já existem.
- `003-validacao-fisica-composicao` (**Validada**, issue #5): `PieceRef`, placements explícitos e suportes; validação física independente de `loading_order`, com `200` para violations e `422` para entrada malformada. Um container, índice 1; peças não posicionadas continuam no rascunho.
- `docs/specs.md`: grupos maiores descarregam antes dos menores; distinguir ordem de entrega da ordem de carregamento; detectar dependências circulares; UI de grupo/ordem/avisos. O usuário confirmou que dependências podem ser declaradas separadamente dos suportes.

## Escopo da vertical slice

### Domínio

- Construir lista determinística de grupos de parada presentes e das peças/tipos de cada grupo, sem renumerar o valor informado.
- Avaliar tanto apoios quanto dependências de descarga declaradas separadamente entre peças contra a ordem decrescente dos grupos; detectar e explicar conflitos e ciclos, com referências e códigos estáveis.
- Manter o núcleo puro e reutilizável, sem acessar ERP, oracle ou heurísticas de rota física.

### API

- Expor a validação de descarga no contrato HTTP versionado, reutilizando os schemas de composição e placements e recebendo dependências separadas; retornar ordem efetiva, estado completo/parcial e violations estruturadas em inglês; `422` para shape/domínio inválido.
- Preservar as rotas e contratos da `002` e da `003`; documentar request, response e erros em OpenAPI.
- Endpoint dedicado `POST /api/v1/compositions/validate-unloading`, para não alterar a semântica de `POST /api/v1/compositions/validate-placements`.

### Frontend

- Reutilizar o editor de `Loading Order` existente, explicitar que se trata do grupo de parada, permitir declarar/editar dependências de descarga entre peças separadas dos suportes e mostrar sequência decrescente e avisos ligados a peças/grupos no workspace.
- Permitir corrigir o grupo sem perder os demais campos ou placements; resultado vindo da API real, com respostas obsoletas descartadas.
- Cobrir vazio, carregando, ordem válida, violations e falha HTTP/rede; `en`/`pt-BR`, teclado, foco/labels e mobile/desktop.

### Evidência e verificação

- Investigar controle LIFO e `stop_group` do oracle com REA, delimitando alvo, cenários, Evidence IDs e cobertura. **Observado no código-fonte local:** `loading_order` está no tipo, schema e formulário e não altera a validação física. **Observado no oracle:** checkbox `Enforce LIFO sequence`, legenda `Stop 1 at the door`, spinbutton `Stop #`; com dois itens sintéticos em grupos 1/2, `POST /api/pack` enviou `lifo_enabled=true` e ambos os `stop_group`, e a resposta HTTP 200 os preservou nos placements (`ev_18b7c1fbfe79940f42ad6cd2348d414df57010f49ca56de1d6ab3be7988075e3`, `ev_ee3bcf26ad0dcea77a13366a985241a6cc6559fcc5d71469938af501ac0a7088`, `ev_c0dea36ac0fa10c625bbff51fbe08027fa7b85e6b7e48f9b02fa918384d53f5f`). **Inferido:** a legenda sugere orientação geométrica do stop 1, sem provar ordem de descarga ou equivalência com o core. **Desconhecido:** semântica interna do LIFO/solver do oracle, empate, ciclos e dependências declaradas. Cobertura/limites em [`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md); a regra aprovada de grupos maiores primeiro continua sendo política própria do projeto.
- TDD de domínio, API e frontend, integração browser com API real e wheel instalada, regressão da `002`/`003`, lint, type-check, build, audit, governança e CI.

## Fora de escopo

- Solver e stuffing em `1..N` containers (`005`), prova de mínimo (`006`), rota pela porta, acessibilidade física ao corredor de descarga e simulação de ordem de carregamento.
- Persistência, planilha, 3D, PDF, regras de ERP/Millpar e alterações em `SCRIPTS_P2P`.

## Entradas e saídas

- **Entradas:** template de container, itens com quantidade e `loading_order`, placements opcionais com referências de suporte do contrato da `003` e lista de dependências de descarga declaradas separadamente.
- **Saídas:** grupos presentes em ordem decrescente, refs canônicas por grupo, estado da avaliação, violations determinísticas por dependência/grupo/peça e distinção explícita entre ordem de descarga e de carregamento.
- **Erros:** dados de forma/domínio inválidos continuam em `422`; conflitos de descarga avaliáveis são resultado recuperável `200`, sem sobrescrever ou disfarçar violations físicas da `003`.

## Regras confirmadas

- `Loading Order` representa grupo de parada, não posição nem sequência física de carregamento; grupos maiores descarregam antes dos menores (`docs/specs.md`).
- `loading_order >= 1`, `PieceRef`, suportes explícitos, unidades e formas de erro das specs dependentes permanecem válidos.
- O usuário confirmou que dependências também podem ser declaradas separadamente dos suportes; apoiada e suporte seguem `loading_order(apoiada) >= loading_order(suporte)`; empates são permitidos sem precedência implícita pelo grupo.
- Peças ainda sem placement não bloqueiam a apresentação dos grupos; a análise de dependências físicas deve ser identificada como **parcial**.
- O contrato usará endpoint dedicado `POST /api/v1/compositions/validate-unloading`, sem alterar a semântica do endpoint físico da `003`.
- Uma mesma spec entrega domínio, API, UI executável, integração real, testes das duas camadas e CI.

## Decisões técnicas aprovadas

- Grupos iguais partilham a mesma parada; desempate apenas determinístico de apresentação por `cargo_item_id` e `piece_index`, sem criar precedência entre peças pelo mesmo número de grupo. Uma dependência *explicitamente declarada* ainda impõe sua relação dentro do grupo.
- Representar cada dependência declarada como aresta `piece -> must_remain_until_piece_unloaded` por duas `PieceRef`; a peça na origem deve descarregar antes da peça-alvo. Cada suporte explícito cria a mesma relação (apoiada -> suporte); deduplicar arestas idênticas sem perder a distinção da origem para diagnóstico. A regra de grupos para qualquer aresta é `loading_order(origem) >= loading_order(alvo)`.
- Detectar ciclos no grafo de peças (inclusive no mesmo grupo) independentemente da geometria; projetar grupos no resultado sem inventar uma ordem entre peças de mesma parada. Diagnosticar referências inválidas/autorreferências e conflitos, sem alterar os códigos já devolvidos pela `003`.
- Quando houver placements ausentes, devolver grupos de **todas as peças declaradas** e avaliar dependências declaradas e suportes conhecidos; `coverage=partial` informa que faltam arestas físicas possíveis e não se afirma descarregabilidade completa. Composição vazia: ordem vazia, `coverage=complete` e resultado válido.
- Retornar `unloading_groups` ordenados, `coverage` (`complete`/`partial`), `valid` falso se parcial ou houver violation LIFO, e `violations` LIFO; a avaliação física completa continua autoritativa no endpoint da `003`. A UI diferencia parcial e conflito simultâneos.
- Não supor que estar à frente ou atrás no eixo X prove acesso pela porta.

## Decisões da entrevista — confirmadas

1. Dependências declaradas separadamente dos suportes, por pares de `PieceRef` (origem descarrega antes do alvo), não relações diretas entre grupos inteiros.
2. Apoiadas têm grupo `>=` ao do suporte; empates aceitos; ciclos são detectados entre peças por dependências explícitas/apoio, sem precedência automática entre peças do mesmo grupo.
3. Mostrar a ordem com análise parcial quando faltarem placements; `coverage=partial` e `valid=false` sem omitir conflitos conhecidos.
4. Endpoint dedicado de descarga; preservar o endpoint da validação física. Modelo e plano aprovados explicitamente pelo usuário antes de iniciar a Etapa 2.

## Critérios de aceite

- [x] Composição vazia devolve ordem vazia e estado documentado; grupos presentes são exibidos do maior para o menor, sem renumeração, com refs estáveis sob permutação do request.
- [x] Mesmo grupo não implica precedência pelo número; suportes e dependências declaradas entre peças seguem `origem >= alvo`; violações por grupo incompatível são localizáveis, estáveis e corrigíveis.
- [x] Referências explícitas desconhecidas/fora de faixa, autorreferências e ciclos (inclusive entre peças do mesmo grupo) produzem diagnósticos determinísticos; arestas de apoio da `003` não são confundidas com dependências de descarga declaradas.
- [x] Com placements ausentes, a resposta conserva grupos de todas as peças, avalia arestas conhecidas e informa `coverage=partial` e `valid=false` sem afirmar descarga factível; vazio produz ordem vazia e cobertura completa.
- [x] Nenhuma resposta promete percurso pela porta, solver ou uma ordem física de carregamento derivada da ordem de entrega.
- [x] `POST /api/v1/compositions/validate-unloading` aceita lista separada de dependências, retorna grupos/cobertura/violations com `200` para conflitos recuperáveis e `422` estruturado para entrada malformada; OpenAPI e rotas da `002`/`003` permanecem compatíveis.
- [x] O editor/workspace mostra e permite corrigir grupos e dependências separadas com a API real, em `en`/`pt-BR`, com estados acessíveis, teclado, mobile/desktop e respostas obsoletas descartadas.
- [x] Evidência REA de LIFO/`stop_group` separa observado, inferido e desconhecido, com IDs e limitações.
- [x] Testes backend/frontend/browser com wheel, lint, type-check, build, audit, validadores e CI remota passam; cada critério tem evidência individual antes de ser marcado.

## Plano de execução frontend

- **Jornada:** editar tipo e grupo, posicionar peças quando necessário, declarar relações de descarga por peças independentemente dos suportes, consultar ordem de descarga e avisos, corrigir grupo/dependência e revalidar.
- **Telas/estados:** editor atual e painel de ordem/violations; vazio, loading, válido, parcial, inválido e erro de rede.
- **Contrato:** `POST /api/v1/compositions/validate-unloading` recebe dependências e placements separados; frontend não infere precedência localmente e distingue `coverage=partial` de violations LIFO.
- **i18n e acessibilidade:** `en`/`pt-BR`, labels, foco por violation, texto alternativo/legível, teclado e viewport móvel.
- **Testes e gates:** Vitest, integração API real, browser contra wheel, lint, type-check, build e CI.
- **Critérios visuais/funcionais:** sequência de grupos identificável, refs e motivos acessíveis, sem alegar rota física de descarga.
