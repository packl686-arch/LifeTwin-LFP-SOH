# A62 selective pairwise source-family LODO development benchmark

This is a post-A61R1, result-informed development experiment. The early10 expert, C=0.01, margin grid, primary margin 0.10, and family coverage rule were chosen after exposure to A61R1 development results. Tongji prefix and truth were not accessed.

| Held-out source | Identifiable pairs | Unselective accuracy | Primary coverage | Primary accuracy | Primary AUC | Family decision |
|---|---:|---:|---:|---:|---:|---|
| MATR_A123_FASTCHARGE | 7024 | 0.860051 | 0.756122 | 0.981924 | 0.997275 | issue_selected_pairs |
| MICHIGAN_BATTERY_LAB_NMC | 777 | 0.522523 | 0.000000 | NA | NA | reject_entire_source_family |
| UCONN_ISU_ILCC_AGING | 14813 | 0.869709 | 0.915142 | 0.918781 | 0.972190 | issue_selected_pairs |

## Fixed risk-coverage grid

| Held-out source | Margin | Coverage | Accuracy | AUC | Selective risk |
|---|---:|---:|---:|---:|---:|
| MATR_A123_FASTCHARGE | 0.00 | 0.877136 | 0.913163 | 0.980210 | 0.086837 |
| MATR_A123_FASTCHARGE | 0.05 | 0.793138 | 0.957997 | 0.993076 | 0.042003 |
| MATR_A123_FASTCHARGE | 0.10 | 0.756122 | 0.981924 | 0.997275 | 0.018076 |
| MATR_A123_FASTCHARGE | 0.20 | 0.730353 | 0.992593 | 0.998967 | 0.007407 |
| MATR_A123_FASTCHARGE | 0.30 | 0.725797 | 0.993135 | 0.999029 | 0.006865 |
| MATR_A123_FASTCHARGE | 0.40 | 0.711560 | 0.998399 | 0.999554 | 0.001601 |
| MICHIGAN_BATTERY_LAB_NMC | 0.00 | 0.960103 | 0.532172 | 0.531897 | 0.467828 |
| MICHIGAN_BATTERY_LAB_NMC | 0.05 | 0.082368 | 0.515625 | 0.398039 | 0.484375 |
| MICHIGAN_BATTERY_LAB_NMC | 0.10 | 0.000000 | NA | NA | NA |
| MICHIGAN_BATTERY_LAB_NMC | 0.20 | 0.000000 | NA | NA | NA |
| MICHIGAN_BATTERY_LAB_NMC | 0.30 | 0.000000 | NA | NA | NA |
| MICHIGAN_BATTERY_LAB_NMC | 0.40 | 0.000000 | NA | NA | NA |
| UCONN_ISU_ILCC_AGING | 0.00 | 0.953622 | 0.901175 | 0.966753 | 0.098825 |
| UCONN_ISU_ILCC_AGING | 0.05 | 0.936475 | 0.908737 | 0.969294 | 0.091263 |
| UCONN_ISU_ILCC_AGING | 0.10 | 0.915142 | 0.918781 | 0.972190 | 0.081219 |
| UCONN_ISU_ILCC_AGING | 0.20 | 0.884021 | 0.930890 | 0.975894 | 0.069110 |
| UCONN_ISU_ILCC_AGING | 0.30 | 0.858300 | 0.940774 | 0.978451 | 0.059226 |
| UCONN_ISU_ILCC_AGING | 0.40 | 0.824208 | 0.952003 | 0.981190 | 0.047997 |

Forward development gate passed: **true**.

- at_least_two_held_out_families_issue_selected_pairs: true
- at_least_one_incompatible_family_rejected: true
- issued_family_coverage_at_least_0p20: true
- issued_family_accuracy_at_least_0p80: true
- issued_family_auc_at_least_0p90: true
- input_numerical_identity_contracts_passed: true

Passing only permits a separately frozen final-model and prefix-only prediction-commitment protocol. It does not authorize Tongji truth access or change current comparable/model-ready/holdout counts.
