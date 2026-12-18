# Etapa 2 — investigação REA do fluxo Pack e tie-breaking do oracle

## Alvo, cenário e preservação

- **Alvo:** API pública `https://cargoloader.pl/api/pack` e página `https://cargoloader.pl/en/load-planner`, observadas por `capture_browser_scenario` do REA em Chrome temporário/headless com perfil isolado, sem autenticação e sem dados operacionais, complementadas por sondas HTTP diretas `POST /api/pack` executadas na sessão (marcadas como **observação direta**, sem Evidence ID REA).
- **Perguntas:** qual o contrato de request/response de `/api/pack`; como o oracle trata peça que não cabe (a imagem do usuário mostrava caixas fora do container); qual o comportamento com payload excedente; quão determinístico/reprodutível é o resultado; o que acontece quando falta espaço; e como a UI apresenta o resultado.
- **Preservação:** bundle REA exportado para `%LOCALAPPDATA%\Temp\opencode\log3dloader-spec005-rea-stage2.json` (2.011.026 bytes, 25 records), **fora do Git**. Não reproduzir no repositório payloads brutos, scripts do site, configurações/telemetria ou valores de credenciais/chaves capturados incidentalmente (o bundle contém configuração de telemetria do site; este relatório cita apenas fatos selecionados). Todos os cenários terminaram o processo Chrome próprio (`cleanup=terminated-owned-process`).

## Observado — browser (REA)

| Questão | Evidence IDs REA | Observação |
|---|---|---|
| Estrutura da página | `ev_6cd2de316f89496800d8aa9ddedcaa31dbe3a843bb8ae317137d67831cb7c477`; `ev_96838038087da3afade2cfe3ed8f213ca2c1e15dc974c277aa65b5cf3c204cdb` | A árvore de acessibilidade expõe preset de container (`370x175x190 cm / 1200 kg · Panel Van (L3H2)` selecionado), campos `Length/Width/Height/Payload` desabilitados no plano gratuito, botões `Cargo`, `Run packing` (dois: lateral e dock), checkbox `Enforce LIFO sequence` e `Try an example`. |
| Abas com nome duplicado | `ev_ec760fd63382e800256ac8453aec185281009577e0175728488575c41a4fdc47`; `ev_df1145264c51624d4f76f7fb2997a4469e1c1e63d83f37a0865ebaa9b54c63cc` | Clicar `Cargo` por role falhou em strict mode (dois botões com o mesmo nome); selector CSS `button.plan-tab` permitiu continuar. Não é falha do recurso de packing. |
| Cadastro e exemplo sintético | `ev_fbb77b8fe951f40854979aee8c493cc79140cc25642fac1b1d41aba48a2d98d6`; `ev_b6a55df88eb0c4335655409b409a342aa01aa41245a4693ef45a86bb1c69d999` | `Add item` cria `ITEM-1 100x80x60 cm 120 kg`. `Try an example` + `Run packing` enviou `POST /api/pack` com `container {length:370,width:175,height:190,max_payload:1200}` (cm/kg), `items[] {id,length,width,height,weight,stackable,count,stop_group}`, `lifo_enabled:false`, `include_diagnostics:true`, `palletization` e `language:"en"`; HTTP `200` com `placements[] {item_id, instance_id "<id>-<n>", placed, x,y,z, dx,dy,dz, weight, stackable, stop_group, rotation_deg}` e métricas `total_weight/total_volume/placed_count/total_cbm/total_ldm/floor_length_used`. |
| Empilhamento observado | `ev_b6a55df88eb0c4335655409b409a342aa01aa41245a4693ef45a86bb1c69d999` | `Box` (`stackable:true`) foi empilhado em `z=40` sobre outros boxes no piso; `Crate` (`stackable:false`) ficou no piso. O contrato expõe `stackable` por item e resultado por instância. |
| Apresentação do resultado | `ev_6b3925fe9f44a957c4808ea386488da7f716aabb1f3011160e6e782e7453a196` | Após o packing, a UI abriu dialog “Your load plan is ready” com oferta de conta gratuita; painel `Results` disponível; não se capturou a cena 3D (canvas). |

## Observado — sondas HTTP diretas (sem Evidence ID REA)

| Questão | Resultado |
|---|---|
| Determinismo da mesma request | Duas execuções idênticas de `POST /api/pack` retornaram resposta **byte a byte idêntica**. |
| Permutação da entrada | Reordenar `items` **altera a ordem dos placements na resposta** e permuta quais instâncias ocupam posições iguais (ex.: `A-1/A-2` trocam `y=0↔80`). O oracle **não é invariante sob permutação** — o Log3DLoader adota ordem canônica própria, decisão de projeto, sem equivalência com o oracle. |
| Peça maior que o container | Item `500x50x50` em container `370x175x190`: `placed:false`, `x,y,z = 0,0,0`, e `fit_report.unplaced[] {instance_id, item_id, code:"OVERSIZE_ITEM", oversize:[{dimension:"length", item_cm:500, limit_cm:370, excess_cm:130}]}` com `suggested_vehicle` (preset maior) e `needs_multiple_vehicles:false`. A resposta **não dá coordenadas fora do container**. |
| Payload excedente | Três itens `700 kg` em payload `1200 kg`: um `placed:true`, dois `placed:false` com `code:"OVERWEIGHT_TOTAL"` no `fit_report.unplaced`. |
| Falta de espaço | Seis itens `170x170x185`: dois alocados, quatro `placed:false` com `code:"NO_SPACE_LEFT"`. O oracle **não abriu múltiplos containers/veículos** nos cenários observados; `needs_multiple_vehicles` permaneceu `false` e a sugestão foi trocar de preset (`suggested_vehicle`). |

## Inferido — não é comportamento observado

- A imagem fornecida pelo usuário (caixas vermelhas fora do caminhão) é **compatível** com a UI do oracle renderizando items `placed:false` fora do veículo; o contrato da API, porém, marca `placed:false` sem coordenada externa. O “fora do container” é **decisão de apresentação do Log3DLoader** (placement com `container_index 0` + `piece_outside_container`), não equivalência observada com o oracle.
- Os códigos `OVERSIZE_ITEM`, `OVERWEIGHT_TOTAL` e `NO_SPACE_LEFT` são diagnósticos do oracle; o código `piece_outside_container` do core é política própria aprovada na spec 005.
- `suggested_vehicle` e `needs_multiple_vehicles` sugerem que o oracle orienta troca de veículo em vez de abrir containers adicionais; não se observou abertura de múltiplos containers, logo o comportamento multi-container do oracle permanece não verificado.

## Desconhecido e limites

- Algoritmo interno de placement, regra de desempate e eventual uso de first-fit-decreasing **não foram observados**; a resposta determinística para a mesma request não prova um algoritmo específico.
- A estratégia da UI para desenhar items não alocados fora do container (coordenadas do canvas) não foi capturada.
- `fit_report.constraint`, `visualization`, cache (`diagnostics.cache_hit` sempre `false` nas observações) e valores dos headers `x-packer-cargo-source`/`x-packer-client` não foram inspecionados.
- Captura de navegador temporário sem login e com janela limitada, em plano gratuito: não afirmar comportamento universal nem equivalência de versões. Sondas HTTP diretas usam o endpoint público sem autenticação, com cargas sintéticas.
- O bundle contém observações controladas, inclusive respostas não pertinentes ao escopo; este relatório cita somente fatos selecionados.
