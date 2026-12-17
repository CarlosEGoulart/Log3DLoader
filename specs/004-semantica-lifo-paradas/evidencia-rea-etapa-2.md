# Etapa 2 — investigação REA de LIFO e `stop_group`

## Alvo, cenário e preservação

- **Alvo:** página pública `https://cargoloader.pl/en/load-planner`, observada por `capture_browser_scenario` do REA em Chrome temporário/headless com perfil isolado, sem autenticação e sem dados operacionais.
- **Perguntas:** onde se ativa LIFO, como `Stop #` aparece no cadastro, quais campos chegam a `/api/pack` e se a UI/response fornecem alguma evidência da regra de descarga. Somente itens sintéticos `ITEM-1`/`ITEM-2` com dimensões e peso padrão do editor foram usados. No ensaio de dois itens, `Stop #` de `ITEM-2` foi alterado para `2`.
- **Preservação:** bundle REA exportado para `%LOCALAPPDATA%\Temp\opencode\log3dloader-spec004-rea-stage2.json` (600.451 bytes, 8 records), **fora do Git**. Não reproduzir no repositório payloads brutos, scripts do site, configurações/telemetria ou valores de credenciais/chaves públicas capturados incidentalmente. Todos os cenários concluídos terminaram o processo Chrome próprio (`cleanup=terminated-owned-process`).

## Observado — somente no recorte controlado

| Questão | Evidence IDs REA | Observação |
|---|---|---|
| Controle LIFO e legenda | `ev_d65e00043201b0b456fc82066c4a3f921a6dad25816d808916095449388eed26`; `ev_18b7c1fbfe79940f42ad6cd2348d414df57010f49ca56de1d6ab3be7988075e3` | A tela pública apresenta checkbox **Enforce LIFO sequence**, inicialmente desmarcado. Após marcá-lo, a árvore de acessibilidade mostra `Enforce LIFO sequence Stop 1 at the door.` Sem item, não houve simulação de descarga nesse cenário. |
| Cadastro de paradas | `ev_8db6f21b35087f1b1da30e5f7979dd2df5cb8d28bb75e00c312e888ade9f2a80`; `ev_5b86f82e7ce95d6c41d4141aadc51b929c510b3e71add886c64bda6ec2693b4c`; `ev_ee3bcf26ad0dcea77a13366a985241a6cc6559fcc5d71469938af501ac0a7088` | Aba Cargo, botão `Add item`, linha sintética `ITEM-1` com `Stop #` = `1` e editor expandido com spinbutton `Stop #`. Uma primeira tentativa de clicar `Cargo` falhou por dois botões com o mesmo nome; a seleção CSS da aba permitiu continuar. Isso não é falha do recurso LIFO. |
| Um item, LIFO ativo | `ev_58221acab0aea79544305ca39f83daedf3e1e4f98d773be855933f8b5d71ff0c` | O cenário sintético executou `POST /api/pack` com `lifo_enabled=true` e item `ITEM-1` com `stop_group=1`; resposta HTTP `200`, placement com `stop_group=1`, UI informou sucesso para um item. O request contém campos de veículo, palletização e idioma do oracle; são **fora do escopo** do núcleo. |
| Dois grupos | `ev_c0dea36ac0fa10c625bbff51fbe08027fa7b85e6b7e48f9b02fa918384d53f5f` | `ITEM-1` ficou em `stop_group=1`, `ITEM-2` foi editado para `stop_group=2`; checkbox ativo. `POST /api/pack` enviou esses dois grupos com `lifo_enabled=true`, retornou HTTP `200` e placements com os mesmos `stop_group` (`ITEM-1` em x=0; `ITEM-2` em x=80 no cenário). UI informou sucesso para dois itens. Sem observação de descarregamento físico, rota pela porta ou dependências declaradas. |

## Inferido — não é comportamento observado

- O texto **“Stop 1 at the door”** sugere uma apresentação geométrica do oracle em torno do stop 1. Ele **não prova** uma ordem temporal de descarga, nem que sua regra coincide com a política aprovada do Log3DLoader (grupos maiores antes dos menores). Não inverter a política do core em razão dessa legenda.
- A presença de `stop_group` no request e na resposta de packing indica propagação do valor nesse caso, **não** um algoritmo LIFO, tratamento de empates, prova de factibilidade de descarga ou preservação geral do campo.
- As posições x=0/x=80 são um único resultado de packing no veículo preset, não evidência de orientação de porta, dependência ou ordenação universal.

## Desconhecido e limites

- Nenhuma comparação com `lifo_enabled=false` para os **mesmos** dois itens, parada com valores invertidos, colisão entre grupos, empates, referência inválida, ciclo ou caso com peças não alocadas foi executada.
- Não se observou contrato de dependências explícitas separadas, resposta de validação de descarga, diagnóstico de ciclo, nem semântica interna do solver do oracle. O core terá contrato próprio aprovado na spec, sem dependência de `/api/pack`.
- Os eventos de rede não expõem pilhas de origem da requisição; ordem de recebimento não prova causalidade. Captura de navegador temporário sem login e com janela limitada: não afirmar comportamento universal nem equivalência de versões.
- O bundle contém observações controladas, inclusive respostas não pertinentes ao escopo; o presente relatório cita somente fatos selecionados e seus Evidence IDs.
