# Especificações — Log3DLoader

<!-- log3dloader-repository: https://github.com/CarlosEGoulart/Log3DLoader -->

Este diretório é a fonte canônica das especificações do Log3DLoader. Cada especificação possui exatamente uma issue do GitHub e deve registrar o mesmo número e URL da issue em `spec.md`, `plan.md` e neste índice.

## Estados

- **Rascunho**: criada, sem entrevista concluída.
- **Em refinamento**: entrevista em andamento.
- **Aprovada**: escopo, plano e critérios aprovados para implementação.
- **Em implementação**: execução TDD autorizada e em andamento.
- **Validada**: todos os critérios de aceite foram verificados.

## Índice

| # | Issue | Especificação | Objetivo | Dependências | spec.md | plan.md | Estado |
|---|-------|---------------|----------|--------------|---------|---------|-------|
| 001 | [#1](https://github.com/CarlosEGoulart/Log3DLoader/issues/1) | [001-estrutura-AGENTS](./001-estrutura-AGENTS/) | Estabelecer a governança SDD/TDD, a rastreabilidade por issue e a skill REA portátil | — | [spec.md](./001-estrutura-AGENTS/spec.md) | [plan.md](./001-estrutura-AGENTS/plan.md) | Validada |

## Regras do índice

- Não criar placeholder ou issue para uma spec cujo trabalho ainda não foi definido.
- O número e a URL da issue devem coincidir nos três documentos da especificação.
- Uma issue não pode ser reutilizada por outra especificação.
- Uma especificação só pode ser marcada como `Validada` depois da verificação de todos os critérios de aceite.
