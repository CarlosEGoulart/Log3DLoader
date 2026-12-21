# Matriz de aceite — SPEC 006

- **Issue:** [#13](https://github.com/CarlosEGoulart/Log3DLoader/issues/13)
- **PR:** [#14](https://github.com/CarlosEGoulart/Log3DLoader/pull/14), draft com `Closes #13` (sem merge).
- **Estado:** oito critérios verificados localmente; quatro jobs da CI passaram na SHA `f43db5fd78521f7a1b3fcd8b84f3f15bd1b7ef05` ([run 50808891699](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50808891699)). O commit documental que registra o aceite requer CI verde na SHA final antes do merge.

| Critério de `spec.md` | Evidência | Estado |
|---|---|---|
| 1. Mínimo demonstrado no benchmark; demais casos `not_proven` com explicação | `backend/tests/unit/domain/test_packing_proof.py`, `backend/tests/api/test_packing_proof.py`, `frontend/src/tests/PackingWorkspace.test.tsx`; browser `test_packing_proof_matches_installed_wheel_in_both_viewports_and_locales` | Local passou |
| 2. Reprodutibilidade `proven`/`not_proven` | Testes de permutação e repetição no domínio e API; budget determinístico | Local passou |
| 3. Conservação de peças/peso e factibilidade da `003` | Suíte de domínio e regressão de validação física, API e browser com wheel real | Local passou |
| 4. Budget respeitado e fallback sem erro | Testes de orçamento esgotado/inválido e `explored <= budget` em domínio/API; cenário browser com 13 peças | Local passou |
| 5. Extensão OpenAPI sem quebrar `002`–`005` | `backend/tests/api/test_packing_proof.py` e suíte backend completa | Local passou |
| 6. Frontend bilíngue, acessível e responsivo com budget/explicação | `PackingWorkspace.test.tsx` e cenário browser em 375/1280 px com troca de idioma sem nova requisição | Local passou |
| 7. Suítes, audit, validadores e CI | Backend **169 OK**; Vitest **60 OK**; browser/wheel **8 OK**; governança **35 OK**; lint/type-check/build OK; `npm audit --audit-level=high`: 0 vulnerabilidades; `validate_specs.py` e `validate_issue_links.py` OK; `git diff --check` OK; `git fsck --no-reflogs`: apenas objetos pendentes, nenhum erro de integridade. CI `validate`, `backend`, `frontend`, `integration`: [run 50808891699](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/50808891699) verde em `f43db5f` | Local e CI passaram; reconfirmar último commit documental |
| 8. Evidência REA com IDs, limites e distinção observado/inferido/desconhecido | [`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md): `ev_0c03d3c4693fe690708b954e162322276fb7d31e021b3664c85eefe9b17e86d2` e `ev_fde4d853cf801aaccfd34155f482503ba9365a77f896e00bb3207530b91ba7b0` verificam os **limites declarados na documentação pública** e a ausência de veredicto de prova na amostra acessível, não ausência universal ou resposta da API; análise do bundle parcial e incertezas de runtime declaradas | Revisão REA focalizada passou, com cobertura restrita |

O aceite técnico está verificado; não fazer merge até os quatro checks da SHA **final** passarem. Registrar merge e fechamento da issue #13 após a PR, sem atribuir ao REA observações de runtime que ele não cobriu.
