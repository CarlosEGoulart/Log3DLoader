# Matriz de aceite — SPEC 006

- **Issue:** [#13](https://github.com/CarlosEGoulart/Log3DLoader/issues/13)
- **PR:** [#14](https://github.com/CarlosEGoulart/Log3DLoader/pull/14), draft com `Closes #13` (sem merge).
- **Estado:** verificação local executada; quatro jobs da CI passaram na SHA `ff818c53ee516455f471998fddc1f1880d48fde8` ([run 50807887904](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50807887904)). A revisão documental da evidência REA exige nova CI na SHA final antes do merge.

| Critério de `spec.md` | Evidência | Estado |
|---|---|---|
| 1. Mínimo demonstrado no benchmark; demais casos `not_proven` com explicação | `backend/tests/unit/domain/test_packing_proof.py`, `backend/tests/api/test_packing_proof.py`, `frontend/src/tests/PackingWorkspace.test.tsx`; browser `test_packing_proof_matches_installed_wheel_in_both_viewports_and_locales` | Local passou |
| 2. Reprodutibilidade `proven`/`not_proven` | Testes de permutação e repetição no domínio e API; budget determinístico | Local passou |
| 3. Conservação de peças/peso e factibilidade da `003` | Suíte de domínio e regressão de validação física, API e browser com wheel real | Local passou |
| 4. Budget respeitado e fallback sem erro | Testes de orçamento esgotado/inválido e `explored <= budget` em domínio/API; cenário browser com 13 peças | Local passou |
| 5. Extensão OpenAPI sem quebrar `002`–`005` | `backend/tests/api/test_packing_proof.py` e suíte backend completa | Local passou |
| 6. Frontend bilíngue, acessível e responsivo com budget/explicação | `PackingWorkspace.test.tsx` e cenário browser em 375/1280 px com troca de idioma sem nova requisição | Local passou |
| 7. Suítes, audit, validadores e CI | Backend **169 OK**; Vitest **60 OK**; browser/wheel **8 OK**; governança **35 OK**; lint/type-check/build OK; `npm audit --audit-level=high`: 0 vulnerabilidades; `validate_specs.py` e `validate_issue_links.py` OK; `git diff --check` OK; `git fsck --no-reflogs`: apenas objetos pendentes, nenhum erro de integridade. CI `validate`, `backend`, `frontend`, `integration`: [run 50807887904](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50807887904) verde em `ff818c5` | Local e CI da SHA anterior passaram; SHA final pendente |
| 8. Evidência REA com IDs, limites e distinção observado/inferido/desconhecido | [`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md): `ev_0c03d3c4693fe690708b954e162322276fb7d31e021b3664c85eefe9b17e86d2` e `ev_fde4d853cf801aaccfd34155f482503ba9365a77f896e00bb3207530b91ba7b0` verificam os **limites declarados na documentação pública** e a ausência de veredicto de prova na amostra acessível, não ausência universal ou resposta da API; análise do bundle parcial e incertezas de runtime declaradas | Revisão REA focalizada passou, com cobertura restrita |

Não marcar a SPEC 006 como `Validada`, não fazer merge nem fechar a issue antes dos critérios pendentes e da CI verde na SHA final.
