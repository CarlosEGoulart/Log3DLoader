# Etapa 2 — investigação REA dos limites e do status de optimalidade do oracle

## Alvo, cenário e preservação

- **Alvo:** artefato shipped do oracle `https://cargoloader.pl` — bundle JavaScript público `https://cargoloader.pl/assets/index-C37qh9z8.js` (2 552 707 bytes, HTTP 200) e páginas HTML `https://cargoloader.pl/en/load-planner` e `https://cargoloader.pl/api/*` (a última devolve o HTML da SPA, não um OpenAPI JSON).
- **Método:** inspeção estática do bundle (extração de literais e trechos de código) e das páginas, por requisições HTTP diretas nesta sessão. **Não foi executado browser controlado nem REA MCP** nesta etapa: o artefato é um bundle público servido por requisição comum, então a leitura estática é suficiente e não exige preparação REA. As observações abaixo são **análise estática de artefato shipped**; nenhuma afirmação de execução em runtime é feita aqui (a observação dinâmica de `/api/pack` foi registrada na Etapa 2 da spec 005 e não se repete).
- **Preservação:** nenhum dado operacional, credencial ou payload sensível é reproduzido; citações limitam-se a literais de UI e contratos públicos. Não há bundle REA a exportar nesta etapa.

## Observado — análise estática do bundle (fatos extraídos)

| Questão | Trecho / literal observado | Leitura |
|---|---|---|
| Limite de tempo do solver | `{field:"max_time_s",type:"float",required:!1,desc:..."Max solver time in seconds (default: 5.0, max: 10)"}` e `"max_time_s": 5.0` no exemplo de request | O oracle expõe `max_time_s` no `/api/pack`, **default 5.0 s, máximo 10 s**. É o limite de tempo declarados do solver. |
| Limite de tempo documentado | "...`max_time_s` is capped at 10 seconds. When a limit is exceeded, the API returns HTTP 429 with `Retry-After`..." | Confirma teto de 10 s e que estouro de limite de requisição devolve 429 + `Retry-After`. |
| Contagem de candidatos / execuções exatas | `lv(t,["candidate_count","candidateCount","candidate_total"])`, `lv(t,["exact_candidate_count","exactCandidateCount","exact_candidates"])`, `t.candidates.filter(u=>u.exact_run===!0||u.exactRun===!0||typeof u.exact_placed_count=="number"||typeof u.exactPlacedCount=="number")` | O contrato de diagnóstico do oracle distingue **candidates** (veículos candidatos) de **exact runs** (execuções exatas), com `exact_run`/`exact_placed_count` por candidato. |
| Rótulos de diagnóstico na UI | `diagnostics.candidates:"Candidates: {count}"`, `diagnostics.exactCandidates:"Exact runs: {count}"`, `diagnostics.cacheHit/cacheMiss`, `diagnostics.totalTime/autoSelectTime/finalSolveTime` | A UI mostra "Candidates", "Exact runs", "Cache: hit/miss" e tempos; **não mostra `proven`/`not_proven` nem "mínimo comprovado"**. |
| Objetivo de otimização (projeto) | `project.optimizeFor:"Optimize for"`, `project.optimizeSpace:"Space (fewer vehicles)"`, `project.optimizePrice:"Price (lower cost)"`, `optimization_target==="price"?"price":"space"`, `POST /api/project-plan` | O modo "menos veículos" existe no escopo **Multi-Vehicle Project Planning** (`/api/project-plan`), não no `/api/pack` de um único container. |
| Multi-veículo | "The core endpoint for 3D bin-packing optimization." (`/api/pack`); "Multi-Vehicle Project Planning ... Response returns `loads[]` showing which items go into which vehicle" | `/api/pack` é descrito como otimização de posicionamento; a distribuição multi-veículo fica em `/api/project-plan` com `loads[]`. |
| Auto-seleção de veículo | `vehicle:ts?"automatic":null`, `lock.feature.automaticVehicle:"Automatic vehicle selection"`, `pack.stageMessage.autoSelect:"Searching for the best vehicle..."` | Há modo `vehicle:"automatic"` e estágio "Searching for the best vehicle"; não há promessa de mínimo ótimo. |
| Multi-container não observado | (herdado da Etapa 2 da 005) `needs_multiple_vehicles:false`, `suggested_vehicle`, `NO_SPACE_LEFT` | Em nenhum cenário observado o oracle abriu múltiplos containers; a sugestão é trocar de preset. |

## Inferido — não é comportamento observado

