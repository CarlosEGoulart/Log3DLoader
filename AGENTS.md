# AGENTS.md — Log3DLoader

Este arquivo reúne as regras obrigatórias para qualquer agente que altere este repositório. Leia-o antes de agir, junto com `specs/README.md`, `.agents/fluxo-sdd.md` e os arquivos `spec.md` e `plan.md` da especificação ativa.

## Regras de trabalho

1. **Ler antes de agir**: leia o índice das especificações, o fluxo SDD e a especificação ativa antes de qualquer alteração.
2. **Uma especificação por vez**: apenas uma especificação pode estar em implementação; respeite as dependências declaradas em `specs/README.md`.
3. **Uma issue por especificação**: toda especificação deve ter exatamente uma issue canônica no GitHub. Nenhuma implementação pode começar antes de a issue existir.
4. **Issue criada antes da spec**: crie a issue antes de instanciar o respectivo `spec.md` e `plan.md`.
5. **Rastreabilidade idêntica**: após criar a issue, registre o mesmo número e a mesma URL em `spec.md`, `plan.md` e `specs/README.md`.
6. **Uma issue, uma spec**: uma issue não pode ser reutilizada por outra especificação. Se o escopo for dividido, crie outra spec e outra issue.
7. **Sem placeholders antecipados**: não crie specs vazias ou issues reservadas sem escopo real e aprovado.
8. **Refinar antes de implementar**: conduza a entrevista guiada e obtenha aprovação explícita do plano antes da implementação.
9. **TDD obrigatório**: transforme critérios de aceite em testes, confirme a falha esperada, implemente o mínimo, refatore e execute a suíte completa.
10. **Verificar antes de marcar**: marque uma tarefa de `plan.md` como concluída somente depois de executar sua verificação e registre a evidência.
11. **Issue fechada pela PR**: uma especificação é encerrada pela merge da sua PR; a issue só é fechada depois de todos os critérios serem verificados.
12. **Sincronizar antes de avançar**: após a merge, execute checkout de `main`, pull e confirme que a árvore está limpa antes de iniciar a próxima especificação.
13. **Consultar o roadmap**: após encerrar uma spec e sua issue, consulte `docs/specs.md` e escolha a primeira capacidade planejada cujas dependências estejam validadas. Atualize o estado no roadmap; não crie issues ou specs futuras antecipadamente.
14. **Vertical slice completa**: cada spec, exceto a bootstrap `001`, deve incluir o domínio, backend/API necessários, o frontend executável correspondente, integração real, testes das duas camadas e CI. Não adie a primeira versão funcional da tela de uma capacidade para uma spec posterior.
15. **Plano frontend obrigatório**: todo novo `plan.md` deve conter a seção `Plano de execução frontend` com jornada, telas, estados, contrato com a API, internacionalização, acessibilidade, testes, lint/type-check/build e critérios visuais e funcionais.
16. **Commits atômicos por etapa**: cada etapa concluída de `plan.md` corresponde a um commit com escopo explícito. Nunca use `git add -A` para misturar etapas; revise o índice antes do commit e só marque o checklist depois da verificação respective.

## Escopo e reutilização

- O núcleo do Log3DLoader é reutilizável e independente de ERP, TOTVS, TSW, CEA3022, CDA1022, PDA1006 e processos operacionais da Millpar.
- Regras específicas de cliente, margens, interpretation de A/B, diretórios e nomenclaturas operacionais pertencem a adaptadores externos, nunca ao núcleo.
- Não altere `SCRIPTS_P2P` nem integrações externas dentro de uma especificação sem escopo e aprovação explícitos.
- O projeto deve oferecer aplicação web, API, solver, visualização 3D e PDF próprios; serviços externos podem servir apenas como oracle de comparação.
- Mantenha credenciais, dados operacionais e artefatos sensíveis fora do Git.

## Engenharia reversa e evidências

- Use a skill local `.agents/skills/reverse-engineer-anything` quando uma afirmação depender de artefato shipped, comportamento de runtime, decompilação ou comparação não estabelecida pelo código-fonte.
- Para arquitetura de um repositório-fonte completo, use as ferramentas ordinárias do repositório e não execute preparação do REA sem necessidade.
- A instalação da skill não registra o MCP do REA nem instala mecanismos de análise.
- Diferencie explicitamente **observado**, **inferido** e **desconhecido**.
- Cite os Evidence IDs do REA e preserve limitações e cobertura incompleta.
- Não afirme que análise estática observou execução.

## Validação da governança

Antes de concluir uma especificação, execute:

```powershell
python .agents/scripts/validate_specs.py --root .
python -X utf8 -m unittest discover -s .agents/tests -p "test_*.py" -v
python -X utf8 .agents/scripts/validate_issue_links.py --root .
```

A verificação remota exige autenticação do GitHub por `GH_TOKEN`, `GITHUB_TOKEN` ou Git Credential Manager. A implementação só pode ser encerrada quando a suíte, os validadores local e remoto passarem e os critérios de `spec.md` estiverem verificados.

## Estados das especificações

Consulte `specs/README.md`. Os estados possíveis são **Rascunho**, **Em refinamento**, **Aprovada**, **Em implementação** e **Validada**. Somente uma especificação com todos os critérios de aceite verificados pode ser marcada como `Validada`.

## Exceção de bootstrap

A issue da spec `001-estrutura-AGENTS` foi manualmente definida como exceção única, porque ainda não existia o processo de criação e rastreabilidade que ela própria estabelece. Depois de criada, ela segue as mesmas regras de consistência e encerramento. Essa exceção não se aplica a nenhuma spec posterior.
