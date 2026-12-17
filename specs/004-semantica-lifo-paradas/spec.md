# Especificação 004 — Semântica LIFO por grupo de parada

## Rastreabilidade

- **Issue:** [#9](https://github.com/CarlosEGoulart/Log3DLoader/issues/9)
- **Estado:** Em refinamento; escopo detalhado e plano aguardam aprovação explícita.

## Objetivo

Interpretar `loading_order` como grupo de parada e entregar uma vertical slice de validação de dependências de descarga, API e interface bilíngue que exponha a ordem efetiva e ajude a corrigir conflitos. Não se trata de encontrar placements, executar o solver ou simular a retirada física pela porta.

## Contexto e dependências

- `002-editor-cargas-containers` (**Validada**, issue #3): `CargoItem.loading_order` é inteiro `>=1`, até `1_000_000` no contrato HTTP; editor, canonicalização e totais já existem.
- `003-validacao-fisica-composicao` (**Validada**, issue #5): `PieceRef`, placements explícitos e suportes; validação física independente de `loading_order`, com `200` para violations e `422` para entrada malformada. Um container, índice 1; peças não posicionadas continuam no rascunho.
- `docs/specs.md`: grupos maiores descarregam antes dos menores; distinguir ordem de entrega da ordem de carregamento; detectar dependências circulares; UI de grupo/ordem/avisos. A decisão de como modelar dependências além dos suportes está pendente.

## Escopo da vertical slice

### Domínio

- Construir lista determinística de grupos de parada presentes e das peças/tipos de cada grupo, sem renumerar o valor informado.
- Avaliar dependências entre peças/grupos contra a ordem decrescente dos grupos; detectar e explicar conflitos e ciclos de dependência, com referências e códigos estáveis.
- Manter o núcleo puro e reutilizável, sem acessar ERP, oracle ou heurísticas de rota física.

### API

- Expor a validação de descarga no contrato HTTP versionado, reutilizando os schemas de composição e placements e retornando ordem efetiva, estado e violations estruturadas em inglês; `422` para shape/domínio inválido.
- Preservar as rotas e contratos da `002` e da `003`; documentar request, response e erros em OpenAPI.
- **Proposta sujeita a aprovação:** endpoint dedicado `POST /api/v1/compositions/validate-unloading`, para não alterar a semântica de `POST /api/v1/compositions/validate-placements`.

### Frontend

- Reutilizar o editor de `Loading Order` existente, explicitar que se trata do grupo de parada, mostrar sequência decrescente de descarga e avisos ligados a peças/grupos no workspace.
- Permitir corrigir o grupo sem perder os demais campos ou placements; resultado vindo da API real, com respostas obsoletas descartadas.
- Cobrir vazio, carregando, ordem válida, violations e falha HTTP/rede; `en`/`pt-BR`, teclado, foco/labels e mobile/desktop.

### Evidência e verificação

- Investigar controle LIFO e `stop_group` do oracle com REA, delimitando o alvo, os cenários, Evidence IDs e cobertura. **Observado no código-fonte local:** `loading_order` está no tipo, schema e formulário e não altera a validação física. **Inferido:** dependências de apoio são candidatas a restringir a descarga. **Desconhecido:** semântica e API LIFO do oracle, inclusive `stop_group`; não atribuir políticas do core ao oracle sem evidência de runtime/artefato.
- TDD de domínio, API e frontend, integração browser com API real e wheel instalada, regressão da `002`/`003`, lint, type-check, build, audit, governança e CI.

## Fora de escopo

- Solver e stuffing em `1..N` containers (`005`), prova de mínimo (`006`), rota pela porta, acessibilidade física ao corredor de descarga e simulação de ordem de carregamento.
- Persistência, planilha, 3D, PDF, regras de ERP/Millpar e alterações em `SCRIPTS_P2P`.

## Entradas e saídas propostas

- **Entradas:** template de container, itens com quantidade e `loading_order`, placements opcionais com referências de suporte do contrato da `003`; outras dependências somente se aprovadas na entrevista.
- **Saídas:** grupos presentes em ordem decrescente, refs canônicas por grupo, estado da avaliação, violations determinísticas por dependência/grupo/peça e distinção explícita entre ordem de descarga e de carregamento.
- **Erros:** dados de forma/domínio inválidos continuam em `422`; conflitos de descarga avaliáveis são resultado recuperável `200`, sem sobrescrever ou disfarçar violations físicas da `003`.

## Regras confirmadas

- `Loading Order` representa grupo de parada, não posição nem sequência física de carregamento; grupos maiores descarregam antes dos menores (`docs/specs.md`).
- `loading_order >= 1`, `PieceRef`, suportes explícitos, unidades e formas de erro das specs dependentes permanecem válidos.
- Uma mesma spec entrega domínio, API, UI executável, integração real, testes das duas camadas e CI.

## Propostas técnicas sujeitas a aprovação

- Grupos iguais partilham a mesma parada; desempate apenas determinístico de apresentação por `cargo_item_id` e `piece_index`, sem criar precedência entre peças do mesmo grupo.
- Se uma peça depende do apoio de outra, a primeira deve poder ser retirada antes da segunda: grupo da peça apoiada maior ou igual ao do suporte. Não supor que estar à frente ou atrás no eixo X prove acesso pela porta.
- Um grafo de dependências explícitas de peças suporta diagnóstico de ciclos mesmo que a geometria seja inválida; não duplicar os códigos de ciclo da `003`.
- Quando houver placements ausentes, devolver ordem dos grupos declarados com sinalização de avaliação parcial das dependências físicas, sem alegar que todo o plano é descarregável.

## Decisões pendentes — entrevista guiada

1. As dependências LIFO vêm **somente de suportes explícitos** ou existe declaração adicional de precedência entre peças/grupos? Esta escolha determina modelo, request e detecção de ciclos não geométricos.
2. Confirmar regra de apoio entre grupos (apoiada `>=` suporte) e empates sem precedência, inclusive o significado de “ciclo entre grupos”.
3. Com peças não posicionadas, a API/UI exibe ordem e cobertura parcial, ou exige todos os placements antes de informar resultado?
4. Confirmar endpoint dedicado versus expansão aditiva da resposta da validação física; evitar regressão do contrato existente.

## Critérios de aceite propostos (a confirmar)

- [ ] Composição vazia devolve ordem vazia e estado documentado; grupos presentes são exibidos do maior para o menor, sem renumeração, com refs estáveis sob permutação do request.
- [ ] Mesmo grupo não implica precedência; dependências entre grupos com ordem incompatível geram violations localizáveis e determinísticas.
- [ ] Dependências circulares produzem diagnóstico com peças/grupos envolvidos sem depender da ordem da entrada; regras para arestas e cobertura parcial são refinadas antes do RED.
- [ ] Nenhuma resposta promete percurso pela porta, solver ou uma ordem física de carregamento derivada da ordem de entrega.
- [ ] O contrato HTTP versionado retorna `200` para conflitos recuperáveis e `422` estruturado para entrada malformada; OpenAPI e rotas da `002`/`003` permanecem compatíveis.
- [ ] O editor/workspace mostra, permite corrigir e valida os grupos com a API real, em `en`/`pt-BR`, com estados acessíveis, teclado, mobile/desktop e respostas obsoletas descartadas.
- [ ] Evidência REA de LIFO/`stop_group` separa observado, inferido e desconhecido, com IDs e limitações.
- [ ] Testes backend/frontend/browser com wheel, lint, type-check, build, audit, validadores e CI remota passam; cada critério tem evidência individual antes de ser marcado.

## Plano de execução frontend

- **Jornada:** editar tipo e grupo, posicionar peças, consultar ordem de descarga e warnings, corrigir grupo/dependência e revalidar.
- **Telas/estados:** editor atual e painel de ordem/violations; vazio, loading, válido, parcial, inválido e erro de rede.
- **Contrato:** frontend não infere precedência localmente; usa resposta versionada da API.
- **i18n e acessibilidade:** `en`/`pt-BR`, labels, foco por violation, texto alternativo/legível, teclado e viewport móvel.
- **Testes e gates:** Vitest, integração API real, browser contra wheel, lint, type-check, build e CI.
- **Critérios visuais/funcionais:** sequência de grupos identificável, refs e motivos acessíveis, sem alegar rota física de descarga.
