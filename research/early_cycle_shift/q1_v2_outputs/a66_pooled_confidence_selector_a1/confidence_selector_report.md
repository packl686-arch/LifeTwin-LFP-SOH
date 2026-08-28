# A66 fixed pooled-confidence development selector

> Post-A65 result-informed development result. The 0.10 margin was chosen after inspecting A65 development behavior. This is not preregistered, external, independent, or confirmatory evidence.

- Advance gate: **PASS**
- Issued families: FARASIS_COMMERCIAL_NMC, MATR_A123_FASTCHARGE, UCONN_ISU_ILCC_AGING
- Rejected families: MICHIGAN_BATTERY_LAB_NMC

| Held-out family | Decision | Pairs | Accepted | Coverage | Accuracy | AUC | Log loss | Unselective accuracy |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| FARASIS_COMMERCIAL_NMC | issue_selected_pairs | 3329 | 2418 | 0.7263 | 0.7833 | 0.7421 | 0.9788 | 0.7354 |
| MATR_A123_FASTCHARGE | issue_selected_pairs | 7024 | 5387 | 0.7669 | 0.9844 | 0.9960 | 0.0985 | 0.8803 |
| MICHIGAN_BATTERY_LAB_NMC | reject_entire_source_family | 777 | 0 | 0.0000 | NA | NA | NA | 0.5817 |
| UCONN_ISU_ILCC_AGING | issue_selected_pairs | 14813 | 6397 | 0.4319 | 0.8493 | 0.8964 | 0.4391 | 0.7209 |

## Issued-family macro metrics on identical accepted pairs

| Model | Accuracy | AUC | Log loss |
|---|---:|---:|---:|
| pooled_logistic | 0.8723 | 0.8782 | 0.5055 |
| random_forest | 0.8218 | 0.8655 | 0.5621 |
| direct_pos5 | 0.6283 | 0.6407 | 0.5067 |

## Boundary

A66 is a positive development result, not the paper's independent validation. Tongji remains a consumed failed holdout and was not reused. RWTH was not read. Passing can only authorize a new immutable four-source final model and a prediction commitment generated before one-time RWTH truth scoring.
