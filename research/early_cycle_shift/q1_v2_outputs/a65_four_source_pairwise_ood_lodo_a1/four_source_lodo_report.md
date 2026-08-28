# A65 four-source pairwise LODO/OOD development benchmark

> Development-only, post-A64 result-informed evidence. Tongji is consumed and was not reused; RWTH remained unopened. This is not external or confirmatory validation.

## Outcome

- Advance gate: **FAIL**
- Issued held-out families: none
- Rejected held-out families: FARASIS_COMMERCIAL_NMC, MATR_A123_FASTCHARGE, MICHIGAN_BATTERY_LAB_NMC, UCONN_ISU_ILCC_AGING

## Held-out source-family results

| Held-out family | At-risk cells | Identifiable pairs | Decision | Accepted | Coverage | Accuracy | AUC | Log loss | Unselective accuracy |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| FARASIS_COMMERCIAL_NMC | 117 | 3329 | reject_entire_source_family | 0 | 0.0000 | NA | NA | NA | 0.3608 |
| MATR_A123_FASTCHARGE | 134 | 7024 | reject_entire_source_family | 0 | 0.0000 | NA | NA | NA | 0.1287 |
| MICHIGAN_BATTERY_LAB_NMC | 40 | 777 | reject_entire_source_family | 0 | 0.0000 | NA | NA | NA | 0.5122 |
| UCONN_ISU_ILCC_AGING | 189 | 14813 | reject_entire_source_family | 0 | 0.0000 | NA | NA | NA | 0.3192 |

## Strong baseline family-macro results

| Model | Accuracy | AUC | Log loss |
|---|---:|---:|---:|
| family_equal_pooled_logistic_first5 | 0.7296 | 0.7790 | 0.5973 |
| family_equal_random_forest_first5 | 0.7038 | 0.7238 | 0.6344 |
| direct_normalized_pos5_capacity_rank | 0.5673 | 0.5924 | 0.6058 |

## Interpretation boundary

All pair labels are identified within a source using interval/right-censor bounds. Lifetime-coordinate magnitudes are never pooled. Pair rows share physical cells and are not independent inferential replicates. Passing can only justify a separately frozen final-model and RWTH prediction commitment; it never authorizes direct RWTH truth access.