- O par `max_time_s` (default 5, máx 10) + contagem de `candidates`/`exact runs` indica que o oracle **delimita a busca por tempo de parede e conta execuções exatas**, mas **não expõe um veredicto de optimalidade** (`proven`/`not_proven`) nem garante mínimo. A política de prova do Log3DLoader (budget determinístico de configurações, `proven` só com mínimo demonstrado) é **decisão própria**, não equivalência com o oracle.
- A presença de `exact_run`/`exact_placed_count` por candidato sugere que o oracle executa resolução exata para alguns candidatos de veículo, mas **não** que prove o número mínimo de containers; a prova de mínimo permanece não observada.
- "Space (fewer vehicles)" é objetivo do planejador de projeto multi-veículo; **não** se deve inferir que `/api/pack` minimiza containers.

## Desconhecido e limites

- O algoritmo interno de placement, a regra de desempate e o critério que escolhe quais candidatos recebem `exact_run` **não foram observados**; a contagem de `exact runs` não prova um algoritmo específico nem optimalidade.
- Não foi observado se `max_time_s` afeta a qualidade do resultado ou apenas o corte temporal; a resposta determinística para a mesma request (005) não prova algoritmo.
- Este relatório é **análise estática** de artefato shipped; **não afirma execução**. A observação dinâmica de `/api/pack` (determinismo, permutação, oversized/overweight/no-space) está no relatório da Etapa 2 da spec 005 e não se repete aqui.
- Bundle é artefato minificado de produção; literais podem mudar entre versões. Não afirmar comportamento universal nem equivalência de versões.

## Implicação para a spec 006

Na versão inspecionada estaticamente na Etapa 2, **não foi encontrado** um veredicto de optimalidade nem prova do mínimo de containers; foram encontrados textos sobre limite de tempo (`max_time_s` ≤ 10 s) e contagem de candidatos/execuções exatas como diagnóstico. Isso não prova a ausência do veredicto em todas as versões ou respostas. A spec 006 mantém a política própria aprovada na entrevista — budget determinístico de configurações exploradas como critério autoritativo de `proven`/`not_proven` — sem procurar equivalência com o oracle.

## Revisão na Etapa 10 — limite da evidência

- **Observado:** novo download do mesmo URL para a pasta temporária fora do Git retornou **2 557 567 bytes**; não é o mesmo tamanho (2 552 707 bytes) do bundle inspecionado na Etapa 2. O arquivo local foi aberto pelo REA com SHA-256 `59b68e690115034b7cebcfbdf433beae70df9e674a7134ceb35383e11ee6a71c`.
- **REA:** análise estática do arquivo local no diretório isolado gerou `ev_93fd07d92363bfb0c784664d7e67455e63f8c7d2d00409f5504a43da9ec0be23` (resumo de `ev_9d30cd82e91abfa4aaf384fcca99c3282e09eb57e5783cfb1be38c8cb7de8d46`). **Cobertura parcial:** 0 arquivos JS analisados, 1 pulado por esgotamento de heap; uma segunda tentativa com maior limite expirou (`ev_0502f49d325f256e5d2bf1b63c920f83bad89c39a197d5967ecfa02adcd8d013`, evidência parcial). Nenhum desses IDs comprova os literais da tabela acima. A ferramenta `search_strings` não atende artefatos JavaScript abertos por `open_binary` neste provider. Nenhuma análise estática observou execução.
- **Inferido/desconhecido:** os textos transcritos na Etapa 2 continuam sendo observações documentadas daquela versão, mas sem Evidence IDs REA vinculados. Não se sabe se o bundle atual mantém os mesmos limites, se o backend os aplica, ou se há status de optimalidade em respostas não examinadas. O critério de aceite de evidência REA **permanece pendente** de uma observação REA com cobertura suficiente; não confundir os IDs parciais acima com comprovação positiva.
- **Browser passivo:** `ev_af10fd7407548230a272fd2dd050124326e7d220b07e464ad7ed7861946950ef` identificou a página; `ev_d652c0deafaf23806dfc8ca9a0fd05ed43bea6a53bada27510e6bdeac712a377` observou `Run packing` e o recurso `index-C37qh9z8.js` na UI. Cobertura da captura restrita ao instante após attach, recursos e scripts filtrados, sem respostas anteriores; não demonstra limites ou status de prova. A tentativa de `analyze_web_bundle` do bundle minificado encerrou o processo REA por falta de memória. Nenhuma requisição operacional foi enviada ao oracle nesta revisão.
