# Matriz de aceite — SPEC 003

- **Issue:** [#5](https://github.com/CarlosEGoulart/Log3DLoader/issues/5)
- **PR:** [#6](https://github.com/CarlosEGoulart/Log3DLoader/pull/6), `Closes #5`
- **Estado desta matriz:** verificações locais completas; CI de código [49853258520](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49853258520) verde na SHA `3a3520e`, CI documental [49853702731](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49853702731) verde em `d8e44f1` e [49854197403](https://github.com/CarlosEGoulart/Log3DLoader/actions/runs/49854197403) verde em `73834051040f3aaf36df910bfb557b2e06cdb1ec`. Os quatro jobs (`validate`, `backend`, `frontend`, `integration`) passaram nas três execuções; confirmar também a SHA desta última atualização documental antes do merge. Esta matriz não atribui às evidências REA regras físicas próprias do projeto.

| Critério de `spec.md` (ordem) | Evidência executada | Resultado local |
|---|---|---|
| 1. Identidade, ausência, duplicata, referência inválida | `test_quantity_expands_to_individual_refs_without_mutation`, `test_duplicate_unknown_and_out_of_range_placements_are_diagnostic` | Passou |
| 2. Orientação permitida e seis extents | `test_orientation_uses_all_six_canonical_extents`, `test_canonical_but_disallowed_orientation_is_a_violation` | Passou |
| 3. Bounds exatos/negativos/excedentes | `test_exact_container_edges_are_valid_and_negative_or_exceeding_axes_fail` | Passou |
| 4. Colisão positiva vs. contato | `test_positive_volume_intersection_collides_but_touching_does_not`; 300 peças separadas em `test_separated_pieces_do_not_require_all_pair_collision_checks` | Passou |
| 5. Payload individual/total, inclusive não alocado | `test_payload_exact_limit_is_valid`, `test_single_piece_and_total_overload_have_distinct_codes`, `test_total_payload_includes_unplaced_pieces` | Passou |
| 6. Piso, suporte único/múltiplo e lacunas X/Y | `test_floor_does_not_require_support_or_stacking_permissions`, `test_fully_supported_above_one_piece_is_valid`, `test_two_adjacent_supports_cover_full_base_without_double_counting`, `test_gap_between_supports_invalidates_elevated_piece`, `test_partial_footprint_in_y_is_not_full_support` | Passou |
| 7. Flags independentes de empilhamento | `test_stacking_permissions_are_independent_for_direct_contact` | Passou |
| 8. Suporte ausente/duplicado/self/ciclo | `test_missing_duplicate_and_self_supports_are_reported`, `test_cycle_is_reported_despite_impossible_geometric_contact`, `test_missing_wrong_height_or_nonoverlapping_support_is_diagnostic` | Passou |
| 9. Vazio válido, peça não alocada inválida | `test_empty_draft_is_valid_with_zero_totals`, `test_quantity_expands_to_individual_refs_without_mutation`, `test_empty_composition_is_valid_with_zero_totals`, `test_missing_piece_is_a_200_violation_and_does_not_lose_total_weight` | Passou |
| 10. Violations ordenadas, inglesas e com refs | `test_report_is_stable_under_permutation_with_multi_piece_collisions`, `test_violation_contract_has_english_reason_field_piece_and_related_refs`, `test_support_order_does_not_change_canonical_response` | Passou |
| 11. OpenAPI e `200` físico/`422` de formato sem regressão | `test_openapi_documents_request_response_and_structured_422`, `test_request_schema_errors_include_nested_field_paths_and_values`, `test_previous_health_template_and_composition_routes_are_unchanged` | Passou |
| 12. cm/kg numéricos, mm inteiros, decimais string | `test_valid_placements_return_canonical_totals_and_oriented_dimensions`, `test_fractional_cm_and_kg_are_exact_and_positions_remain_integer`; `test_compositions.py` | Passou |
| 13. Workspace, tabela/diagnósticos/2D e i18n | `PhysicalWorkspace.test.tsx`: edição isolada, extents da API, realce, alternância de idioma; browser com wheel: colisão→correção e múltiplas violations em 375/1280px | Passou |
| 14. Vazio/loading/sucesso/inválido/erro, teclado, mobile | `PhysicalWorkspace.test.tsx`: estados/teclado; `test_browser_smoke.py`: teclado, ausência de overflow e mobile/desktop | Passou |
| 15. API real como autoridade, concorrência e wheel | `PhysicalWorkspace.test.tsx`: descarte de resposta obsoleta; `test_browser_smoke.py`: 5 testes com FastAPI e wheel instalada fora da árvore | Passou |
| 16. REA com cobertura/limites | [`evidencia-rea-etapa-2.md`](./evidencia-rea-etapa-2.md): `ev_8fb2a9d0c967b8436e1f13ee15b8ec109a126731db6f0aa69a689a3817281741` (peso observado), `ev_c8389377d8bfb0c86d6f7cf9fa80395ebc2dbe926fc6c6ff17609f369be67110` (clique não conclusivo); overrides/drag desconhecidos | Revisão documental passou |
| 17. Suítes, gates e CI remota | Backend **91**, Vitest **34**, browser/wheel **5**, governança **35**, lint/type-check/build, npm audit **0 vulnerabilidades**, validadores local/remoto e `git fsck --no-reflogs` (exit 0; objetos pendentes inofensivos); runs **49853258520**, **49853702731** e **49854197403**, cada um 4/4 jobs verdes | Local e três CI remotas passaram; revalidar a SHA final desta documentação |

Os testes de domínio/API e browser executaram localmente e na CI de código. O estado do roadmap permanece **Em implementação** até merge e fechamento automático da issue, conforme `docs/specs.md`.
