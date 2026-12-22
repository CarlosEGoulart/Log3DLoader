# Matriz de aceite — SPEC 007

- **Issue:** [#15](https://github.com/CarlosEGoulart/Log3DLoader/issues/15)
- **PR:** [#16](https://github.com/CarlosEGoulart/Log3DLoader/pull/16), mergeada com `Closes #15` em `23702c6dfc4a17ba914224e35d8325d11a9c1dab`; issue #15 fechada como `completed`.
- **Estado:** Validada. Aceite local e CI verificados; quatro jobs verdes na SHA final `a4f2c99c777caeb68edf9f77e05ef96f9988b964` ([run 50862354513](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50862354513)).

| Critério de `spec.md` | Evidência | Estado |
|---|---|---|
| 1. Nome genérico, layout de 15 colunas, orientações, empilhamento e `Loading Order` | `backend/tests/unit/domain/test_export.py` (11 cenários), `backend/tests/api/test_export.py` (9 cenários), `test_export_downloads_deterministic_workbook_from_installed_wheel`: conteúdo XLSX real, aba `Cargo`, cabeçalho do container, 15 colunas, orientação canônica e `Loading Order` | Local passou |
| 2. Workbook byte a byte determinístico | Testes de domínio e API com intervalo >1 s, SHA-256 idêntico em dois downloads de browser da wheel com troca de idioma, metadados e ZIP estáveis em `backend/src/log3dloader/domain/export.py` | Local passou |
| 3. Sem dados operacionais específicos no workbook/núcleo | `test_no_operational_client_data_appears_in_the_workbook` e `test_domain_does_not_import_framework_or_oracle_dependencies`; nome fixo `load-plan.xlsx`, sem posições do solver no POST/browser | Local passou |
| 4. API binária OpenAPI, `422` estruturado, sem regressões | `backend/tests/api/test_export.py`, suíte backend 189/189, `test_export_rejects_invalid_draft_without_downloading` na wheel real | Local passou |
| 5. Frontend bilíngue e acessível em teclado e 375px | `frontend/src/tests/ExportPlanner.test.tsx`, Vitest 66/66; browser com Enter, troca `en`/`pt-BR`, download e erro acessível sem scroll horizontal em 375px e 1280px | Local passou |
| 6. Suítes, browser/wheel, lint, type-check, build, audit, validadores e CI | Backend **189/189**, Vitest **66/66**, browser/wheel **10/10**, governança **35/35**, lint/type-check/build OK, npm audit **0 vulnerabilidades**, validadores local/remoto OK, `git diff --check` OK e `git fsck --no-reflogs` sem erro de integridade (objetos dangling); quatro jobs (`validate`, `backend`, `frontend`, `integration`) verdes na SHA final `a4f2c99c777caeb68edf9f77e05ef96f9988b964` ([run 50862354513](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50862354513)) | Local e CI passaram |
| 7. Evidência REA com IDs e limites | [`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md): `ev_ae7b79268ac9f4d2d4694fca6582c46c4efa3b208e231ddc7375560ae812771e`, `ev_b779549921c2bc319ff3e3985d2e6bb1ff2986a4295ec489127dc92ff391f1ff`, `ev_131e06188c3702face450c34f3ddfe0ac93f42ef6f6af5b604cc0327763ffe99`, `ev_759958eefd46e29917056fc8b61b53a88c5a53dde8b3b7404c23f17ad6a1f127`, `ev_00002154a59853f84cf9448778c3deb046c524470e490b8d98fa56a9dcbdd6c3`; observado/inferido/desconhecido separados, busca negativa delimitada à página pública e bundle não reanalisado | Revisão focalizada passou com cobertura limitada |

Não atribuir observação de XLSX ao oracle: o formato é decisão própria do Log3DLoader. Os quatro checks da SHA final passaram antes do merge, e o fechamento da issue #15 foi confirmado depois dele.

Correção pós-merge: um advisory novo de `parse5` fez falhar o gate de audit da PR documental #17; `jsdom` foi atualizado para `^31.3.0` (com `parse5` corrigido). Localmente, `npm audit --audit-level=high` voltou a 0 vulnerabilidades, Vitest 66/66, lint, type-check e browser/wheel 10/10 passaram. A CI da correção ainda precisa ser reconfirmada na SHA publicada antes de mesclar a PR corretiva.
