# Especificação 002 — Editor vertical de cargas, containers e orientações

## Rastreabilidade

- **Issue:** [#3](https://github.com/CarlosEGoulart/Log3DLoader/issues/3)
- **Estado:** Em implementação

## Objetivo

Entregar a primeira vertical slice executável do Log3DLoader: um domínio reutilizável de cargas, containers e seis orientações ortogonais, uma API HTTP para validar e canonicalizar a composição inicial e uma interface web bilíngue para configurar o container e cadastrar tipos de carga com quantidade.

A spec entrega simultaneamente domínio, backend, API, frontend, integração, testes e CI. Não deixa telas pendentes para uma fase técnica posterior.

## Contexto

O repositório possui apenas a governança SDD/TDD da especificação `001`. O comportamento do Cargoloader foi analisado como oracle durante o planejamento, mas o código e a API do oracle não são dependências de produção do Log3DLoader.

A análise REA do editor de carga confirmou que a interface oracle trabalha com `Length`, `Width`, `Height`, `Kg`, `Qty`, `Stop #` e `Stackable`. O contrato público do oracle também usa centímetros e quilogramas. As evidências não estabelecem a correspondência dimensional das seis famílias `Turn up`/`Turn side`; por isso, esta especificação define uma matriz própria e verificável, sem alegar compatibilidade não demonstrada.

O usuário confirmou que a organização do projeto será por vertical slice: cada capacidade deve incluir a primeira versão executável de sua interface no mesmo ciclo. Esta spec incorpora o formulário de container, o cadastro manual de cargas e a fundação React/TypeScript.

## Dependências

- Especificação `001` — governança SDD/TDD e skill REA portátil.

## Escopo

### Domínio

- Definir `CargoItem`, `ContainerTemplate`, `Container` e `Orientation` como tipos imutáveis do domínio.
- Representar uma linha de carga como um tipo com quantidade de peças físicas idênticas.
- Usar milímetros e gramas inteiros no núcleo, com conversões exatas para centímetros e quilogramas.
- Fixar seis orientações ortogonais e sua matriz dimensional canônica.
- Expor os controles independentes `allow_items_above` e `allow_items_below`.
- Representar o grupo bruto de parada em `loading_order`.
- Calcular totais derivados de peças, peso e volume.

### API

- Disponibilizar uma API FastAPI versionada sob `/api/v1`.
- Validar e canonicalizar templates de container e tipos de carga.
- Expor endpoints separados para canonicalizar um container e validar a composição inicial com seus totais.
- Usar números JSON nos requests públicos da interface e strings decimais exatas nas respostas canônicas.
- Devolver erros estruturados com campo, código, valor recebido e motivo em inglês.
- Manter nomes de API, campos e mensagens do domínio em inglês.
- Documentar o contrato automaticamente por OpenAPI.
- Empacotar e servir o frontend de produção na mesma origem da API.

### Frontend

- Criar a fundação React, TypeScript e Vite em `frontend/`.
- Entregar o shell da aplicação e a primeira jornada do planner.
- Entregar o formulário de container com `length`, `width`, `height` e `max_payload`.
- Entregar a lista de tipos de carga com `Item ID`, dimensões, peso unitário, quantidade, orientações permitidas, controles de empilhamento e `Loading Order`.
- Permitir adicionar, editar e remover um tipo de carga e sua quantidade.
- Exibir totais de peças, peso e volume.
- Exibir a matriz dimensional das orientações de cada tipo.
- Implementar internacionalização `en` e `pt-BR` em toda a interface visível.
- Implementar estados de carregamento, vazio, sucesso e erro.
- Aplicar navegação por teclado, rótulos acessíveis e layout responsivo básico.
- Integrar o frontend à API real sem duplicar regras de domínio.
- Cobrir a jornada principal com smoke test de browser em viewport móvel e desktop.

### Governança e roadmap

- Documentar as conclusões REA, separando observado, inferido e desconhecido.
- Disponibilizar o roadmap completo e não executável em `docs/specs.md`.
- Exigir, por template e validação automática, que cada spec futura possua plano de execução frontend na própria vertical slice.
- Exigir, por governança e validação automática, commits atômicos por etapa concluída do plano.

## Fora de escopo

- Solver, packing, alocação e seleção de containers.
- Prova de número mínimo de containers ou garantia de otimalidade global.
- Validação de uma composição com posições, sobreposições, colisão, apoio, payload e ciclos de suporte.
- Semântica LIFO, ordem efetiva de descarga e dependências entre grupos de parada.
- Importação e exportação de `load-plan.xlsx`.
- Persistência SQLite e migrações.
- Visualização 3D, Three.js, arraste, rotação e desfazer/refazer.
- Geração de PDF.
- Veículos, caminhões, vans, reboques, presets de veículo, eixos de veículo, portas e margens.
- Regras A/B da Millpar, PDA1006, Pier2Pier, Cargoloader ou `SCRIPTS_P2P` como dependência de produção.

## Entradas

- Regras confirmadas nas entrevistas SDD da aplicação.
- Confirmação explícita de que cada spec será uma vertical slice com o respectivo frontend executável.
- Evidências REA:
  - `ev_eeac8de3b7f73a344898d9c0b737825e60542211c2c51d35e1eb2f48d8b6d9d0` — baseline público sem autenticação;
  - `ev_6b1f3daf6a1e8830322357c8f59e606b913470be23b8bcb2b13a5eab5acc9855` — fluxo “Add item”;
  - `ev_aa663974f09fd08db3505700fea3022135db526f7764d625f9828e654976df4f` — painel Cargo;
  - `ev_38acd8a2cc088dcc9e80fd28d5ca8c632d6a0efcf5bc40cc9418c6b87cdf4f67` e `ev_f8ebe34148f4d512aa9e24b29906a251f483df8e0fbfa242ab31540b3fbe8077` — análise estática parcial dos chunks lazy;
  - `ev_da6a4b0512fe1e6f32db4d1a23b047a3b686dff55cdea1cad765073fa3c7492b` e `ev_eca7aa283fb0cb26c90f9aafc007c901d82a3240c56acde38875f847d7de2357` — tentativa de análise do entrypoint, interrompida por limite de heap.
- Referência PDA1006-like para os nomes canônicos das seis colunas de orientação.

## Saídas

- Pacote Python independente em `backend/src/log3dloader/domain`.
- API FastAPI em `backend/src/log3dloader/api`.
- Aplicação React/TypeScript em `frontend/`.
- Matriz dimensional canônica implementada e coberta por testes golden.
- Testes unitários e de API no backend.
- Testes de componentes e de integração no frontend, incluindo API real e smoke test de browser.
- Roadmap completo das specs previstas em `docs/specs.md`.
- CI capaz de executar as suítes backend, frontend, integração, lint, type-check, build e smoke de produção.

## Requisitos funcionais

### Domínio

1. `Orientation` deve conter exatamente seis valores: `standard_0`, `standard_90`, `turn_up_0`, `turn_up_90`, `turn_side_0` e `turn_side_90`.
2. A matriz de orientações deve produzir, respectivamente, as extensões `(L,W,H)`, `(W,L,H)`, `(L,H,W)`, `(H,L,W)`, `(W,H,L)` e `(H,W,L)` em X, Y e Z.
3. `CargoItem` deve representar um identificador, dimensões intrínsecas, peso unitário, quantidade de peças idênticas, orientações permitidas, controles de empilhamento e `loading_order`.
4. `CargoItem.quantity` deve ser um inteiro maior ou igual a `1`.
5. `allow_items_above` e `allow_items_below` devem ser booleanos, independentes e não-imutáveis por efeito colateral.
6. `loading_order` deve ser inteiro maior ou igual a `1`; esta spec não interpreta a ordem LIFO.
7. `ContainerTemplate` deve representar identificador, dimensões internas e payload máximo, sem porta, margem ou conceito de veículo.
8. `Container` deve representar um índice começando em `1` e o template do container.
9. Todos os modelos do domínio devem ser imutáveis e expor nomenclatura inglesa.
10. Dimensões e grandezas internas devem ser inteiras em milímetros e gramas.
11. Conversões entre centímetros/quilogramas e milímetros/gramas devem ser exatas e rejeitar valores fracionários não representáveis.
12. O domínio não deve importar FastAPI, React, Cargoloader, componentes de ERP ou biblioteca de solver.
13. Nenhum modelo, campo, rota ou texto do core deve introduzir veículo, caminhão ou van.
14. `CargoItem` e `ContainerTemplate` devem expor propriedades derivadas de peso e volume da quantidade declarada.
15. Uma composição inicial deve expor os totais de tipos, peças, peso e volume.

### API

16. A API deve expor `GET /api/v1/health` com resposta de estado.
17. A API deve expor `POST /api/v1/container-templates/validate` para validar e canonicalizar um container isoladamente.
18. A API deve expor `POST /api/v1/compositions/validate` para validar e canonicalizar container e cargas.
19. O contrato público da interface deve enviar centímetros e quilogramas como números JSON e serializar os decimais canônicos exatos nas respostas como strings.
20. A API deve devolver os mesmos valores canônicos recebidos, calcular totais e normalizar as orientações permitidas para a ordem canônica.
21. A API deve devolver status HTTP `422` e erros estruturados com campo, código, valor e motivo em inglês quando o domínio rejeitar o rascunho.
22. A API não deve persistir dados nem executar packing.
23. O artefato de produção Python deve incluir o frontend construído e a aplicação deve servi-lo na mesma origem das rotas `/api/v1`.

### Frontend

24. O frontend deve renderizar a jornada de configuração inicial em `en` e `pt-BR`.
25. O formulário de container deve enviar dimensões em centímetros e payload em quilogramas e apresentar o resultado canonicalizado.
26. O cadastro de carga deve criar um tipo com N peças físicas idênticas.
27. A interface deve permitir editar e remover tipos de carga.
28. A interface deve exibir totais de peças, peso e volume.
29. A interface deve exibir, para cada tipo, as extensões X, Y e Z das orientações permitidas.
30. A interface deve apresentar estados distintos e acessíveis de carregamento, vazio, sucesso e erro para container e composição.
31. A interface deve usar a API como única autoridade para validação, canonicalização e totais.
32. A interface não deve duplicar as regras de invariantes do domínio.
33. Os controles e mensagens da interface devem ser identificáveis por rótulos acessíveis, e o layout deve permanecer utilizável sem rolagem horizontal em viewport móvel.
34. O frontend deve passar em lint, type-check, testes unitários e de integração, smoke test de browser e build de produção.

### Roadmap e governança

35. `docs/specs.md` deve listar a ordem, as dependências, o estado e o foco REA de todas as specs previstas, sem criar placeholders de issues ou specs.
36. Cada capacidade futura do roadmap deve declarar a interface frontend entregue na própria spec.
37. O template de plano deve conter uma seção obrigatória de execução frontend e uma estratégia de commits atômicos por etapa.
38. O validador local deve rejeitar uma spec materializada sem as seções obrigatórias, exceto a spec de bootstrap `001`.

## Regras confirmadas

- Somente cargas e containers existem no domínio; não existe conceito de veículo ou caminhão.
- Os eixos são `X = length`, `Y = width` e `Z = height`.
- A origem é o piso/frente/esquerda.
- O solver usará o packing inicial e a interface permitirá ajustes manuais posteriores.
- Containers do mesmo plano são idênticos e derivados de um único template.
- Há seis orientações ortogonais, sem ângulos arbitrários.
- Empilhamento possui dois controles independentes.
- `Loading Order` representa o grupo de parada LIFO nas specs posteriores.
- API, planilha e nomenclatura do domínio serão em inglês; a interface será bilíngue `en`/`pt-BR`.
- O contrato público da interface envia decimais como números JSON e recebe valores canônicos exatos como strings.
- Cada spec é uma vertical slice e contém o frontend executável correspondente.
- Cada etapa concluída do plano corresponde a um commit atômico com escopo explícito.
- O núcleo é reutilizável e independe de ERP e da Millpar.

## Propostas técnicas

- Usar `dataclasses.dataclass(frozen=True, slots=True)` e `enum.Enum` da biblioteca padrão.
- Usar `Decimal` nas conversões externas ao núcleo para evitar quebras silenciosas por ponto flutuante.
- Manter erros de domínio estruturados, com campo e motivo em inglês.
- Manter `allowed_orientations` como coleção imutável e expô-la em ordem canônica quando serializada.
- Usar `unittest` da biblioteca padrão para a suíte backend, coerente com a suíte de governança existente.
- Usar FastAPI e Pydantic na camada HTTP, mantendo Pydantic fora do domínio.
- Usar React, TypeScript e Vite no frontend, com Testing Library para componentes.
- Usar Vitest para os testes frontend e um contexto leve próprio para `en`/`pt-BR`.
- Servir o build do frontend pelo backend em produção sem acoplar o domínio ao framework HTTP.

## Decisões pendentes

Nenhuma decisão bloqueia a implementação desta especificação.

## Perguntas em aberto

Nenhuma. Questões de solver, LIFO, planilha, persistência, visualização 3D, edição manual e PDF pertencem às specs dependentes previstas em `docs/specs.md`.

## Critérios de aceite

- [ ] `Orientation` contém exatamente as seis orientações canônicas.
- [ ] A tabela dimensional passa integralmente em testes golden com dimensões assimétricas.
- [ ] `CargoItem` rejeita identificadores vazios, grandezas não inteiras, dimensões ou peso unitário inválidos, quantidade inválida, orientação vazia e `loading_order` inválido.
- [ ] `CargoItem` representa corretamente um tipo com N peças físicas idênticas.
- [ ] Os controles `allow_items_above` e `allow_items_below` são independentes e imutáveis.
- [ ] `ContainerTemplate` aceita somente identificador, dimensões e payload válidos.
- [ ] `Container` mantém índice e template imutáveis e começa em `1`.
- [ ] Conversões cm/kg ↔ mm/g são exatas e os casos fracionários não representáveis são rejeitados.
- [ ] A composição validada expõe totais de tipos, peças, peso e volume.
- [ ] Nenhum modelo, campo, rota ou texto do core menciona veículo, caminhão ou van.
- [ ] O domínio não importa FastAPI, React, Cargoloader, componentes de ERP ou solver.
- [ ] Todas as entidades expõem somente nomenclatura inglesa.
- [ ] `GET /api/v1/health` responde com sucesso.
- [ ] `POST /api/v1/container-templates/validate` canonicaliza um container e devolve seus decimais exatos como strings.
- [ ] `POST /api/v1/compositions/validate` canonicaliza uma composição válida e devolve totais.
- [ ] O contrato HTTP envia centímetros e quilogramas como números JSON e devolve decimais canônicos exatos como strings.
- [ ] A API devolve erros estruturados e status `422` para uma composição inválida.
- [ ] O frontend executa a jornada de configuração de container e cargas contra a API real.
- [ ] O frontend permite adicionar, editar e remover um tipo de carga com quantidade.
- [ ] O frontend exibe totais e matriz dimensional completa das orientações permitidas.
- [ ] O frontend alterna integralmente entre `en` e `pt-BR`.
- [ ] O frontend apresenta estados acessíveis e distintos de carregamento, vazio, sucesso e erro para container e composição.
- [ ] Os controles principais possuem rótulos acessíveis, podem ser operados por teclado e o layout não exige rolagem horizontal no viewport móvel.
- [ ] A wheel Python instalada contém o frontend de produção e a aplicação serve a interface e a API na mesma origem.
- [ ] `docs/specs.md` contém o roadmap completo e a interface frontend de cada capacidade futura.
- [ ] O template e o validador obrigam uma seção de execução frontend e uma estratégia de commits atômicos em cada nova spec, exceto `001`.
- [ ] A suíte backend, a suíte frontend, a integração real, o smoke de browser, a suíte de governança, os validadores local e remoto, a CI e as verificações Git passam.
