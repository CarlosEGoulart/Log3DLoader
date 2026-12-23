# Roadmap de especificações — Log3DLoader

Este documento é o roadmap canônico, completo e **não executável** das capacidades previstas para o Log3DLoader. Ele preserva o contexto e a ordem do projeto sem criar placeholders de issues ou especificações.

A materialização de uma capacidade segue o fluxo SDD completo: entrevista, aprovação, criação da issue real, `spec.md`, `plan.md`, TDD, PR e encerramento.

## Como usar este roadmap

1. Depois de encerrar uma spec e sua issue, consulte este arquivo.
2. Escolha a primeira capacidade com estado **Planejada** cujas dependências estejam **Validadas**.
3. Não crie a issue futura: somente a spec ativa pode receber issue e documentos próprios.
4. Inicie a entrevista guiada da capacidade escolhida e obtenha aprovação explícita.
5. Após a aprovação, crie a issue real e atualize esta linha com seu número e URL.
6. Mantenha o estado desta tabela sincronizado com `specs/README.md` ao longo do ciclo SDD.

## Estados do roadmap

- **Planejada** — capacidade prevista, ainda sem interview ou issue.
- **Em refinamento** — entrevista em andamento, sem issue.
- **Aprovada** — escopo aprovado para materialização; issue e documentos podem existir, mas a implementação depende da aprovação explícita do plano materializado.
- **Em implementação** — issue, spec e TDD ativos.
- **Validada** — critérios técnicos verificados e CI da PR confirmada; o encerramento administrativo ainda exige PR mergeada, issue fechada e `main` sincronizada. Não iniciar outra capacidade enquanto esse encerramento estiver pendente.

## Objetivo do produto

Construir uma aplicação web full-stack, independente de ERP, para importar ou cadastrar cargas, calcular um packing inicial factível, exibir e ajustar a composição em 3D, persistir planos localmente, exportar `load-plan.xlsx` e gerar relatórios PDF.

O Cargoloader e os artefatos P2P são apenas oracles de comportamento. Nenhum deles será dependência de produção.

## Regra de entrega por vertical slice

Cada especificação é uma **vertical slice completa** da capacidade correspondente. A entrega da própria interface frontend ocorre na mesma spec, nunca em uma fase técnica posterior:

- domínio e regras necessários;
- backend e API quando aplicáveis;
- interface frontend executável e integrada;
- estados de loading, vazio, sucesso e erro;
- internacionalização `en`/`pt-BR`;
- acessibilidade e responsividade;
- testes das camadas backend e frontend;
- lint, type-check, build e CI das duas camadas.

Uma spec posterior pode evoluir uma tela já entregue, mas deve incluir a primeira versão funcional da interface que pertence à sua própria capacidade.

## Ordem completa

