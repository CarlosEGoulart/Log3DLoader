# Especificação 008 — Importação de load-plan.xlsx

## Rastreabilidade

- **Issue:** [#18](https://github.com/CarlosEGoulart/Log3DLoader/issues/18)
- **Estado:** Validada; os sete critérios foram verificados localmente e na CI da [PR #19](https://github.com/CarlosEGoulart/Log3DLoader/pull/19), com quatro jobs verdes na SHA final `f7a30b707585b6493eec69d4b34aba5315f6c4e3` ([run 51329383260](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/51329383260)). PR mergeada em `3df306731a80366f6e2d1cac924c461770d376e2` e issue #18 fechada como `completed`. Issue criada antes destes documentos e branch `feat/008-importacao-load-plan-xlsx` criada da `main` em `423525c46cfdb44412776fb6ddaf3ef591069403`. O usuário aprovou explicitamente o plano revisado após decidir pela evolução do formato e pelos limites de 5 MiB/50 MiB.

## Objetivo

Importar um `load-plan.xlsx` no formato produzido pela SPEC 007, validando a estrutura e as células antes de oferecer preview do container e das cargas; somente a confirmação explícita substitui o rascunho do editor.

## Contexto e dependências

- `002-editor-cargas-containers` (**Validada**, issue #3): contrato de composição manual, conversão exata de unidades, validação de itens e limite de 1.000 tipos.
- `007-exportacao-load-plan` (**Validada**, issue #15): aba única `Cargo`, cabeçalho do container, 15 colunas em inglês e exportador determinístico. A SPEC 008 evolui a codificação da coluna `Orientation` para permitir round-trip completo, preservando a leitura de arquivos anteriores.
- `docs/specs.md`: upload, preview e mensagens de erro constituem o foco REA obrigatório. Evidências externas não determinam o contrato próprio do XLSX.

## Escopo da vertical slice

### Domínio

- Ler workbooks XLSX compatíveis com a estrutura emitida pela 007, inclusive a versão original com uma orientação; verificar aba, cabeçalhos, tipos, grandezas inteiras em milímetros/gramas, referências obrigatórias e limites de composição.
- Evoluir o exportador existente, sem adicionar colunas de carga, para representar todas as orientações permitidas de cada item na coluna `Orientation`, em ordem canônica e sem ambiguidade; importar a lista completa. Incluir também as três dimensões no bloco de cabeçalho do container para tornar possível o round-trip da composição vazia. Arquivos da 007 com valor único e ao menos uma linha continuam válidos.
- Validar todas as linhas e acumular diagnósticos por aba, célula e causa; evitar aplicar parcialmente um arquivo com erros. Proteger o processamento contra ZIP inválido, arquivo excessivo e expansão desproporcional.
- Produzir o mesmo modelo de composição manual da 002, sem placements do solver nem regras específicas de cliente.

### API

- Endpoint versionado de upload para preview, com `multipart/form-data`, resposta estruturada da composição normalizada quando válida e diagnóstico estruturado quando inválida; OpenAPI descreve corpo, limites e respostas.
- Limites aprovados: arquivo de até **5 MiB (5.242.880 bytes)**, até 1.000 linhas de carga (limite da `CompositionRequest`) e até **50 MiB descompactados**; erros de tamanho distintos de erros por célula.
- O servidor não persiste nem altera o rascunho: aplicar é ação local explícita no frontend após preview válido; a API existente de validação continua disponível.

### Frontend

- Selecionar arquivo, enviar à API, mostrar container e cargas do preview, erros localizados por aba/célula e botão **Aplicar** somente para preview válido.
- Preservar o rascunho atual ao escolher arquivo, enquanto o upload está em andamento e em caso de erro; aplicar substitui container e cargas juntos. Mudança de arquivo/edição invalida preview anterior.
- Estados vazio, carregando, sucesso e erro, i18n `en`/`pt-BR`, operação por teclado e viewport móvel; formulário manual permanece opção.

### Evidência e testes

- Investigar com REA o fluxo de upload/preview/erros de um oracle acessível, documentando observado, inferido, desconhecido, Evidence IDs e limites; não afirmar execução observada a partir de análise estática.
- TDD no domínio, API, frontend e browser com API real/wheel instalada; regressões 002–007, CI backend/frontend/integração/governança, lint, type-check, build e audit.

## Fora de escopo

- OCR, IA, smart paste, importação de formatos de terceiros, integração Pier2Pier ou regras operacionais da Millpar.
- Persistência (`009`), placements e edição 3D (`010`/`011`), PDF (`012`) e alteração de integrações externas.

## Entradas e saídas

- **Entrada:** arquivo XLSX selecionado localmente, com o layout exportado pela 007; nenhum dado operacional externo.
- **Saída válida:** preview de composição normalizada com container, cargas e totais; aplicação explícita no editor.
- **Saída inválida:** conjunto de diagnósticos estruturados com `sheet`, `cell`, `code` e `reason` quando localizáveis, mais erros globais identificáveis para ZIP/tamanho/estrutura; sem preview aplicável.

## Regras confirmadas na entrevista

1. Limites explícitos de tamanho e linhas; arquivos excessivos são rejeitados e erros estruturais/celulares são reportados com contexto.
2. Preview mostra **container e cargas**, não apenas cargas.
3. Importar não substitui automaticamente o rascunho; somente a ação **Aplicar** substitui container e itens juntos.
4. **Limites confirmados:** o usuário confirmou o teto de 5 MiB por arquivo e aprovou o limite descompactado de 50 MiB no plano revisado.
5. **Round-trip (confirmação posterior):** evoluir o formato da 007 nesta spec para preservar **todas** as orientações permitidas. Manter as 15 colunas e aceitar workbooks da 007 com orientação única.

## Propostas técnicas

- Reutilizar os limites e normalização do contrato da 002 e validar o conteúdo via `openpyxl` sem executar macros/links externos; testar arquivos maliciosos e limite de descompressão antes do parsing.
- Codificar múltiplas orientações na mesma célula `Orientation` separadas por vírgula, ordenadas segundo `Orientation` do domínio; uma única orientação conserva a representação anterior. Validar tokens desconhecidos, duplicados e lista vazia com diagnóstico por célula. Essa evolução da 007 integra o escopo da 008, sem alterar as outras 14 colunas.
- **Limitação identificada na Etapa 4:** o XLSX anterior da 007 com **zero linhas** também omitia as dimensões do container. Não há como reconstruí-las sem inventar dados. O exportador evoluído escreve `Container Length/Width/Height` no cabeçalho da primeira linha (fora das 15 colunas de carga); o importador aceita cabeçalhos antigos quando as dimensões constam nas linhas e rejeita arquivos antigos vazios com diagnóstico explícito `missing_container`.
- Adotar limite aprovado de 50 MiB de conteúdo ZIP descompactado (além dos 5 MiB de upload confirmados), antes de carregar o workbook, com proteção adicional contra entradas maliciosas.

## Perguntas em aberto

- _(nenhuma; o plano revisado, incluindo codificação de múltiplas orientações e limite descompactado de 50 MiB, foi aprovado explicitamente)_

## Critérios de aceite

- [x] Exportar e importar preserva container, cargas, ordem, unidades e **todas as orientações permitidas** sem perda no modelo de composição da 002, inclusive composição vazia exportada pelo formato evoluído; arquivos anteriores da 007 com orientação única e ao menos uma linha continuam legíveis, enquanto arquivo antigo vazio sem dimensões é rejeitado explicitamente.
- [x] Estrutura, cabeçalho, células, tipos, domínio, referências e totais inconsistentes geram todos os diagnósticos recuperáveis com aba/célula/código/causa; arquivos inválidos não geram preview aplicável.
- [x] Limites de 5 MiB de upload, 1.000 linhas de carga e 50 MiB descompactados são aplicados antes de consumir recursos excessivos, com erros estruturados e sem efeitos colaterais.
- [x] A API documenta upload multipart, preview normalizado e erros no OpenAPI; não altera os contratos das specs 002–007.
- [x] O frontend exibe preview de container e cargas e só substitui o rascunho na ação explícita; erros e respostas obsoletas não substituem dados.
- [x] Interface `en`/`pt-BR` acessível por teclado e responsiva; testes backend, frontend e browser/wheel, lint, type-check, build, audit, validadores e quatro jobs de CI passam.
- [x] A investigação REA requerida identifica observado/inferido/desconhecido, Evidence IDs e cobertura limitada sem atribuir ao oracle o formato próprio da 007.
