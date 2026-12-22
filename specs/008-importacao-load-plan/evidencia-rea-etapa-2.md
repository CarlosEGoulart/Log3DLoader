# Etapa 2 — REA: upload, preview e mensagens de erro

## Alvo e recorte

- **Alvo:** documentação pública renderizada do oracle `https://cargoloader.pl/developers` (*API Documentation — Cargoloader*); somente esta página, sem login, chave de API, dados operacionais ou requisições de upload.
- **Método:** REA `capture_browser_scenario` abriu a página pública em Chromium temporário, aguardou o elemento `main` e capturou DOM e árvore acessível. A captura principal `ev_6dfebf5355c295e859beb177a4faef761b789f55e65d6ecc9487c4bab9830f31` registra término do processo controlado (`terminated-owned-process`). O DOM analisado tem SHA-256 `eec34bb0f1eae6ec0feb7749581241804b14bdd7a014ba395cc022d8f9fa5608` e 33.134 bytes.
- **Perguntas:** há upload ou preview de XLSX documentado? Qual é o formato público de erro? Quais limites públicos são mencionados? O que não pode ser extrapolado para a SPEC 008?

## Observado na página pública

| Tema | Evidência literal na página | Evidence ID |
|---|---|---|
| Entrada de conteúdo | A seção “AI Cargo Extraction” documenta `POST /api/parse-cargo` com JSON contendo `text` e `image_data_url`, resposta JSON com `items`. Declara autenticação PRO e limite de **1 MB para imagens**. Não é documentação de upload multipart/XLSX. | `ev_a97f29c96284ad500933b2bed4f9f74f76257098f6c314ff83e587303aac8f47` |
| Preview | “Generate hosted JPG previews and a share link” e “Current angled vehicle preview” referem-se à visualização do empacotamento. Os downloads documentados são `.md` da documentação e imagens JPG. | `ev_2842aea4284a06d90e72d6183bc8312874fc00c6280d4c9d9ff0c9cdaf3f9a76`, `ev_7fa50cf07d94f70de6c597d4333e776fa5b3d4ed145dcb0ba886dfa8bed58988` |
| Erros | “All error responses return JSON with a detail field”; exemplo `{"detail":"Invalid email or password."}`. A tabela apresenta `400` como validação/requisição inválida e `413` como payload excessivo. | `ev_d5aa9826fd4f9564d87cc29c703a814161b523eccc4bffcd1afaa7b2c07bd02b`, `ev_348de33b7660fa615f5480f316b6dff7a1d44f02fb9006ada14109d456b33ae7` |
| Busca focal negativa | No DOM capturado, buscas por `upload`, `xlsx`, `excel`, `spreadsheet` e `multipart` não localizaram um endpoint de importação de planilha; as duas ocorrências de `preview` dizem respeito a JPG. | `ev_ff66b275e02c2fb98d5d4f78ea508f6afd4467d0b689f4c8aca6b23cb6e496a7`, `ev_8c30dabd9f9489d412498d71c38c48dc30ac0012f13a4d9fe4a5d114c9c00fa1` |

## Inferido, não observado

- A documentação pública amostrada não oferece contrato de importação XLSX nem erros por aba/célula para comparar. O preview de workbook, os limites de 5 MiB/50 MiB e os diagnósticos por célula são **decisões próprias** do Log3DLoader, não regras copiadas do oracle.
- A presença de `413` na tabela documentada não demonstra que o oracle rejeitaria um XLSX de um dado tamanho. O limite de imagem de 1 MB pertence apenas à extração de imagem, não ao upload da SPEC 008.

## Desconhecido e limitações

- Não foram exercitados o aplicativo `/app`, fluxos autenticados ou API do oracle. Portanto, comportamento efetivo de upload, preview, mensagens exibidas em erro e tratamento de arquivos são **desconhecidos**; ausência no DOM público não prova inexistência na aplicação.
- Esta é captura dinâmica da **página de documentação renderizada**, não teste de execução dos endpoints descritos. Não houve captura de corpos de rede nem análise do bundle. O texto da documentação pode mudar; o resultado limita-se à versão e ao DOM capturados.
- O primeiro caminho candidato de navegador para REA falhou e reportou cleanup não confirmado; não é base das conclusões. A captura bem-sucedida usou o executável instalado de Chrome e confirmou limpeza do processo controlado.

## Implicação

A investigação focal de upload/preview/erros foi executada e registrada com Evidence IDs, inclusive resultados negativos delimitados. Os testes e o contrato da SPEC 008 devem derivar da 002/007 e das decisões aprovadas, sem alegar equivalência funcional com o oracle.
