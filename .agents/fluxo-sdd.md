# Fluxo SDD — Uma issue e uma especificação por vez

Este procedimento governa o ciclo de vida de cada especificação em `specs/NNN-nome/`. A issue da spec `001` é a única exceção manual de bootstrap; todas as demais usam este fluxo integralmente.

## 1. Preparar a rastreabilidade

1. Defina o objetivo real da especificação; não crie placeholders.
2. Verifique se já existe issue para o identificador da spec.
3. Crie a issue com o utilitário `.agents/scripts/create_spec_issue.py` ou pela interface do GitHub.
4. Use o título `[SPEC NNN] Título` e inclua `<!-- log3dloader-spec-id: NNN -->`.
5. Registre o mesmo número e URL retornados em `spec.md`, `plan.md` e `specs/README.md`.
6. Execute o validador local antes de aprovar ou implementar.
7. Confirme a issue no GitHub com `.agents/scripts/validate_issue_links.py`.

Uma issue existente deve ser reutilizada; nunca crie duplicatas e nunca reutilize uma issue para outra spec.

## 2. Entrevista guiada

1. Leia a spec, o plano e as especificações dependentes.
2. Faça até três perguntas por rodada, priorizando escopo, implementação e critérios de aceite.
3. Reaproveite decisões registradas e não reabra pontos fechados sem motivo.
4. Registre respostas como regra confirmada, proposta técnica ou decisão pendente.
5. Mantenha a spec em `Rascunho` ou `Em refinamento` durante a entrevista.

## 3. Revisar a especificação

`spec.md` deve conter:

- identificação e rastreabilidade da issue;
- objetivo, contexto e dependências;
- escopo e fora de escopo;
- entradas e saídas;
- requisitos funcionais;
- regras confirmadas, propostas e pendências;
- perguntas em aberto;
- critérios de aceite verificáveis.

`plan.md` deve conter:

- a mesma rastreabilidade da issue;
- pré-requisitos e dependências;
- estratégia de testes;
- etapas ordenadas em checklist;
- ação concreta e forma de verificação por tarefa;
- componentes e arquivos esperados;
- estratégia de commits atômicos por etapa;
- plano de execução frontend da própria vertical slice;
- verificação final pelos critérios de aceite.

## 3.1 Planejar a vertical slice

Cada especificação, exceto a bootstrap `001`, deve entregar a própria capacidade de ponta a ponta:

1. domínio e regras necessários;
2. backend e API quando aplicáveis;
3. interface frontend executável e integrada;
4. estados de loading, vazio, sucesso e erro;
5. internacionalização `en`/`pt-BR`;
6. acessibilidade e responsividade;
7. testes das camadas backend e frontend;
8. lint, type-check, build e CI das duas camadas.

O `plan.md` deve conter uma seção `Plano de execução frontend` com jornada do usuário, telas e componentes, estados, contrato com a API, internacionalização, acessibilidade e responsividade, testes frontend, type-check/lint/build e critérios visuais e funcionais. Também deve conter uma seção `Estratégia de commits` que associe cada etapa concluída a um commit atômico, proíba o uso de `git add -A` e determine a atualização do checklist somente após a verificação. Uma spec posterior pode evoluir uma tela existente, mas não pode adiar a primeira versão funcional da interface que pertence à sua própria capacidade.

## 4. Obter aprovação

Apresente o escopo, as decisões, os riscos e os critérios de aceite. Somente após aprovação explícita marque a spec como `Em implementação` e execute o plano.

## 5. Executar com TDD

1. Escreva o teste que representa o critério de aceite.
2. Execute-o e confirme que falha pelo motivo esperado.
3. Implemente o mínimo necessário.
4. Execute o teste até passar.
5. Refatore sem alterar o comportamento.
6. Execute a suíte completa.
7. Conclua e verifique uma etapa do plano por vez e crie um commit atômico com caminhos explícitos; nunca agrupe etapas não concluídas com `git add -A`.

## 6. Verificar e publicar

1. Execute as tarefas em ordem e registre as evidências de verificação.
2. Execute o validador de specs, o validador remoto de issues e a suíte de testes.
3. Verifique cada critério de aceite individualmente.
4. Atualize `specs/README.md` para `Validada` somente após todas as verificações.
5. Execute a suíte backend, a suíte frontend, lint, type-check e build aplicáveis à spec.
6. Abra uma PR vinculada à issue usando `Closes #N` no corpo ou título.
7. Após a merge, execute checkout de `main`, pull e confirme a árvore limpa.
8. Confirme que a issue foi fechada pelo merge da PR.

## 7. Avançar

1. Depois da merge, execute checkout de `main`, pull e confirme que a árvore está limpa.
2. Consulte `docs/specs.md` e escolha a primeira capacidade **Planejada** cujas dependências estejam **Validadas**.
3. Atualize o estado da spec concluída no roadmap e no índice canônico.
4. Inicie a entrevista guiada da capacidade escolhida; não crie issue, `spec.md` ou `plan.md` antes da aprovação explícita.
5. Após a aprovação, crie a issue real e execute o ciclo SDD integral para aquela capacidade.

O roadmap é contexto e lista de trabalho, não um mecanismo de criação antecipada. Uma issue e uma spec podem existir somente depois de definido e aprovado o trabalho correspondente.
