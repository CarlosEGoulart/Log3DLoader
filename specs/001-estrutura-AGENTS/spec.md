# Especificação 001 — Estrutura AGENTS, fluxo SDD e skill REA

## Rastreabilidade

- **Issue:** [#1](https://github.com/CarlosEGoulart/Log3DLoader/issues/1)
- **Estado:** Validada

## Objetivo

Estabelecer a base reutilizável do Log3DLoader para desenvolvimento orientado por especificações (SDD) e testes (TDD), com rastreabilidade obrigatória entre cada especificação e exatamente uma issue canônica do GitHub.

## Contexto

O repositório inicia sem commits, estrutura de governança ou aplicação. A issue `#1` foi manualmente definida como exceção única de bootstrap, porque ainda não existia o processo de criação e rastreabilidade que ela própria estabelece. Depois de criada, ela segue integralmente as regras de consistência e encerramento.

## Dependências

Nenhuma. Esta é a especificação raiz do repositório.

## Escopo

- Definir `AGENTS.md` como governança permanente do repositório.
- Definir `.agents/fluxo-sdd.md` com entrevista, aprovação, TDD, validação, PR e encerramento.
- Disponibilizar templates reutilizáveis de `spec.md` e `plan.md`.
- Implementar e testar o validador da regra de uma issue por especificação.
- Implementar e testar o utilitário idempotente de criação ou reutilização de issue.
- Importar a skill REA no projeto com licença, proveniência e verificação de integridade.
- Criar o índice de especificações e esta primeira especificação real.

## Fora de escopo

- Criar placeholder, issue ou spec para a especificação `002`.
- Implementar solver de composição, visualizador 3D, API, PDF, interface web ou persistência.
- Integrar ou alterar `SCRIPTS_P2P`, ERP ou fluxos operacionais da Millpar.
- Copiar regras operacionais internas da Millpar para o núcleo reutilizável.
- Registrar ou instalar o servidor MCP REA e mecanismos de análise.

## Entradas

- Regras de SDD/TDD discutidas com o usuário.
- Decisão de usar uma issue canônica do GitHub por especificação.
- Skill REA versão 42 disponível no ambiente pessoal do agente.
- Repositório Git remoto `CarlosEGoulart/Log3DLoader`.

## Saídas

- `AGENTS.md`.
- `.agents/fluxo-sdd.md` e `.agents/README.md`.
- `.agents/templates/spec-template.md` e `.agents/templates/plan-template.md`.
- `.agents/scripts/validate_specs.py`.
- `.agents/scripts/validate_issue_links.py`.
- `.agents/scripts/create_spec_issue.py`.
- Testes automatizados da governança e da skill.
- `.agents/skills/reverse-engineer-anything/` com arquivos originais, licença e proveniência.
- `specs/README.md`, `specs/001-estrutura-AGENTS/spec.md` e `specs/001-estrutura-AGENTS/plan.md`.

## Requisitos funcionais

### RF-01 — Governança permanente

`AGENTS.md` deve definir leitura obrigatória, uma spec ativa por vez, entrevista e aprovação antes da implementação, TDD, preservação de dados e alterações do usuário, e sincronização da branch principal.

### RF-02 — Uma issue por especificação

Toda especificação deve possuir exatamente uma issue canônica. A issue deve ser criada antes da spec e o mesmo número e URL devem constar em `spec.md`, `plan.md` e `specs/README.md`.

### RF-03 — Validação determinística

O validador deve rejeitar:

- spec sem `spec.md` ou `plan.md`;
- referência de issue ausente, ambígua ou malformada;
- número ou URL divergentes entre os documentos;
- URL pertencente a outro repositório;
- issue reutilizada por outra especificação;
- especificação ausente ou divergente no índice.

### RF-04 — Verificação remota da issue

O validador remoto deve confirmar que cada issue referenciada existe no GitHub, que seu título começa com `[SPEC NNN]` e que seu corpo contém o marcador estável da spec.

### RF-05 — Criação idempotente de issue

O utilitário deve reutilizar uma issue existente pelo marcador estável ou título canônico e criar uma issue com título `[SPEC NNN]`, marcador, escopo e critérios de aceite quando não existir.

### RF-06 — Lifecycle SDD

O fluxo deve distinguir preparação da rastreabilidade, entrevista, revisão, aprovação, execução TDD, verificação, PR, merge, atualização de `main` e encerramento.

### RF-07 — Skill REA portátil

A skill deve estar disponível no projeto, manter os arquivos originais, declarar licença e proveniência, não conter caminho absoluto da máquina atual e ser detectável pelo OpenCode no diretório do projeto.

### RF-08 — Ausência de placeholders

O repositório não deve conter issue ou spec para a próxima etapa enquanto seu escopo real não estiver definido, investigado e aprovado.

## Regras confirmadas

- O projeto será uma aplicação web full-stack, com API própria e componentes de solver, visualização 3D e PDF.
- O núcleo será reutilizável e sem ERP ou dependência operacional do Cargoloader.
- A API do Cargoloader será oracle comparativo em desenvolvimento, nunca dependência de produção.
- Regras internas de skid, margens e operação da Millpar não farão parte do núcleo.
- Toda spec futura será criada somente depois de definido o trabalho correspondente.
- A issue da spec `001` é uma exceção manual única e não cria precedente.

## Propostas técnicas

- Python da biblioteca padrão para automação local de specs e issues.
- `unittest` para TDD sem dependências externas no bootstrap.
- `.agents/skills/` como fonte de skills de projeto compatível com o OpenCode V2.

## Decisões pendentes

Nenhuma para esta especificação.

## Perguntas em aberto

Nenhuma para esta especificação.

## Critérios de aceite

- [x] `AGENTS.md` exige exatamente uma issue canônica por especificação e proíbe placeholders antecipados.
- [x] A URL e o número da issue `#1` coincidem em `spec.md`, `plan.md` e `specs/README.md`.
- [x] O validador possui testes para ausência, divergência, reuso e repositório incorreto.
- [x] O utilitário de issue possui testes para criação, idempotência e marcador estável.
- [x] Os testes automatizados da governança, da skill e da verificação remota passam.
- [x] Os sete arquivos originais da skill são byte a byte idênticos à origem.
- [x] A skill contém licença MIT e manifesto SHA-256 verificável.
- [x] A skill não contém caminho absoluto específico da máquina atual.
- [x] A suíte e os validadores local e remoto passam contra a árvore real do repositório.
- [x] O workflow de CI executa o validador local, a suíte e o validador remoto em toda PR.
- [x] Não existe issue ou spec placeholder para a especificação `002`.
