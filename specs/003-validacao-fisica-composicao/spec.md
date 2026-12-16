# Especificação 003 — Validação física de uma composição

## Rastreabilidade

- **Issue:** [#5](https://github.com/CarlosEGoulart/Log3DLoader/issues/5)
- **Estado:** Validada — PR [#6](https://github.com/CarlosEGoulart/Log3DLoader/pull/6) mergeada; issue #5 fechada automaticamente.

## Objetivo

Entregar uma vertical slice que valida placements explícitos de cada peça física em um container, retorna diagnósticos determinísticos e permite inspecionar e corrigir a composição em um workspace web bilíngue. Esta spec verifica uma composição informada pelo usuário; não encontra automaticamente uma alocação.

## Contexto

A spec `002` entregou `CargoItem` com quantidade, seis orientações canônicas, `ContainerTemplate`, conversões exatas, composição inicial, FastAPI e editor de tipos de carga. Ainda não existem placements nem regras de factibilidade física. O roadmap `docs/specs.md` posiciona a validação física em `003`, LIFO em `004`, stuffing em `005`, prova do mínimo em `006`, planilha em `007`–`008`, 3D em `010` e edição geométrica completa em `011`.

`Loading Order` continua sendo o grupo bruto de parada; não determina coordenadas nem substitui o formulário de placements. Antes do solver, a validação da `003` examina apenas um container (`index=1`), informa peças sem posição e denuncia excesso. O produto passará a mostrar `2..N` containers gerados pelo stuffing na `005`; a `006` tratará prova de mínimo somente para casos pequenos.

## Dependências

- `002-editor-cargas-containers` — Validada, issue [#3](https://github.com/CarlosEGoulart/Log3DLoader/issues/3).

## Escopo

### Domínio

- Identificar cada peça física pela dupla `(cargo_item_id, piece_index)`, com índice de `1` até `CargoItem.quantity`.
- Representar um placement imutável no container `index=1`, com orientação canônica a verificar contra o tipo, origem X/Y/Z em mm inteiros e referências explícitas às peças que lhe dão apoio.
- Gerar violations estáveis para peça ausente, referência inexistente ou duplicada, orientação não permitida, origem fora dos limites, colisão volumétrica, payload por peça/total, apoio insuficiente, suporte incompatível, empilhamento proibido e ciclos de suporte.
- Retornar todas as violations independentes que possam ser avaliadas com segurança, em ordem determinística, sem solver ou mutação da composição de entrada.

### API

- Preservar `GET /api/v1/health`, `POST /api/v1/container-templates/validate` e `POST /api/v1/compositions/validate` da `002`.
- Adicionar `POST /api/v1/compositions/validate-placements`, recebendo o container e os tipos no contrato da `002` mais placements por peça.
- Devolver `200` com `valid`, totais, placements canonicalizados e violations de factibilidade; devolver `422` estruturado para payload malformado ou invariantes de tipo/domínio já rejeitadas pela API da `002`.
- Manter requests numéricos em cm/kg e mm inteiros para posições, responses decimais canônicas como strings, nomes/códigos/motivos da API em inglês e OpenAPI atualizado.

### Frontend

- Evoluir o editor da `002` para um workspace com lista das peças declaradas, formulário de orientação/origem/suportes por peça, estado explicitamente não alocado, e ação de validação física.
- Exibir totais e estado global, violations por peça/campo com ação para selecionar e corrigir a peça, e destaque de conflitos em tabela, planta 2D (X/Y) e elevação 2D (X/Z). Os esquemas não editam a geometria por arraste.
- Entregar estados de vazio, loading, sucesso, invalidade física e falha de rede; `en`/`pt-BR`, teclado, rótulos/announcements acessíveis e mobile sem rolagem horizontal.
- Integrar o workspace à API real, incluindo teste de browser contra wheel de produção, testes das duas camadas e CI.

### Evidência REA

- Investigar especificamente overrides, drag e erros de factibilidade do oracle com a skill REA antes de afirmar correspondências. Registrar Evidence IDs, alvo, cobertura e limitações como **observado**, **inferido** e **desconhecido**.
- **Observado em `002`:** o editor do oracle apresenta campos de carga e a ação de adicionar item (`ev_aa663974f09fd08db3505700fea3022135db526f7764d625f9828e654976df4f`, `ev_6b1f3daf6a1e8830322357c8f59e606b913470be23b8bcb2b13a5eab5acc9855`); isso não estabelece a semântica de validação física.
- **Inferido:** não se infere algoritmo nem política de apoio do oracle a partir da tela de cadastro.
- **Observado na Etapa 2:** em um caso sintético, o oracle retornou HTTP 200 e `OVERWEIGHT_ITEM` para uma peça de 2.000 kg em container de 1.200 kg; a UI exibiu o motivo e a peça não alocada (`ev_8fb2a9d0c967b8436e1f13ee15b8ec109a126731db6f0aa69a689a3817281741`, `ev_76f214912da61c1c2874ad74644c668b190900337d82978b30ff20e50790582f`).
- **Inferido:** a apresentação de diagnósticos por peça pode inspirar a UI, mas não prova correspondência de regras, contrato ou códigos.
- **Desconhecido após a Etapa 2:** overrides, drag no canvas, erros geométricos e semântica de suporte. Um clique no centro do canvas não selecionou a peça no cenário observado (`ev_c8389377d8bfb0c86d6f7cf9fa80395ebc2dbe926fc6c6ff17609f369be67110`); isso não demonstra ausência do recurso. Alvo, cobertura, comparação e limitações constam de [`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md). A política do core abaixo é própria, não uma promessa de compatibilidade.

## Fora de escopo

- Calcular posições, stuffing automático, abrir `2..N` containers ou prometer número mínimo de containers (`005`–`006`).
- Interpretar `Loading Order` como dependência LIFO (`004`).
- Importar/exportar `load-plan.xlsx` (`007`–`008`), persistir planos, gerar PDF, renderizar Three.js (`010`) ou permitir arraste/edição 3D completa (`011`).
- Definir margens, tolerâncias físicas, deformação, resistência estrutural, distribuição de peso, rotas de porta ou regras operacionais de ERP/Millpar.
- Alterar `SCRIPTS_P2P` ou depender do oracle em produção.

## Entradas

- Container template, tipos de carga, quantidade, orientações, pesos e controles de empilhamento definidos na `002`.
- Um placement opcional para cada peça `(cargo_item_id, piece_index)`; ausência significa peça não alocada e constitui violation. Cada placement informa `container_index=1`, orientação, origem `x_mm/y_mm/z_mm` e `supports` (lista de referências `(cargo_item_id, piece_index)`).
- Evidências REA novas somente quando realmente observadas; referências da `002` não comprovam comportamento geométrico.

## Saídas

- Modelos de domínio imutáveis para referência, placement, violation e resultado de validação, sem importar FastAPI/Pydantic.
- Endpoint versionado e OpenAPI com catálogo de códigos de violation e caminhos de campo estáveis.
- Workspace web com formulário por peça, tabela de violations e dois esquemas 2D acessíveis.
- Testes TDD de domínio, contrato HTTP, componentes, integração real e browser; CI e wheel atualizadas.

## Requisitos funcionais e políticas confirmadas

1. Expandir logicamente cada tipo em `quantity` referências estáveis `1..N`, sem clonar ou alterar `CargoItem`; referências de placement repetidas, fora da faixa ou desconhecidas produzem violations específicas. IDs de tipos de carga duplicados continuam sendo erro `422` conforme a `002`.
2. O input físico limita-se ao container `index=1`. Outro índice inteiro gera violation de container inexistente; índice malformado gera `422`. Placement ausente impede `valid=true`; a composição vazia é válida e tem totais zero.
3. A orientação do placement deve pertencer a `CargoItem.allowed_orientations`; extents X/Y/Z vêm exclusivamente da matriz de `Orientation` da `002`.
4. A origem é o piso/frente/esquerda. Cada eixo usa mm inteiro; coordenadas negativas ou `origin + extent > container.dimension` geram violation de bounds. Face exatamente no limite é válida.
5. Volumes fecham contato, mas não se sobrepõem: colisão exige interseção de comprimento **estritamente positivo** em X, Y e Z. Faces ou arestas apenas encostadas são permitidas.
6. Peso unitário acima de `max_payload_g` e soma do peso de **todas as peças declaradas** acima do payload geram códigos separados. Peças não alocadas também são reportadas, nunca descartadas do peso total.
7. Peças com `z_mm=0` apoiam-se no piso e não exigem referências; peças elevadas devem declarar suportes existentes, distintos, no mesmo container, com topo exatamente na base da peça e interseção positiva em X/Y.
8. O apoio elevado exige cobertura de 100% da projeção retangular da base pela **união** das áreas de contato dos suportes declarados; suportes adjacentes podem compor o apoio. A verificação usa coordenadas inteiras, sem tolerância/percentual implícito; um canto descoberto invalida.
9. Em cada aresta de suporte efetiva, a peça inferior deve permitir itens acima e a superior deve permitir itens abaixo. O piso não é uma peça e não depende desses controles.
10. O grafo das referências explícitas deve detectar ciclos, inclusive quando o contato físico também é inválido; referências duplicadas, self-support e ausentes são diagnosticadas sem interromper o processamento das demais peças.
11. A validação distingue erro de forma (`422`) de composição fisicamente inviável (`200` com `valid=false` e violations). `valid=true` exige cobertura completa de peças e nenhuma violation.
12. Violations têm `code`, `reason` em inglês, caminho `field`, referência de peça quando aplicável e outras peças envolvidas quando relevante. A ordem é canônica por peça, categoria e referência; não depende de hash, ordem de input ou locale.
13. O frontend não recalcula colisão, apoio ou payload; apresenta os diagnósticos da API e preserva os dados em edição após erro. Mudanças de rascunho invalidam resultados obsoletos e requisições concorrentes.
14. A interface apresenta lista, campos X/Y/Z em mm, orientação e suportes por peça, estados localizados e planta/elevação 2D com realce, sem antecipar cena 3D ou stuffing.
15. `Loading Order` permanece metadado do tipo; a planilha não é entrada desta spec.

## Regras confirmadas

- Um container (`index=1`) até a `005`; a quantidade mínima de containers não é calculada na `003`.
- Orientação e coordenadas por peça vêm do formulário manual; `Loading Order` não é coordenada.
- Apoio integral por piso ou união das faces superiores dos suportes explícitos, com controles de empilhamento independentes.
- Referências explícitas permitem diagnosticar ciclos; a geometria válida sozinha não produz ciclos devido à altura positiva.
- A UI inclui tabela, violations, planta e elevação 2D; importação de planilha permanece na `008`.
- API, domínio e códigos em inglês; UI `en`/`pt-BR`; core independente de ERP, oracle e processos Millpar.

## Propostas técnicas

- Definir `PieceRef`, `Placement`, `PhysicalViolation` e `PhysicalValidationResult` imutáveis e uma função de validação pura; agrupar por peça e usar índices para os pares de colisão.
- Para cobertura 100% com múltiplos suportes, particionar X pelas bordas dos retângulos de contato e verificar a união dos intervalos Y em cada faixa; não usar rasterização ou ponto flutuante.
- Representar os suportes no request por referências estruturadas; no formulário, permitir selecionar peças por identificadores acessíveis.
- Reaproveitar schemas/mappers da `002`, sem alterar sua semântica. Produzir violations recuperáveis com HTTP 200 e reservar 422 para shape/type inválidos.
- Proteger `Loading Order` e quantidade como metadados de cada peça, sem interpretação LIFO.

## Decisões pendentes

- Nenhuma política geométrica bloqueia o planejamento. As lacunas da investigação REA em overrides e drag não substituirão as políticas confirmadas sem nova aprovação.
- A Etapa 10 e os 17 critérios foram verificados; a [CI final](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49854762774) passou na SHA `692580e5d4548898e9e428ab6b7be341f2baa99a`. A PR #6 foi mergeada em `0dc6e4daf04c76666b1f9fc6c79f380972470bdc` e a issue #5 fechou automaticamente.

## Perguntas em aberto

- Com acesso e fluxo adequados, será possível observar overrides e drag futuramente? Permanecem desconhecidos nesta etapa; somente um erro de factibilidade por peso foi observado.

## Critérios de aceite

- [x] Cada peça declarada tem identidade determinística e no máximo um placement; ausências, referências inválidas e duplicatas têm violations específicas.
- [x] Orientações permitidas e as seis permutações dimensionais existentes são respeitadas na validação.
- [x] Bounds aceitam contato com o limite e rejeitam origem negativa ou peça excedente em qualquer eixo.
- [x] Colisão rejeita interseção volumétrica positiva e aceita contato em face/aresta.
- [x] Payload por peça e total de todas as peças declaradas são diagnosticados separadamente e sem perda de peso por peças não alocadas.
- [x] Apoio no piso é válido; apoio elevado exige referências compatíveis e cobertura integral por um ou vários suportes, rejeitando lacunas.
- [x] `allow_items_above` e `allow_items_below` bloqueiam somente os respectivos contatos diretos; não há simulação de resistência estrutural.
- [x] IDs de suporte ausentes/duplicados, autorreferência e ciclos produzem violations estáveis mesmo com contato impossível.
- [x] Composição vazia tem `valid=true`; composição com peça não alocada tem `valid=false` e diagnósticos por peça.
- [x] Ordem, códigos, campos, motivos ingleses e referências das violations são determinísticos independentemente da ordem do request.
- [x] O endpoint novo está documentado em OpenAPI, retorna `200` para invalidade física e `422` estruturado para dados malformados, sem regressão das rotas da `002`.
- [x] Requests usam cm/kg numéricos, mm inteiros e respostas decimais canônicas em string.
- [x] O workspace permite informar e corrigir placements por peça, apresenta tabela/violations e destaca conflitos na planta/elevação 2D em `en`/`pt-BR`.
- [x] Vazio, loading, sucesso, invalidade e falha de rede são distintos e acessíveis, com operação por teclado e layout móvel sem overflow.
- [x] O frontend consome a API real como autoridade, descarta resultados obsoletos e funciona no browser com a wheel instalada.
- [x] REA documenta evidências, IDs, cobertura e o que é observado, inferido e desconhecido sem atribuir políticas do core ao oracle.
- [x] Testes backend/frontend, integração, browser, lint, type-check, build, auditoria, wheel, validadores de governança e CI remota passam.

## Plano de execução frontend

- **Jornada do usuário:** abrir composição da `002`, expandir tipos em peças, informar posição/orientação/suportes, validar, selecionar violations e corrigir os dados.
- **Telas e componentes:** workspace integrado ao editor, tabela por peça, seletor de orientação e suportes, lista de violations e esquemas 2D de planta e elevação.
- **Estados de loading, vazio, sucesso e erro:** nenhuma peça; rascunho sem placements; validação em curso; resultado válido; violations; falha HTTP/rede, com respostas obsoletas ignoradas.
- **Contrato com a API:** `POST /api/v1/compositions/validate-placements`, respostas `200` com violations ou `422` de shape; decimais e campos como na `002`.
- **Internacionalização:** dicionários completos `en` e `pt-BR`, códigos técnicos estáveis em inglês e explicação localizada no workspace.
- **Acessibilidade e responsividade:** labels, foco, teclado, listagem textual alternativa aos esquemas SVG, indicação não dependente apenas de cor e mobile sem rolagem horizontal.
- **Testes frontend:** componente, contrato, estados, concorrência, integração com API real e browser móvel/desktop contra wheel.
- **Type-check, lint e build:** scripts npm não interativos, auditoria e CI com jobs backend/frontend/integração.
- **Critérios visuais e funcionais:** todas as peças e violations identificáveis; planta/elevação coerentes com extents devolvidos pela API; correção sem perder o rascunho.
