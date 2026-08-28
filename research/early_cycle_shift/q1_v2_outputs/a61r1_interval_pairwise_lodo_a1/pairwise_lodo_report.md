# A61R1 interval-identifiable pairwise source-family LODO benchmark

Post-result, development-only LODO diagnostic. The target is relative order under each source's frozen observation-defined threshold endpoint, not physical L80 or common absolute remaining life. Tongji prefix and truth were not accessed.

| Held-out source | Identifiable pairs | Unidentified pairs | Model | Pair AUC | Accuracy | Log loss |
|---|---:|---:|---|---:|---:|---:|
| MATR_A123_FASTCHARGE | 7024 | 1887 | pairwise_logistic_trajectory | 0.960462 | 0.880125 | 0.511988 |
| MATR_A123_FASTCHARGE | 7024 | 1887 | pairwise_logistic_early10 | 0.968673 | 0.879413 | 0.205957 |
| MATR_A123_FASTCHARGE | 7024 | 1887 | pairwise_random_forest_trajectory | 0.746807 | 0.660165 | 0.619398 |
| MATR_A123_FASTCHARGE | 7024 | 1887 | direct_pos100_capacity_rank | 0.451519 | 0.457432 | 0.693045 |
| MICHIGAN_BATTERY_LAB_NMC | 777 | 3 | pairwise_logistic_trajectory | 0.434074 | 0.473616 | 0.785214 |
| MICHIGAN_BATTERY_LAB_NMC | 777 | 3 | pairwise_logistic_early10 | 0.526284 | 0.527671 | 0.694531 |
| MICHIGAN_BATTERY_LAB_NMC | 777 | 3 | pairwise_random_forest_trajectory | 0.418949 | 0.473616 | 0.853690 |
| MICHIGAN_BATTERY_LAB_NMC | 777 | 3 | direct_pos100_capacity_rank | 0.443708 | 0.474903 | 0.695393 |
| UCONN_ISU_ILCC_AGING | 14813 | 2953 | pairwise_logistic_trajectory | 0.960174 | 0.886924 | 0.477765 |
| UCONN_ISU_ILCC_AGING | 14813 | 2953 | pairwise_logistic_early10 | 0.958648 | 0.882198 | 0.440434 |
| UCONN_ISU_ILCC_AGING | 14813 | 2953 | pairwise_random_forest_trajectory | 0.747819 | 0.706001 | 0.618537 |
| UCONN_ISU_ILCC_AGING | 14813 | 2953 | direct_pos100_capacity_rank | 0.061788 | 0.144063 | 15.953520 |

## Equal-family macro metrics

| Model | Pair AUC | Accuracy | Log loss |
|---|---:|---:|---:|
| direct_pos100_capacity_rank | 0.319005 | 0.358799 | 5.780653 |
| pairwise_logistic_early10 | 0.817869 | 0.763094 | 0.446974 |
| pairwise_logistic_trajectory | 0.784903 | 0.746888 | 0.591656 |
| pairwise_random_forest_trajectory | 0.637858 | 0.613261 | 0.697208 |

## Forward advance gate

Gate passed: **false**.

- minimum_25_identifiable_pairs_every_source: true
- trajectory_macro_auc_at_least_0p65: true
- trajectory_macro_auc_gain_over_early10_at_least_0p02: false
- trajectory_auc_at_least_0p55_every_source: false
- input_numerical_identity_contracts_passed: true

Pair rows share cells, so these are point estimates rather than independent-pair confidence intervals. Passing would only justify a separate final-model and prediction-commitment protocol; it does not authorize Tongji truth access or change A44R2.

Scientific increments remain source=0, comparable=0, model-ready=0, holdout=0.

## Numerical forward correction

A61 failed before producing metrics because finite logistic decisions saturated to exact 0/1 probabilities. A61R1 clips finite probabilities to [1e-12, 1-1e-12] before log loss and reports every inner/outer clipped count; labels, pairs, models, thresholds, and Tongji boundaries are unchanged.
