# LifeTwin 当前来源门（V2.1/A5）

> 这是唯一当前来源门；V2.0 文件仅保留为 historical / superseded。

- 当前区间重认证：development 1 / 4；process-sealed internal holdout 0 / 2。
- 训练、预测承诺和评分：`No-Go`。
- Michigan：40/40 支持门通过，但只是看过旧结果后的机械开发重认证。
- XJTU：A5 是 ITT/保管/端点敏感性闭环；A4 关闭后已知支持上界不超过 1，科学门失败且来源计数增量为 0。
- Tongji：带聚合资格暴露的同项目过程封存内部留出；模型路径不可访问逐电芯标签。

## 逐来源当前状态

| source family | role | interval execution | scientific gate | contributes |
|---|---|---|---|---:|
| MATR_A123_FASTCHARGE | development_seen | pending_interval_recertification | pending | 0 |
| UCONN_ISU_ILCC_AGING | development_seen | pending_interval_recertification | pending | 0 |
| NASA_AMES_18650 | development_diagnostic | legacy_diagnostic_complete | not_countable_under_A5 | 0 |
| MICHIGAN_BATTERY_LAB_NMC | development | completed | passed_support_gate | 1 |
| STANFORD_FORMATION_NMC | development_candidate | representation_gate_failed_pre_numeric | not_evaluable | 0 |
| SDU_MULTI_STAGE_NMC | development_candidate | execution_failed_identity_contract_A1_preserved | not_evaluable_due_execution_failure | 0 |
| XJTU_NMC | process_sealed_internal_holdout_candidate | completed | failed_support_gate | 0 |
| RWTH_NMC | process_sealed_internal_holdout_candidate | pending_acquisition | pending | 0 |
| FARASIS_COMMERCIAL_NMC | development_candidate | rpt_only_schema_audited | pending | 0 |
| CALCE_LIFETIME | development_candidate | pending_acquisition | pending | 0 |
| TONGJI_COMMERCIAL_18650 | process_sealed_internal_holdout_with_aggregate_qualification_exposure | legacy_aggregate_exposure_interval_recertification_pending | pending | 0 |
| HUST_LFP_DISCHARGE_PROTOCOLS | auxiliary_censoring_stress | auxiliary_only | not_countable_under_A5 | 0 |
| SNL_COMMERCIAL_18650 | auxiliary_censoring_stress | auxiliary_only | not_countable_under_A5 | 0 |
| OXFORD_KOKAM_POUCH | small_cohort_diagnostic | small_cohort_diagnostic | not_countable_under_A5 | 0 |
| CALCE_A123_SOC | excluded_task_incompatible | task_incompatible | excluded | 0 |

V1 数字只能作为 two-source、complete-case、legacy operational endpoint 的历史开发负证据；不能当作 A5 区间主线性能。
