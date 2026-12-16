# Etapa 2 — investigação REA do oracle

## Alvo e método

- **Alvo:** página pública `https://cargoloader.pl/en/load-planner`, observada em Chrome isolado por `capture_browser_scenario` do REA; somente o item sintético `ITEM-1` foi inserido. O navegador temporário foi encerrado ao fim de cada cenário.
- **Recorte:** overrides/drag e apresentação de erros de factibilidade. Foram capturados estados de acessibilidade, DOM e, em um cenário, o corpo da resposta de `/api/pack`. Sem autenticação, dados operacionais, extração de algoritmo ou ensaio de colisão/apoio.
- **Preservação:** bundle REA exportado para `%LOCALAPPDATA%\Temp\opencode\log3dloader-spec003-rea-stage2.json`, fora do Git (12 records). O presente relatório registra apenas IDs, fatos selecionados e limites.

## Observado — cobertura do cenário controlado

| Questão | Evidence IDs REA | Resultado observado |
|---|---|---|
| Baseline e cadastro | `ev_21cc3ed5d8c6a6015b0d74fe35c0b34cd2deed79910a1b1e8f845d046e7c1b4c`, `ev_da2e5b6dd8b4f55a2cf9a048f8752a94e773e29c4842e772250ed04e672cdc63` | Página pública com preset 370×175×190 cm / 1.200 kg, `Run packing` e `Add item`. A ação adicionou `ITEM-1`, 100×80×60 cm, 120 kg, quantidade 1. |
| Packing factível | `ev_5a1c8be5bc9ba4101e5404e8ae4fb9382903509ecf82d524208552267fcf502d`, `ev_90820b531a2a72facd59c5c4c1b593e2cdb2ca75cb281467375c104596aeccc4` | Com o item padrão, `/api/pack` respondeu HTTP 200, a UI informou sucesso e `Placed: 1 / 1`; Results exibiu `Cache: miss`. Isso não prova a política de apoio/colisão. |
| Erro por peso | `ev_8fb2a9d0c967b8436e1f13ee15b8ec109a126731db6f0aa69a689a3817281741`, `ev_76f214912da61c1c2874ad74644c668b190900337d82978b30ff20e50790582f` | Ao editar `Kg` para 2.000 e executar packing, a UI apresentou `Payload exceeded by 800 kg`, `Items that didn't fit: 1`, motivo `a piece is heavier than the payload` e modal com o item. A resposta capturada de `/api/pack` foi HTTP 200 com `placed=false`, `fit_report.unplaced[0].code=OVERWEIGHT_ITEM`, `cargo_weight_kg=2000`, `placed_weight_kg=0` e `payload_kg=1200`. A atribuição do corpo à transação original é limitada pela API Playwright, conforme REA. |
| Viewer e tentativa de seleção | `ev_0ec063c4db328cf47ecb32df080499a7fe469eb27dad197d6ac98ec1b4bdf508`, `ev_c8389377d8bfb0c86d6f7cf9fa80395ebc2dbe926fc6c6ff17609f369be67110` | Após packing, o DOM continha um `canvas`; um clique no centro do canvas não alterou `Selected: None` na captura de acessibilidade. Isso **não prova** ausência de seleção/drag/overrides em outros estados ou coordenadas. |

## Inferido — não são fatos estabelecidos do oracle

- `fit_report` pode inspirar a apresentação de diagnósticos por peça, mas a amostra é de **packing automático**, não de validação de placements arbitrários.
- O canvas sugere uma interface renderizada fora do DOM textual; não se deduz mecânica de arraste, regras de encaixe ou persistência de overrides.
- A política própria da `003` (um container, bounds/colisão, apoio integral declarado, grafo de suportes e violations determinísticas) **não foi verificada no oracle**.

## Desconhecido e limitações

- **Overrides:** criação, persistência, reparo, rejeição e formato não observados.
- **Drag:** mecanismo, hit-testing, feedback e destino ocupado permanecem desconhecidos; os cenários disponíveis usaram click/fill/press, não arraste no canvas.
- **Outros erros:** nenhum cenário executado demonstra códigos de bounds, colisão, apoio, empilhamento ou ciclos.
- **Cobertura parcial:** convidado público, um preset, um item sintético por cenário; o serviço externo pode mudar. O REA executou somente os passos declarados; a captura de rede pode omitir respostas pendentes ou corpos indisponíveis. DOM não observa execução de drag e observação de runtime não revela algoritmo interno.

## Comparação com o core da `003`

| Tema | Oracle observado | Decisão própria da `003` |
|---|---|---|
| Peso | Um item acima do payload ficou não alocado e o motivo foi exibido (`ev_8fb2a9d0c967b8436e1f13ee15b8ec109a126731db6f0aa69a689a3817281741`, `ev_76f214912da61c1c2874ad74644c668b190900337d82978b30ff20e50790582f`). | Verificar peso unitário e total de **todas as peças declaradas**, ainda que não alocadas; violations próprias, sem alegar equivalência de códigos. |
| Posições e suporte | Packing do item padrão resultou em `Placed: 1 / 1`, sem placements manuais ou suporte observados (`ev_5a1c8be5bc9ba4101e5404e8ae4fb9382903509ecf82d524208552267fcf502d`). | Usuário informa placements por peça; validar bounds, colisão, apoio integral e referências explícitas, sem inferir política do oracle. |
| Edição/drag | Canvas observado; o clique central não selecionou o item na captura (`ev_0ec063c4db328cf47ecb32df080499a7fe469eb27dad197d6ac98ec1b4bdf508`, `ev_c8389377d8bfb0c86d6f7cf9fa80395ebc2dbe926fc6c6ff17609f369be67110`). | Formulário/tabela e esquemas 2D, sem drag nesta spec; edição 3D fica para `011`. |

**Resultado:** erro por peso parcialmente caracterizado; overrides e drag não resolvidos. A investigação estabelece limites de comparação, não compatibilidade.
