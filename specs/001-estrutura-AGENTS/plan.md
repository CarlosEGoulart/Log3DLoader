# Plano de execução — 001

## Rastreabilidade

- **Issue:** [#1](https://github.com/CarlosEGoulart/Log3DLoader/issues/1)
- **Especificação:** `specs/001-estrutura-AGENTS/spec.md`

## Pré-requisitos

- Repositório Git inicializado e remote `origin` configurado.
- Issue manual `#1` criada e verificada no GitHub.
- Branch `feat/001-governance-bootstrap` criada a partir do estado inicial de `main`.

## Dependências

Nenhuma.

## Estratégia de testes

A implementação seguiu TDD com `unittest` e Python da biblioteca padrão:

1. Escrever primeiro os testes dos requisitos de rastreabilidade, criação idempotente de issue e integridade da skill.
2. Executar a suíte e confirmar falhas causadas pela ausência das implementações.
3. Implementar o comportamento mínimo.
4. Executar a suíte até que todos os testes passassem.
5. Refatorar somente os testes/auxiliares que divergiam do contrato real, sem reduzir os requisitos.
6. Validar a árvore real, a issue real e a cópia byte a byte da skill.

## Etapa 1 — Issue e branch

- [x] Verificar que o repositório remoto aceitava issues e não possuía issue duplicada.
  - Ação: consultar a API do GitHub e criar a issue manual com marcador `log3dloader-spec-id: 001`.
  - Verificação: `https://github.com/CarlosEGoulart/Log3DLoader/issues/1` foi relida pela API com título e marcador corretos.
- [x] Criar branch específica de trabalho.
  - Ação: executar `git switch -c feat/001-governance-bootstrap` antes do primeiro commit.
  - Verificação: `git branch --show-current` retornou `feat/001-governance-bootstrap`.

## Etapa 2 — Testes

- [x] Escrever testes do validador de specs.
  - Ação: cobrir spec/plan ausentes, issue ausente, divergências, URL inválida, reuso e índice.
  - Verificação: a primeira execução falhou por ausência de `validate_specs.py`, como esperado na fase RED.
- [x] Escrever testes do utilitário de criação idempotente de issue.
  - Ação: cobrir corpo, marcador, descoberta e criação/reuso.
  - Verificação: a primeira execução falhou por ausência de `create_spec_issue.py`, como esperado na fase RED.
- [x] Escrever testes da integridade da skill.
  - Ação: cobrir inventário, frontmatter, caminhos absolutos, links, hashes e licença.
  - Verificação: a primeira execução falhou porque a skill ainda não existia no projeto, como esperado na fase RED.

## Etapa 3 — Implementação mínima

- [x] Implementar o validador determinístico.
  - Ação: criar `.agents/scripts/validate_specs.py` com biblioteca padrão e CLI.
  - Verificação: os casos válidos e inválidos do validador passaram.
- [x] Implementar a verificação remota das issues.
  - Ação: criar `.agents/scripts/validate_issue_links.py` para confirmar existência, título e marcador da issue no GitHub.
  - Verificação: cinco testes do verificador remoto passaram e a issue real `#1` foi validada.
- [x] Implementar o utilitário idempotente de issue.
  - Ação: criar `.agents/scripts/create_spec_issue.py` com GitHub API, fallback seguro de credencial e descoberta por marcador/título.
  - Verificação: testes unitários passaram e a execução contra o GitHub reutilizou a issue `#1` sem criar outra.
- [x] Importar a skill REA e sua documentação de proveniência.
  - Ação: copiar os sete arquivos originais e acrescentar `LICENSE` e `SOURCE.md`.
  - Verificação: comparação SHA-256/bit a bit entre origem e destino retornou `7/7` arquivos idênticos.

## Etapa 4 — Refatoração

- [x] Alinhar mocks e parsers ao contrato real, sem reduzir critérios.
  - Ação: reconhecer query de listagem, separar âncoras de links e aceitar o formato tabular do manifesto.
  - Verificação: a suíte completa passou após a correção dos quatro desvios encontrados.
- [x] Documentar a governança e os templates.
  - Ação: criar `AGENTS.md`, `.agents/fluxo-sdd.md`, `.agents/README.md` e templates.
  - Verificação: revisão dos links e execução dos comandos documentados.

## Etapa 5 — Verificação integrada

- [x] Executar a suíte automatizada completa.
  - Ação: `python -X utf8 -m unittest discover -s .agents/tests -p "test_*.py" -v`.
  - Verificação: `27` testes executados e resultado `OK`.
- [x] Executar os validadores contra a árvore real e o GitHub.
  - Ação: `python .agents/scripts/validate_specs.py --root .` e `python -X utf8 .agents/scripts/validate_issue_links.py --root .`.
  - Verificação: ambos retornaram `OK`.
- [x] Configurar a verificação obrigatória da governança em CI.
  - Ação: criar `.github/workflows/spec-governance.yml` com checkout, Python 3.13, validador local, suíte e validador remoto.
  - Verificação: workflow revisado para ler as issues com permissão mínima `issues: read`.
- [x] Confirmar ausência da spec `002` e de placeholders.
  - Ação: listar `specs/` e consultar issues do repositório.
  - Verificação: somente `001-estrutura-AGENTS` existe e a única issue é a `#1`.
- [x] Confirmar a detecção da skill pelo OpenCode no projeto.
  - Ação: manter `SKILL.md` em `.agents/skills/reverse-engineer-anything/`, formato de fonte de projeto compatível com OpenCode V2.
  - Verificação: caminho, frontmatter, ID e links relativos validados pelos testes.

## Verificação final pelos critérios de aceite

- [x] Verificar individualmente todos os critérios de `spec.md`.
  - Ação: confrontar a suíte, o validador, os hashes, a issue real e a árvore Git.
  - Verificação: todos os critérios estão marcados e a especificação pode assumir o estado `Validada`.
