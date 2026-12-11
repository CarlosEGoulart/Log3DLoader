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
- verificação final pelos critérios de aceite.

## 4. Obter aprovação

Apresente o escopo, as decisões, os riscos e os critérios de aceite. Somente após aprovação explícita marque a spec como `Em implementação` e execute o plano.

## 5. Executar com TDD

1. Escreva o teste que representa o critério de aceite.
2. Execute-o e confirme que falha pelo motivo esperado.
3. Implemente o mínimo necessário.
4. Execute o teste até passar.
5. Refatore sem alterar o comportamento.
6. Execute a suíte completa.

## 6. Verificar e publicar

1. Execute as tarefas em ordem e registre as evidências de verificação.
2. Execute o validador de specs, o validador remoto de issues e a suíte de testes.
3. Verifique cada critério de aceite individualmente.
4. Atualize `specs/README.md` para `Validada` somente após todas as verificações.
5. Abra uma PR vinculada à issue usando `Closes #N` no corpo ou título.
6. Após a merge, execute checkout de `main`, pull e confirme a árvore limpa.
7. Confirme que a issue foi fechada pelo merge da PR.

## 8. Avançar

Inicie somente a próxima especificação depois da merge, da atualização de `main` e do fechamento da issue anterior. A issue e a spec `002` não devem ser criadas antecipadamente.
