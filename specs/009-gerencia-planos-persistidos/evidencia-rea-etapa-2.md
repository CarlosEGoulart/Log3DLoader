# Etapa 2 — REA: salvar e abrir planos no oracle público

## Alvo, método e cobertura

- **Alvo:** `https://cargoloader.pl/app`, página pública em inglês, Chromium temporário com perfil vazio, sem conta, login, dados operacionais ou envio de composição.
- **Método:** REA `capture_browser_scenario` navegou à página, aguardou `Save plan Free account` e clicou nele; em segunda captura abriu `Tools` e clicou em `My plans Free account`. A árvore acessível foi capturada após cada ação. Os dois navegadores temporários foram encerrados pelo provedor (`terminated-owned-process`).
- **Limite:** observação somente da experiência pública/deslogada. Nenhum plano foi salvo, aberto ou sincronizado; respostas de API, esquema de persistência, comportamento autenticado e tratamento de conflitos não foram capturados.

## Observado

| Ação pública | Resultado visível | Evidence ID |
|---|---|---|
| Estado inicial | O botão `Save plan Free account` está disponível na barra de ações e `My plans Free account` aparece no menu `Tools`; não há lista pública de planos. | `ev_a7eb199d26859169e0062936fa410484576b7f37a76e9e0ecbcacf73851bd641`, `ev_2c101bf4a497f60165fbb357cfbfc62b068a905247b513140cb698f74692d7c0` |
| Clicar em `Save plan Free account` | A URL permanece `/app`; abre diálogo com título `Saved plans is available with a free account`, ação `Unlock free` e link `See plans` para `/pricing`. Não ocorre salvamento comprovado. | `ev_a7eb199d26859169e0062936fa410484576b7f37a76e9e0ecbcacf73851bd641` |
| Abrir `Tools` e clicar em `My plans Free account` | O menu expõe `My plans Free account`; o clique abre diálogo de conta com ação `Unlock free`, link `/pricing` e botão `Close`, sem abrir biblioteca acessível ao convidado. | `ev_2c101bf4a497f60165fbb357cfbfc62b068a905247b513140cb698f74692d7c0` |

## Inferido e desconhecido

- **Inferido:** a UI pública apresenta persistência como recurso vinculado a uma conta. Essa inferência se limita ao rótulo e ao diálogo observados; não define arquitetura, API ou limitação do Log3DLoader.
- **Desconhecido:** formato do plano, mecanismo de gravação, lista e recuperação após login, rename/duplicate/delete, tratamento de concorrência e garantias de durabilidade. Não atribuir ao oracle as decisões próprias da 009 (SQLite local, sem conta, conflitos 409).
- **Cobertura limitada:** captura de árvore acessível após duas sequências pontuais, sem investigação de sessão autenticada, inspeção de tráfego, corpo de resposta ou testes de persistência. A análise de runtime reporta resultado observado só para as ações declaradas, não para funcionalidades inacessíveis.