| Spec | Estado | Issue | Capacidade | Dependências | Entrega backend/API | Frontend incluído na própria spec | Foco REA obrigatório |
|---|---|---|---|---|---|---|---|
| `002` | Validada | [#3](https://github.com/CarlosEGoulart/Log3DLoader/issues/3) | Editor inicial de cargas e containers | `001` | Domínio, API de validação e totais | Fundação React/TypeScript, formulário de container e cadastro manual de cargas | Editor de carga, grandezas e limitações da análise estática |
| `003` | Validada | [#5](https://github.com/CarlosEGoulart/Log3DLoader/issues/5) | Validação física de uma composição | `002` | Bounds, colisão, apoio, payload, empilhamento e ciclos | Painel de diagnósticos, placements por peça e esquemas 2D de planta/elevação | Overrides, drag e erros de factibilidade |
| `004` | Validada | [#9](https://github.com/CarlosEGoulart/Log3DLoader/issues/9) | Semântica LIFO por grupo de parada | `002`, `003` | Regras de dependência e descarga por `Loading Order` | Controle de grupo de parada, edição e avisos de dependência | Controle LIFO e `stop_group` |
| `005` | Validada | [#11](https://github.com/CarlosEGoulart/Log3DLoader/issues/11) | Solver alocador inicial determinístico | `002`–`004` | Packing inicial factível em `1..N` containers idênticos | Ação **Run packing**, progresso, resultado por container e métricas | Fluxo Pack, `/api/pack` e tie-breaking observável |
| `006` | Validada | [#13](https://github.com/CarlosEGoulart/Log3DLoader/issues/13) | Prova do mínimo em casos pequenos | `003`, `005` | `optimality=proven` quando o mínimo é demonstrado | Indicador `proven`/`not_proven` e explicação no resultado | Limites e status de optimalidade do oracle |
| `007` | Validada | [#15](https://github.com/CarlosEGoulart/Log3DLoader/issues/15) | Exportação de `load-plan.xlsx` | `002` | Workbook genérico PDA1006-like e determinístico | Ação de download, nome do arquivo e feedback de exportação | Download/export e semântica de colunas |
| `008` | Validada | [#18](https://github.com/CarlosEGoulart/Log3DLoader/issues/18) | Importação de `load-plan.xlsx` | `002`, `007` | Round-trip e erros por aba/célula | Upload, preview, erros por célula e aplicação do arquivo | Upload, preview e mensagens de erro |
| `009` | Em implementação | [#20](https://github.com/CarlosEGoulart/Log3DLoader/issues/20) | Gerência de planos persistidos | `002` | CRUD de planos e container template em SQLite local | Biblioteca de planos, salvar, abrir, duplicar, renomear e excluir | Save plan e limitações de conta |
| `010` | Planejada | — | Visualização 3D do plano | `002`, `005` | Snapshot de containers e cargas para renderização | Cena Three.js, navegação entre containers, seleção e dimensões | Cena, labels, cores e seleção |
| `011` | Planejada | — | Ajuste manual completo em 3D | `003`, `004`, `005`, `010` | Persistência de placements, conflitos e recálculo do excedente | Mover, rotacionar, adicionar, remover, editar, undo/redo e compactação | Drag, rotação, occupied target e overrides |
| `012` | Planejada | — | Relatório PDF bilíngue | `002`, `005`, `009` | PDF server-side com resumo, imagem 3D, tabela e avisos | Seleção de locale, solicitação e download do PDF | Fluxo PDF e conteúdo do relatório |
| `013` | Planejada | — | Integração, desempenho e release | `002`–`012` | Fluxo completo, referência de 100 tipos/1.000 peças, docs e CI | Testes E2E de todas as jornadas existentes, sem criar telas faltantes | Reconciliação ponta a ponta |

## Grafo de dependências

```text
001
 │
002
 ├──003──004──005──006
 │          │
 │          └──────────────┐
 ├──007──008                │
 ├──009─────────────────────┤
 └──────────────────────────┤
       010──011──012─────────┤
                    013──────┘
```

A ordem canônica de execução é `002`, `003`, `004`, `005`, `006`, `007`, `008`, `009`, `010`, `011`, `012`, `013`. A dependência funcional prevalece sobre a ordem visual quando uma capacidade estiver bloqueada.

## Capacidades planejadas em detalhe

### `003` — Validação física de uma composição

- Rejeitar carga fora dos limites do container.
- Rejeitar sobreposição entre volumes.
- Validar payload total e por peça.
- Validar apoio e footprint conforme a política do core.
- Respeitar `allow_items_above` e `allow_items_below`.
- Detectar ciclos de suporte.
- Retornar violations estruturadas e estáveis.

**Frontend incluído:** workspace de composição com volume de validação, lista de violations por peça/campo, destaque visual do conflito e ação para corrigir os dados.

**Fora de escopo:** solver, LIFO, planilha, PDF e edição geométrica completa.

### `004` — Semântica LIFO por grupo de parada

- Interpretar `Loading Order` como grupo de parada.
- Descarregar grupos maiores antes dos menores.
- Permitir dependências de descarga declaradas separadamente dos apoios; empates de grupo não criam precedência implícita.
- Impedir dependências circulares entre cargas e grupos.
- Preservar a distinção entre ordem de entrega e ordem física de carregamento.
- Mostrar ordem de grupos com aviso de análise parcial enquanto houver peças sem placement; validar por endpoint dedicado sem alterar o da `003`.

**Frontend incluído:** editor do grupo de parada e de dependências declaradas, visualização da ordem efetiva de descarga e avisos de análise parcial/conflitos/ciclos.

**Fora de escopo:** porta de container e rota física de acesso, pois o core atual usa caixa e payload apenas.

### `005` — Solver alocador inicial determinístico

- Distribuir todas as peças em `1..N` containers idênticos.
- Abrir outro container quando o atual não comportar a peça.
- Preservar a conservação de peças e peso.
- Produzir resultado factível e reproduzível para a mesma entrada normalizada.
- Usar ordem canônica de item, container, posição e orientação nos empates.
- Informar explicitamente quando o mínimo não foi provado.

**Frontend incluído:** ação **Run packing**, estado de progresso, resumo por container, contagem de peças, peso, ocupação e avisos do solver.

**Fora de escopo:** prova exata do mínimo, edição manual e visualização 3D detalhada.

### `006` — Prova do mínimo em casos pequenos

- Executar modo exato para uma carga pequena definida por benchmark.
- Respeitar orçamento explícito e determinístico de configurações exploradas, com duração informativa (decisão do refinamento da issue #13; sem corte por tempo de parede).
- Retornar `proven` somente com prova do menor número de containers.
- Retornar `not_proven` de forma explícita quando a prova não fechar.
- Manter a solução factível em todos os casos.

**Frontend incluído:** indicador visual `proven`/`not_proven`, duração/budget da busca e explicação do limite da prova no resultado do packing.

**Fora de escopo:** promessa de mínimo comprovado para cargas grandes.

### `007` — Exportação de `load-plan.xlsx`

- Manter o nome genérico `load-plan.xlsx`.
- Preservar abas e estrutura PDA1006-like com nomes e semântica em inglês.
- Manter as 15 colunas de carga, seis orientações, dois controles de empilhamento e `Loading Order`.
- Exportar de modo determinístico e sem dados operacionais específicos.

**Frontend incluído:** ação de download `load-plan.xlsx`, feedback de sucesso/erro e indicação do arquivo associado ao plano atual.

**Fora de escopo:** importação, API de upload e regras da Millpar.

### `008` — Importação de `load-plan.xlsx`

- Importar exatamente o formato exportado.
- Validar célula, tipo, domínio e referência obrigatória.
- Reportar todos os erros com aba, célula e causa.
- Preservar round-trip sem perda.
- Permitir entrada alternativa pelo formulário manual entregue na `002`.

**Frontend incluído:** seleção de arquivo, preview das linhas importadas, erros por célula e ação para aplicar um workbook válido.

**Fora de escopo:** OCR, IA, smart paste e integração Pier2Pier.

### `009` — Gerência de planos persistidos

- Criar, listar, obter, atualizar e excluir planos.
- Persistir template de container, cargas e estado do plano em SQLite local.
- Recuperar os planos após reinício do backend.
- Não incluir autenticação ou sincronização em nuvem.

**Frontend incluído:** biblioteca de planos, criar, abrir, duplicar, renomear e excluir, com estados vazio, carregando e erro.

**Fora de escopo:** usuários, colaboração e contas na nuvem.

### `010` — Visualização 3D do plano

- Renderizar containers e cargas com Three.js.
- Exibir eixos, dimensões, seleção, rótulos e cores.
- Permitir navegar entre múltiplos containers.
- Respeitar a interface bilíngue `en`/`pt-BR`.

**Frontend incluído:** cena Three.js, navegação entre containers, seleção de carga, rótulos, dimensões e legenda.

**Fora de escopo:** arrastar, editar ou recalcular a composição.

### `011` — Ajuste manual completo em 3D

- Mover e rotacionar qualquer carga dentro dos containers.
- Adicionar, remover e editar atributos de cargas.
- Permitir editar `Loading Order` quando aplicável.
- Revalidar toda a composição a cada alteração.
- Preservar posições manuais válidas, recalcular apenas o excedente e compactar containers.
- Remover containers vazios ou desnecessários.
- Oferecer desfazer e refazer.

**Frontend incluído:** manipulação direta no 3D, painel de atributos, feedback de conflito, undo/redo e indicação de composição compactada.

**Fora de escopo:** regras A/B, margens e convenções operacionais externas.

### `012` — Relatório PDF bilíngue

- Gerar o PDF no servidor, sem browser headless.
- Emitir em `en` ou `pt-BR` conforme locale solicitado.
- Incluir identificação, resumo de ocupação/peso, imagem 3D, tabela de cargas, posições/orientações e avisos.
- Manter conteúdo e API em inglês, com apenas rótulos de interface localizados.

**Frontend incluído:** seletor de locale, solicitação do relatório, progresso e download do PDF com feedback de erro.

**Fora de escopo:** templates da Millpar, numeração operacional e anexos a TSW.

### `013` — Integração, desempenho e release

- Validar o fluxo de ponta a ponta da entrada ao PDF.
- Cobrir persistência após reinício e round-trip da planilha.
- Validar o caso de referência com até 100 tipos e 1.000 peças em até 5 segundos para o caminho síncrono definido.
- Consolidar documentação, OpenAPI, CI e releases.
- Reconciliar o resultado final com o oracle sem copiar código ou criar dependência de produção.

**Frontend incluído:** testes E2E das jornadas já entregues, smoke test do build e correções de regressão; não introduz uma tela nova.

**Fora de escopo:** integração com `SCRIPTS_P2P`, que exigirá especificação e aprovação separadas.

## Regras globais

- Uma spec materializada corresponde a exatamente uma issue real.
- A issue é criada antes do respectivo `spec.md` e `plan.md`.
- O índice `specs/README.md` contém somente specs materializadas.
- Este roadmap não reserva números de issue e não substitui a rastreabilidade canônica.
- Toda spec aplica REA à sua própria capacidade e registra observado, inferido e desconhecido.
- Toda spec usa TDD e precisa ter critérios de aceite verificáveis.
- Toda spec nova, exceto a bootstrap `001`, contém plano de execução frontend na própria vertical slice.
- Nenhuma regra específica da Millpar entra no core.
- `SCRIPTS_P2P` não é alterado durante este roadmap.
