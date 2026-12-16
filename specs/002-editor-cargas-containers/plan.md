# Plano de execução — 002

## Rastreabilidade

- **Issue:** [#3](https://github.com/CarlosEGoulart/Log3DLoader/issues/3)
- **Especificação:** `specs/002-editor-cargas-containers/spec.md`

## Pré-requisitos

- Especificação `001` validada e mergeada.
- Issue real da especificação `002` criada antes desta spec.
- Branch `feat/002-editor-cargo-container` criada a partir de `main`.
- Evidências REA do editor de carga, baseline público e análise estática disponíveis no ledger da investigação.
- Confirmação explícita de que a spec deve ser uma vertical slice com frontend executável.

## Dependências

- `001` — governança SDD/TDD e REA portátil.

## Estratégia de testes

A implementação seguirá TDD em três camadas:

1. Escrever primeiro os testes dos critérios de aceite do domínio, da API e da interface.
2. Executar cada suíte e confirmar falhas causadas pela ausência do comportamento esperado.
3. Implementar o comportamento mínimo em cada camada.
4. Executar as suítes até que todos os testes passem.
5. Refatorar somente auxiliares que divergiam do contrato real, sem reduzir os requisitos.
6. Validar a árvore real, a issue real, a CI e a suíte de governança.

A suíte backend usará `unittest` e Python da biblioteca padrão. A suíte frontend usará Vitest e Testing Library, com testes de contrato contra a API real e smoke test de produção. O CI executará ambas, além de lint, type-check, build, auditoria de dependências e smoke test.

## Estratégia de commits

- Cada etapa concluída do plano corresponde a um commit atômico com escopo explícito.
- Os commits usam o formato `[SPEC 002][Etapa N] descrição` e não combinam etapas independentes.
- Antes de cada commit, apenas caminhos explícitos da etapa são adicionados ao índice; `git add -A` não é usado.
- `git diff --cached --check` e `git diff --cached --stat` são revisados antes do commit.
- Um item só é marcado como concluído depois da verificação correspondente; a atualização do checklist pertence ao commit da etapa.
- Os commits de testes vermelhos antecedem os commits de implementação mínima correspondentes.
- A Etapa 10 é dividida em 10A (verificação local e abertura da PR) e 10B (evidência da CI remota e estado validado), porque o resultado da CI só existe depois da publicação da PR.

## Etapa 1 — Issue, branch e rastreabilidade

- [x] Criar ou reutilizar a issue canônica real da spec `002`.
  - Ação: executar `.agents/scripts/create_spec_issue.py` com o identificador `002`.
  - Verificação: issue `#3` criada em `https://github.com/CarlosEGoulart/Log3DLoader/issues/3`.
- [x] Criar a branch de implementação a partir de `main`.
  - Ação: criar `feat/002-editor-cargo-container` a partir de `main`.
  - Verificação: `git status --short --branch` confirma a branch antes das alterações.
- [x] Registrar a mesma issue em `spec.md`, `plan.md` e `specs/README.md`.
  - Ação: usar `#3` e a URL retornados pelo GitHub nos três documentos.
  - Verificação: `python .agents/scripts/validate_specs.py --root .` retornou `OK: rastreabilidade e planos verticais das especificações válidas.`.
- [x] Confirmar a issue no GitHub.
  - Ação: executar `.agents/scripts/validate_issue_links.py --root .` e atualizar o corpo da issue `#3` para a vertical slice.
  - Verificação: `validate_issue_links.py` retornou `OK: issues remotas das especificações válidas.`; a issue `#3` tem título `[SPEC 002]`, marcador `log3dloader-spec-id: 002` e seção de entrega frontend.
- [x] Atualizar o corpo da issue `#3` sem criar duplicata.
  - Ação: executar `.agents/scripts/create_spec_issue.py --update-existing` com o escopo, critérios e entrega frontend da vertical slice.
  - Verificação: a API devolveu a mesma issue `#3` (não criou duplicata), URL `https://github.com/CarlosEGoulart/Log3DLoader/issues/3`.

## Etapa 2 — Roadmap vertical e regra de continuidade

- [x] Escrever o roadmap não executável em `docs/specs.md`.
  - Ação: listar as specs `002` a `013`, dependências, estados, entregáveis, interface frontend de cada capacidade e foco REA.
  - Verificação: o roadmap contém a spec ativa, a sequência completa e nenhuma issue futura reservada.
- [x] Registrar a consulta obrigatória ao roadmap no fluxo SDD.
  - Ação: alterar `.agents/fluxo-sdd.md` e `AGENTS.md` para exigir a consulta a `docs/specs.md` após o encerramento de uma spec.
  - Verificação: os documentos determinam como selecionar a próxima spec sem criar placeholders.
- [x] Manter `specs/README.md` como índice das specs efetivamente materializadas.
  - Ação: incluir somente `001` e `002` no índice.
  - Verificação: o índice não contém entradas `003` a `013`.
- [x] Tornar o frontend obrigatório em specs futuras.
  - Ação: adicionar seção frontend ao template de plano e regra de vertical slice ao fluxo SDD e `AGENTS.md`.
  - Verificação: a regra exige backend/API necessário, frontend correspondente, integração, testes das duas camadas e CI.
- [x] Tornar a obrigatorialidade do frontend verificável.
  - Ação: ampliar `validate_specs.py` e seus testes para exigir seção frontend e seus subtópicos em specs materializadas após a `001`.
  - Verificação: os 35 testes de governança passam; o teste sintético rejeita uma spec sem seção frontend e aceita a spec válida.
- [x] Tornar a atomicidade dos commits verificável no plano.
  - Ação: exigir a seção `Estratégia de commits`, uma etapa por commit, staging explícito e atualização do checklist somente após verificação.
  - Verificação: `validate_specs.py` rejeita plano sem a seção ou sem a regra explícita de `git add -A`; os 35 testes de governança passam.

## Etapa 3 — Testes falhos do domínio

- [x] Escrever o teste que representa o primeiro critério de aceite.
  - Ação: testar os seis membros de `Orientation` e a matriz dimensional golden com dimensões assimétricas.
  - Verificação: na worktree isolada em `d7ecefc`, a suíte RED falhou por `ModuleNotFoundError: log3dloader`; o golden assimétrico passou na árvore de trabalho.
- [x] Escrever os testes das invariantes de `CargoItem`.
  - Ação: cobrir identificador, tipos e valores das dimensões, peso, quantidade, orientações, empilhamento e `loading_order`, incluindo `bool` e tipos inválidos.
  - Verificação: os casos de tipo/valor inválido estão presentes em `test_cargo.py`; a suíte RED falhou por ausência do pacote, antes da implementação versionada.
- [x] Escrever os testes das invariantes de `ContainerTemplate` e `Container`.
  - Ação: cobrir tipos e valores de template, payload, índice, template obrigatório e imutabilidade de ambas as entidades.
  - Verificação: os casos constam de `test_container.py`; a suíte RED falhou por ausência do pacote, antes da implementação versionada.
- [x] Escrever os testes de conversão de unidades.
  - Ação: cobrir ida e volta, valores fracionários representáveis e não representáveis, valores não finitos, tipos inválidos e conversão cúbica.
  - Verificação: os casos constam de `test_units.py`; a suíte RED falhou por ausência do pacote, antes da implementação versionada.
- [x] Escrever os testes dos totais derivados.
  - Ação: cobrir peso total, volume total, composição vazia e agregação da composição.
  - Verificação: os casos constam de `test_cargo.py` e `test_composition.py`; a suíte RED falhou por ausência do pacote, antes da implementação versionada.
- [x] Escrever o teste de independência do núcleo.
  - Ação: verificar ausência de importações proibidas e de termos de veículo no domínio, nas rotas e no restante do core.
  - Verificação: em `d7ecefc`, três testes arquiteturais falharam porque `backend/src/log3dloader` não existia; com o código da árvore de trabalho, os 36 testes unitários passaram. A fase RED foi executada isoladamente com `python -S -m unittest discover -s tests/unit/domain -p "test_*.py" -v` e terminou com `8` testes, `5` erros de importação e `3` falhas de pacote ausente.

## Etapa 4 — Implementação mínima do domínio

- [x] Criar a estrutura do pacote backend.
  - Ação: adicionar `backend/pyproject.toml`, `backend/src/log3dloader/__init__.py` e `backend/src/log3dloader/domain/__init__.py`.
  - Verificação: `python -m pip install --no-deps -e backend` concluiu; importação confirmada pela suíte unitária.
- [x] Implementar `Orientation`.
  - Ação: definir os seis IDs, a ordem canônica e a transformação dimensional.
  - Verificação: `test_orientation.py` passou, incluindo os seis membros e a matriz golden assimétrica.
- [x] Implementar os erros e validações do domínio.
  - Ação: criar erros de domínio estruturados e helpers de validação.
  - Verificação: os testes de invariantes de carga e container passaram; a centralização dos helpers permanece na Etapa 9.
- [x] Implementar `CargoItem`.
  - Ação: criar o dataclass imutável com as regras confirmadas e propriedades derivadas.
  - Verificação: `test_cargo.py` passou com tipos e valores inválidos, imutabilidade e propriedades derivadas.
- [x] Implementar `ContainerTemplate` e `Container`.
  - Ação: criar os dataclasses imutáveis e o índice começando em `1`.
  - Verificação: `test_container.py` passou com template, payload, índice e imutabilidade.
- [x] Implementar `CompositionDraft` e totais.
  - Ação: agregar template e tipos de carga e expor totais canônicos.
  - Verificação: `test_composition.py` passou para composição vazia, agregação e duplicatas.
- [x] Implementar as conversões de unidades.
  - Ação: converter cm/kg com `Decimal` para mm/g inteiros e expor a conversão inversa exata.
  - Verificação: `test_units.py` passou, inclusive frações não representáveis e volume cúbico.
- [x] Executar a suíte até que todos os testes passem.
  - Ação: instalar o pacote em modo editável e executar `python -m unittest discover -s backend/tests -p "test_*.py" -v`.
  - Verificação: `python -X utf8 -m unittest discover -s backend/tests/unit/domain -p "test_*.py" -v`: 36 testes, `OK`. Os testes de API pertencem às Etapas 5–6.

## Etapa 5 — Testes falhos da API

- [x] Escrever os testes do endpoint de health.
  - Ação: verificar método, rota e estrutura da resposta.
  - Verificação: `test_health_returns_ok` existe; a suíte RED em `01b49bc` falhou com `ModuleNotFoundError: log3dloader.api`.
- [x] Escrever os testes de validação de container.
  - Ação: cobrir o endpoint dedicado, canonicalização e erro estruturado do template.
  - Verificação: os cenários de container válido, decimal exato e erro estruturado constam de `backend/tests/api/test_compositions.py`; a suíte RED falhou por API ausente.
- [x] Escrever os testes de validação de composição.
  - Ação: cobrir composição válida, canonicalização de orientações, totais, matriz dimensional completa e decimais representáveis exatos.
  - Verificação: a suíte inclui orientação completa, totais e decimais representáveis; RED falhou por API ausente.
- [x] Escrever os testes de erro estruturado.
  - Ação: cobrir status `422`, campo, valor recebido, código estável e motivo em inglês.
  - Verificação: os testes cobrem `422`, `field`, `code`, `value` e `reason` em inglês; RED falhou por API ausente.
- [x] Escrever o teste do contrato OpenAPI.
  - Ação: verificar rotas versionadas, metadados, schemas de request/response, decimais canônicos como string e contrato de erro.
  - Verificação: o teste cobre rotas, metadados, schemas, decimais e erros; na worktree `01b49bc`, a suíte RED teve `1` erro de importação da API (ausente). Os 11 testes passaram na árvore de trabalho, ainda não versionada como Etapa 6.

## Etapa 6 — Implementação mínima da API

- [x] Implementar os schemas HTTP.
  - Ação: criar modelos Pydantic separados do domínio para container, carga e composição, com requests numéricos e responses decimais exatos como string.
  - Verificação: o teste OpenAPI passou e inspecionou requests, responses decimais string e erro `422`.
- [x] Implementar a conversão entre schemas e domínio.
  - Ação: converter unidades com `Decimal`, canonicalizar orientações e mapear erros com caminhos de campo estáveis.
  - Verificação: testes de composição, seis orientações e decimais representáveis passaram; centralização de conversões e caminhos de erro permanece na Etapa 9.
- [x] Implementar os endpoints.
  - Ação: adicionar `GET /api/v1/health`, `POST /api/v1/container-templates/validate` e `POST /api/v1/compositions/validate`.
  - Verificação: `test_compositions.py` verificou health, container e composição.
- [x] Implementar erros estruturados.
  - Ação: adicionar handler de domínio e de validação com status `422` e payload JSON-safe.
  - Verificação: os testes de `422` para container, composição, duplicata e fração não representável passaram.
- [x] Expor a documentação OpenAPI.
  - Ação: configurar título, versão e descrição do app FastAPI.
  - Verificação: `GET /openapi.json` inclui metadados e schemas dos três endpoints; `python -X utf8 -m unittest discover -s backend/tests -p "test_*.py" -v` executou 47 testes, `OK`. O serving do frontend de produção fica na Etapa 9.

## Etapa 7 — Fundação e testes falhos do frontend

- [x] Criar a fundação React/TypeScript/Vite.
  - Ação: adicionar `frontend/package.json`, configuração de TypeScript, Vite, ESLint e Vitest.
  - Verificação: `npm ci` concluiu com zero vulnerabilidades; `npm run type-check` e `npm run lint` terminaram sem erros na árvore existente. A fundação versionada nesta etapa inclui configurações, scripts e lockfile; a UI entra na Etapa 8.
- [x] Escrever os testes do shell e da internacionalização.
  - Ação: verificar textos em `en`/`pt-BR`, paridade dos dicionários, troca de locale e preservação do estado local.
  - Verificação: em worktree isolada no commit `a18c406`, `npm test -- --run` falhou ao importar `../App` ausente; na árvore de trabalho, os testes cobrem troca de locale, persistência, paridade e preservação de estado.
- [x] Escrever os testes do formulário de container.
  - Ação: cobrir preenchimento, envio, loading, sucesso, erro localizado e resposta obsoleta.
  - Verificação: a suíte RED na árvore atual falhou por ausência de status acessível do container, mensagem localizada e descarte de respostas obsoletas; testes de canonicalização decimal e erro por campo estão incluídos.
- [x] Escrever os testes do editor de cargas.
  - Ação: cobrir adicionar, editar por identidade estável, remover, quantidade, orientações e matriz completa.
  - Verificação: testes de adicionar, editar por identidade estável, remover, quantidade e seis orientações estão presentes; o teste RED do conjunto vazio falhou porque a interface bloqueia regra que pertence à API.
- [x] Escrever os testes de totais e estados.
  - Ação: cobrir total de peças, peso, volume, lista vazia, loading, sucesso e erro.
  - Verificação: os testes cobrem totais, matriz completa, lista vazia, loading, sucesso e erros; o teste RED de unidades dos eixos e cenários de loading concorrente falharam. A execução local produziu `21` testes, `14` passaram e `7` falharam por comportamentos ainda ausentes.
- [x] Escrever o teste de integração real com a API.
  - Ação: executar o cliente frontend contra a aplicação FastAPI real e comparar requests, responses, decimais e erros.
  - Verificação: `frontend/tests/test_browser_smoke.py` inicia FastAPI e Vite em portas isoladas e testa a jornada real em browser, incluindo decimais e erro `422`; a execução RED não conseguiu concluir o fluxo porque o proxy atual não aponta para a porta real do backend.
- [x] Escrever o smoke test de browser e responsividade.
  - Ação: abrir a aplicação real em viewport móvel e desktop e verificar a jornada principal e ausência de rolagem horizontal.
  - Verificação: o mesmo teste abre viewports de `375×812` e `1280×800`, verifica overflow horizontal e acesso a `/` pelo backend; RED observado: `GET /` retornou `404` sem frontend de produção. O teste exige `playwright==1.58.0` e Chromium; será verificado novamente após as Etapas 8–9.

## Etapa 8 — Implementação mínima do frontend

- [x] Implementar o contexto de locale e o shell.
  - Ação: criar i18n `en`/`pt-BR`, cabeçalho, alternador e layout responsivo.
  - Verificação: testes de troca de locale, persistência, paridade de dicionários e preservação do rascunho passaram em Vitest.
- [x] Implementar o cliente HTTP tipado.
  - Ação: encapsular serialização numérica, resposta decimal string, erros estruturados e endpoints de container e composição.
  - Verificação: smoke em Chromium com FastAPI real confirmou requests numéricos, resposta decimal canônica (`77.5`) e erro HTTP `422`.
- [x] Implementar o formulário de container.
  - Ação: manter estado, validar no backend e apresentar valores canonicalizados.
  - Verificação: testes de canonicalização, status acessível, erro por campo e descarte de resposta obsoleta passaram.
- [x] Implementar o editor de cargas.
  - Ação: adicionar, editar e remover tipos com quantidade e controles de domínio.
  - Verificação: testes de adicionar, editar por identidade estável, remover, quantidade e entrada por teclado passaram.
- [x] Implementar os totais e a matriz dimensional.
  - Ação: apresentar resultados retornados pela API sem recalcular regras no cliente.
  - Verificação: teste de totais e das seis orientações com eixos `X/Y/Z (mm)` passou; smoke real confirmou seis linhas.
- [x] Implementar estados de carregamento, vazio, sucesso e erro.
  - Ação: criar estados explícitos, acessíveis e distintos para container e composição.
  - Verificação: Vitest cobriu estados separados de container e composição, inclusive requests concorrentes e erros localizados.
- [x] Implementar a integração ponta a ponta da primeira jornada.
  - Ação: conectar formulário, editor e API por meio do cliente tipado e da aplicação real.
  - Verificação: 21 testes Vitest passaram; dois testes de browser com API real passaram (viewports `375×812` e `1280×800`, sem overflow, mais `422`). O terceiro teste, de `/` servido pelo backend, pertence à Etapa 9 e ainda retorna `404`.
- [x] Executar lint, type-check, testes e build.
  - Ação: executar os scripts npm da aplicação em modo não interativo.
  - Verificação: `npm run lint`, `npm run type-check`, `npm test -- --run --reporter=dot` (21/21) e `npm run build` terminaram com código zero.

## Etapa 9 — Refatoração e endurecimento

- [x] Remover duplicação e melhorar a clareza sem mudar o comportamento.
  - Ação: centralizar validações do domínio, reutilizar conversões, estabilizar códigos de erro e revisar as APIs públicas dos pacotes.
  - Verificação: validações inteiras/textuais centralizadas em `domain/validation.py`, volume cúbico convertido pelo domínio e códigos estáveis explícitos; 49 testes backend e 22 frontend passaram.
- [x] Remover invariantes duplicadas no frontend.
  - Ação: submeter valores ao backend como autoridade e manter apenas validações de forma ou acessibilidade no cliente.
  - Verificação: o editor envia orientação vazia sem bloquear e exibe o erro `422` da API; teste Vitest correspondente passou.
- [x] Corrigir o controle de requisições concorrentes.
  - Ação: invalidar respostas antigas de container e composição e evitar loading travado quando uma requisição substitui outra.
  - Verificação: testes de resposta obsoleta e de loading substituído passaram em Vitest (22/22).
- [x] Preservar o contrato decimal e os erros por campo.
  - Ação: validar requests numéricos, responses string, valores exatos e associação entre erro API e campo responsável.
  - Verificação: dois testes novos da API confirmaram caminhos `container_template.length_cm` e `cargo_items.0.length_cm` (RED antes do ajuste); teste frontend novo confirmou associação do erro aninhado ao container; browser real confirmou `77.5 cm`, `0.125 kg` e erro `422`.
- [x] Verificar a fronteira do domínio.
  - Ação: confirmar que o pacote não importa API, frontend, oracle, ERP ou solver e que termos de veículo não aparecem no core.
  - Verificação: três testes arquiteturais passaram, inclusive varredura de `backend/src/log3dloader` para termos de veículo.
- [x] Verificar a separação entre API e domínio.
  - Ação: confirmar que modelos Pydantic não vazam para o domínio.
  - Verificação: os testes de arquitetura confirmaram ausência de `pydantic` e dependências HTTP no domínio.
- [x] Empacotar e servir o frontend de produção.
  - Ação: incluir o build no artefato Python, servir a mesma origem e documentar o start de produção.
  - Verificação: wheel Python construída após `npm run build`, instalada em diretório temporário e executada fora do repositório; três testes Playwright passaram com UI, assets, `/api/v1/health`, API real, viewports móvel/desktop e erro `422`. `backend/README.md` documenta o start. O workflow pendente recebeu job de integração/wheel e auditoria npm; sintaxe e quatro jobs foram conferidos localmente, e a execução remota pertence à Etapa 10A.

## Etapa 10A — Verificação local e abertura da PR

- [x] Executar a suíte completa e os comandos de validação do repositório.
  - Ação: executar as suítes backend, frontend, integração, browser e governança, os dois validadores, `npm audit`, `git diff --check` e `git fsck`.
  - Verificação: 49 testes backend, 22 frontend, 3 de browser com wheel instalada, 35 de governança, validadores local e remoto, `npm run lint`, `npm run type-check`, `npm run build`, `npm audit --audit-level=high`, `git diff --check` e `git fsck --no-reflogs` concluíram com código zero (`git fsck` informou somente objetos dangling).
- [x] Verificar a configuração de CI.
  - Ação: incluir backend, frontend, integração real, smoke de produção, lint, type-check, testes e build no workflow de CI.
  - Verificação: `.github/workflows/spec-governance.yml` contém os jobs `validate`, `backend`, `frontend`, `integration`, permissões `contents: read`/`issues: read`, navegador com wheel, lint, type-check, testes, build e auditoria. YAML inspecionado localmente; execução remota pertence à Etapa 10B.
- [x] Verificar individualmente todos os critérios de `spec.md`.
  - Ação: relacionar cada teste, inspeção ou validação ao respectivo critério e preparar a matriz da PR.
  - Verificação: matriz de 27 critérios publicada na [PR #4](https://github.com/CarlosEGoulart/Log3DLoader/pull/4); todos possuem evidência local e o último aguarda confirmação da CI remota antes de ser marcado em `spec.md`.
- [x] Atualizar o estado intermediário da spec e do roadmap.
  - Ação: manter `002` como `Em implementação` até a CI remota passar.
  - Verificação: ambos mantêm `002` em `Em implementação`, assim como `spec.md`; nenhum estado `Validada` foi antecipado.
- [x] Publicar a PR.
  - Ação: publicar a branch e abrir a PR vinculada à issue com `Closes #3`.
  - Verificação: branch publicada em `origin/feat/002-editor-cargo-container`, [PR #4](https://github.com/CarlosEGoulart/Log3DLoader/pull/4) aberta com `Closes #3`; run de PR `49781957667` acionado e inicialmente `queued`.

## Etapa 10B — CI remota e estado validado

- [x] Confirmar a CI remota da PR.
  - Ação: aguardar a execução dos jobs da PR e investigar qualquer falha.
  - Verificação: run [49783085098](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49783085098) do commit `5478459` terminou `success` com os jobs `validate`, `backend`, `frontend` e `integration` aprovados.
- [x] Atualizar a spec, o plano, o índice e o roadmap.
  - Ação: marcar os critérios verificados e alterar `002` para `Validada` de modo consistente.
  - Verificação: os critérios de `spec.md` e os estados da spec, índice e roadmap estão `Validada` após CI verde; validação local e remota reexecutada antes do commit de evidência. O merge/fechamento será confirmado posteriormente.
- [x] Atualizar o resultado na issue canônica.
  - Ação: preencher a matriz de verificação e o resultado da verificação sem alterar a identidade da issue.
  - Verificação: a [issue #3](https://github.com/CarlosEGoulart/Log3DLoader/issues/3) manteve o marcador `002`, registrou seus oito critérios e o link do run verde e permanece aberta até o merge da PR #4.
- [x] Fechar a verificação final pelos critérios de aceite.
  - Ação: registrar no plano a matriz final de critérios e a aprovação explícita.
  - Verificação: 27 critérios de `spec.md` marcados somente após a CI remota verde; matriz final neste plano e na PR #4; todas as suítes locais, wheel isolada, validadores e auditoria passaram.
- [x] Publicar a evidência final e preparar o merge.
  - Ação: publicar o commit de evidência e confirmar uma nova CI verde e o vínculo `Closes #3` da PR.
  - Verificação: o commit `be61539` passou nos quatro jobs no [run 49783681724](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49783681724); a PR #4 está aberta com `Closes #3`. O merge e o fechamento da issue são controles posteriores ao último run verde e serão verificados abaixo, sem marcar antecipadamente uma ação não executada.

## Merge e encerramento pós-merge

Depois da CI verde para o último commit documental, fazer o merge da PR #4 e verificar que a issue #3 foi fechada pelo vínculo `Closes #3`. Selecionar `main`, sincronizar com `origin/main` e confirmar a árvore limpa. Esses são controles administrativos do merge e não constituem uma alteração de arquivos nem um commit adicional da vertical slice.

## Plano de execução frontend

### Jornada do usuário

1. Abrir o planner em `en` ou `pt-BR`.
2. Informar identificador, dimensões internas e payload máximo do container.
3. Salvar o container e receber a representação canonicalizada.
4. Adicionar um tipo de carga com `Item ID`, dimensões, peso unitário, quantidade, orientações, controles de empilhamento e `Loading Order`.
5. Editar ou remover tipos de carga.
6. Validar a composição e consultar totais e matriz dimensional.
7. Alternar o locale sem perder o estado local.

### Telas e componentes

- `AppShell`: cabeçalho, título, alternador de locale e área principal.
- `ContainerEditor`: formulário e resumo canonicalizado do container.
- `CargoItemEditor`: formulário de tipo + quantidade e lista de tipos.
- `CargoItemList`: identificação, ações de editar/remover e matriz de orientações.
- `CompositionSummary`: totais de peças, peso e volume.
- `ApiStatus`: estados de carregamento, sucesso e erro.

### Estados de loading, vazio, sucesso e erro

- Carregamento: botão desabilitado e indicação acessível de atividade para container e composição.
- Vazio: mensagem local explicando como adicionar o primeiro tipo de carga.
- Sucesso: confirmação da canonicalização e apresentação dos totais.
- Erro: lista localizável de erros por campo, preservando o código e valor retornados pela API.

### Contrato com a API

- `POST /api/v1/container-templates/validate` para canonicalização do container.
- `POST /api/v1/compositions/validate` para canonicalização e totais.
- `GET /api/v1/health` permanece como endpoint operacional do backend e não é consumido pela interface.
- Requests usam números JSON para cm/kg; responses canônicos serializam decimais exatos como strings.
- Schemas e mensagens da API permanecem em inglês.
- O frontend não recalcula invariantes nem totais de domínio.

### Internationalização

- Dicionários completos `en` e `pt-BR` em `frontend/src/i18n`.
- Nenhum rótulo ou mensagem visível escrita diretamente no componente.
- IDs de orientação, nomes de campos e unidades técnicas seguem o contrato inglês da API e são isentos da tradução.
- Locale persistido em `localStorage` e fallback para `en`.

### Acessibilidade e responsividade

- Labels associados a todos os campos.
- Ações com nomes acessíveis, foco visível e operação por teclado.
- Mensagens de erro associadas aos campos e announcements de erro com `aria-live`.
- Layout utilizável em viewport móvel e desktop, sem rolagem horizontal.
- Smoke test de browser em viewport móvel e desktop.

### Testes frontend

- Shell, paridade de i18n e troca de locale.
- Formulário de container com loading, sucesso, erro e resposta obsoleta.
- Adição, edição por identidade estável e remoção de tipo de carga.
- Quantidade e matriz completa de orientações.
- Totais e estado vazio.
- Integração do cliente com a API FastAPI real.
- Smoke test de browser e responsividade do build de produção.

### Type-check, lint e build

- `npm run type-check` deve concluir sem erros.
- `npm run lint` deve concluir sem erros.
- `npm test` deve executar uma única vez e concluir com todos os testes passando.
- `npm run build` deve gerar bundle de produção.
- `npm audit` deve concluir sem vulnerabilidades relevantes.

### Critérios de aceite visuais e funcionais

- A primeira jornada funciona ponta a ponta sem tela ou ação ausente.
- Toda string visível possui tradução equivalente em `en` e `pt-BR`, salvo identificadores técnicos isentos.
- Erros da API são apresentados junto ao campo responsável.
- Nenhuma regra de domínio é implementada no cliente.
- O layout permanece utilizável sem rolagem horizontal em viewport móvel.

## Componentes e arquivos esperados

```text
backend/
├── pyproject.toml
├── src/
│   └── log3dloader/
│       ├── __init__.py
│       ├── api/
│       │   ├── __init__.py
│       │   ├── app.py
│       │   ├── errors.py
│       │   ├── mappers.py
│       │   ├── routes.py
│       │   └── schemas.py
│       └── domain/
│           ├── __init__.py
│           ├── cargo.py
│           ├── composition.py
│           ├── container.py
│           ├── errors.py
│           ├── orientation.py
│           └── units.py
└── tests/
    ├── unit/
    │   └── domain/
    │       ├── test_architecture.py
    │       ├── test_cargo.py
    │       ├── test_composition.py
    │       ├── test_container.py
    │       ├── test_orientation.py
    │       └── test_units.py
    └── api/
        └── test_compositions.py

frontend/
├── package.json
├── package-lock.json
├── eslint.config.js
├── tsconfig.json
├── vite.config.ts
├── index.html
└── src/
    ├── main.tsx
    ├── App.tsx
    ├── api/client.ts
    ├── api/types.ts
    ├── components/
    │   ├── ApiStatus.tsx
    │   ├── CargoItemEditor.tsx
    │   ├── CargoItemList.tsx
    │   ├── CompositionSummary.tsx
    │   ├── ContainerEditor.tsx
    │   └── apiErrors.ts
    ├── i18n/
    │   ├── messages.ts
    │   └── provider.tsx
    ├── styles.css
    └── tests/

docs/
└── specs.md

specs/
├── README.md
└── 002-editor-cargas-containers/
    ├── plan.md
    └── spec.md
```

## Verificação final pelos critérios de aceite

| Critérios de `spec.md` | Evidência |
|---|---|
| 1–2 — seis orientações e permutações golden | `backend/tests/unit/domain/test_orientation.py` |
| 3–5 — carga, quantidade, empilhamento imutável | `backend/tests/unit/domain/test_cargo.py` |
| 6–7 — template e container imutáveis | `backend/tests/unit/domain/test_container.py` |
| 8 — conversões exatas cm/kg ↔ mm/g | `backend/tests/unit/domain/test_units.py`; API e browser com `77.5 cm`/`0.125 kg` |
| 9 — totais derivados | `backend/tests/unit/domain/test_composition.py`; teste de composição HTTP |
| 10–12 — fronteira do core e nomes ingleses | `backend/tests/unit/domain/test_architecture.py`; inspeção dos modelos e rotas |
| 13–17 — health, endpoints, decimais e erros 422 | `backend/tests/api/test_compositions.py`, inclusive paths aninhados e OpenAPI |
| 18–22 — edição, idiomas, estados e matriz | `frontend/src/tests/App.test.tsx` e smoke de browser contra API real |
| 23 — teclado e ausência de overflow móvel | Vitest e `frontend/tests/test_browser_smoke.py` em 375×812/1280×800 |
| 24 — wheel instalada e mesma origem | `test_production_backend_serves_ui_assets_and_api_together` |
| 25–26 — roadmap e governança | `docs/specs.md`, template, validador e 35 testes de governança |
| 27 — gates completos | Gates locais aprovados na Etapa 10A; quatro jobs verdes no [run 49783085098](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49783085098) da PR #4. |

- [x] Verificar individualmente todos os critérios de `spec.md`.
  - Ação: executar a matriz de critérios documentada no relatório de verificação da PR.
  - Verificação: cada um dos 27 critérios possui evidência objetiva na matriz acima e na PR #4; `spec.md` registra o aceite após o run remoto verde. O commit final de documentação passará por nova CI antes do merge.
