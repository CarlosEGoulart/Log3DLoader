# `.agents` — governança do Log3DLoader

Este diretório contém as instruções e ferramentas reutilizáveis do ciclo de desenvolvimento.

## Estrutura

- `fluxo-sdd.md`: procedimento de entrevista, aprovação, TDD, validação, PR e encerramento.
- `templates/spec-template.md`: modelo obrigatório de especificação.
- `templates/plan-template.md`: modelo obrigatório do plano executável.
- `scripts/validate_specs.py`: valida a issue única, a rastreabilidade entre índice, spec e plan, o plano frontend e a estratégia de commits atômicos.
- `scripts/validate_issue_links.py`: confirma no GitHub que a issue referenciada existe e identifica a spec pelo título e marcador.
- `scripts/create_spec_issue.py`: cria ou reutiliza idempotentemente a issue canônica de uma spec.
- `tests/`: testes do mecanismo de governança e da skill importada.
- `skills/reverse-engineer-anything/`: instruções portáteis para investigations com REA.

## Uso rápido

```powershell
python .agents/scripts/validate_specs.py --root .
python -X utf8 -m unittest discover -s .agents/tests -p "test_*.py" -v
python -X utf8 .agents/scripts/validate_issue_links.py --root .
```

A skill REA é instalada como arquivo do projeto; ela não conecta automaticamente o servidor MCP nem instala mecanismos externos.
