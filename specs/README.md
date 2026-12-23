# Especificações — Log3DLoader

<!-- log3dloader-repository: https://github.com/CarlosEGoulart/Log3DLoader -->

Este diretório é a fonte canônica das especificações materializadas do Log3DLoader. Cada especificação possui exatamente uma issue do GitHub e deve registrar o mesmo número e URL da issue em `spec.md`, `plan.md` e neste índice. O roadmap completo das capacidades previstas, inclusive as que ainda não possuem issue, está em [`docs/specs.md`](../docs/specs.md).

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
| 002 | [#3](https://github.com/CarlosEGoulart/Log3DLoader/issues/3) | [002-editor-cargas-containers](./002-editor-cargas-containers/) | Entregar o editor vertical inicial de cargas e containers com domínio, API e frontend | 001 | [spec.md](./002-editor-cargas-containers/spec.md) | [plan.md](./002-editor-cargas-containers/plan.md) | Validada |
| 003 | [#5](https://github.com/CarlosEGoulart/Log3DLoader/issues/5) | [003-validacao-fisica-composicao](./003-validacao-fisica-composicao/) | Validar placements físicos por peça com API e workspace bilíngue | 002 | [spec.md](./003-validacao-fisica-composicao/spec.md) | [plan.md](./003-validacao-fisica-composicao/plan.md) | Validada |
| 004 | [#9](https://github.com/CarlosEGoulart/Log3DLoader/issues/9) | [004-semantica-lifo-paradas](./004-semantica-lifo-paradas/) | Interpretar grupos de parada e diagnosticar dependências LIFO em domínio, API e workspace | 002, 003 | [spec.md](./004-semantica-lifo-paradas/spec.md) | [plan.md](./004-semantica-lifo-paradas/plan.md) | Validada |
| 005 | [#11](https://github.com/CarlosEGoulart/Log3DLoader/issues/11) | [005-solver-alocador-inicial](./005-solver-alocador-inicial/) | Distribuir peças em 1..N containers idênticos com solver determinístico e factível | 002, 003, 004 | [spec.md](./005-solver-alocador-inicial/spec.md) | [plan.md](./005-solver-alocador-inicial/plan.md) | Validada |
| 006 | [#13](https://github.com/CarlosEGoulart/Log3DLoader/issues/13) | [006-prova-do-minimo](./006-prova-do-minimo/) | Demonstrar o número mínimo de containers em cargas pequenas com `proven`/`not_proven` explícitos | 003, 005 | [spec.md](./006-prova-do-minimo/spec.md) | [plan.md](./006-prova-do-minimo/plan.md) | Validada |
| 007 | [#15](https://github.com/CarlosEGoulart/Log3DLoader/issues/15) | [007-exportacao-load-plan](./007-exportacao-load-plan/) | Exportar o plano atual como `load-plan.xlsx` determinístico com estrutura PDA1006-like | 002 | [spec.md](./007-exportacao-load-plan/spec.md) | [plan.md](./007-exportacao-load-plan/plan.md) | Validada |
| 008 | [#18](https://github.com/CarlosEGoulart/Log3DLoader/issues/18) | [008-importacao-load-plan](./008-importacao-load-plan/) | Importar `load-plan.xlsx` com validação por célula, preview e aplicação explícita | 002, 007 | [spec.md](./008-importacao-load-plan/spec.md) | [plan.md](./008-importacao-load-plan/plan.md) | Validada |
| 009 | [#20](https://github.com/CarlosEGoulart/Log3DLoader/issues/20) | [009-gerencia-planos-persistidos](./009-gerencia-planos-persistidos/) | Persistir planos em SQLite local com API CRUD e biblioteca integrada ao editor | 002 | [spec.md](./009-gerencia-planos-persistidos/spec.md) | [plan.md](./009-gerencia-planos-persistidos/plan.md) | Em implementação |

## Regras do índice

- Não criar placeholder ou issue para uma spec cujo trabalho ainda não foi definido.
- O número e a URL da issue devem coincidir nos três documentos da especificação.
- Uma issue não pode ser reutilizada por outra especificação.
- Uma especificação só pode ser marcada como `Validada` depois da verificação de todos os critérios de aceite.
- O roadmap `docs/specs.md` não materializa specs nem reserva issues; ele orienta a seleção da próxima capacidade após o encerramento da spec atual.
- Cada spec, exceto a bootstrap `001`, é uma vertical slice que inclui o frontend executável correspondente e seu plano de execução.
