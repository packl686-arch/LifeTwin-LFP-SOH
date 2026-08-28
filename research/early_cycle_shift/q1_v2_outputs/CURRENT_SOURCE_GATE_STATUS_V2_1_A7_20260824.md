# LifeTwin 当前来源门（V2.1/A7）

> 这是唯一当前来源门；A6 R1 及更早状态均为 historical / superseded。

- interval development：3 / 4。
- process-sealed internal holdout：0 / 2。
- 训练、预测承诺和评分：`No-Go`。
- estimand：按冻结来源观测规则定义的容量阈值穿越区间；不等同潜在真实物理 L80。
- ISU A7：242 at risk / 202 events / 40 right-censored，保留跨 p100 区间为 0；只计作已见 development family。
- MATR：支持数量充分但 endpoint-sensitive；Michigan/MATR/ISU 合计 3 个开发来源。

| source family | role | interval execution | scientific gate | contributes |
|---|---|---|---|---:|
| MATR_A123_FASTCHARGE | development | completed | passed_support_gate_endpoint_sensitive | 1 |
| UCONN_ISU_ILCC_AGING | development | completed_A7_forward_correction | passed_support_gate_post_result_development_only | 1 |
| NASA_AMES_18650 | development_diagnostic | legacy_diagnostic_complete | not_countable_under_A5 | 0 |
| MICHIGAN_BATTERY_LAB_NMC | development | completed | passed_support_gate | 1 |
| STANFORD_FORMATION_NMC | development_candidate | representation_gate_failed_pre_numeric | not_evaluable | 0 |
| SDU_MULTI_STAGE_NMC | development_candidate | failed_A6_global_Test_Time_nondecreasing_contract | not_evaluable_due_execution_failure | 0 |
| XJTU_NMC | process_sealed_internal_holdout_candidate | completed | failed_support_gate | 0 |
| RWTH_NMC | process_sealed_internal_holdout_candidate | pending_acquisition | pending | 0 |
| FARASIS_COMMERCIAL_NMC | development_candidate | rpt_only_schema_audited | pending | 0 |
| CALCE_LIFETIME | development_candidate | pending_acquisition | pending | 0 |
| TONGJI_COMMERCIAL_18650 | process_sealed_internal_holdout_with_aggregate_qualification_exposure | legacy_aggregate_exposure_interval_recertification_pending | pending | 0 |
| HUST_LFP_DISCHARGE_PROTOCOLS | auxiliary_censoring_stress | auxiliary_only | not_countable_under_A5 | 0 |
| SNL_COMMERCIAL_18650 | auxiliary_censoring_stress | auxiliary_only | not_countable_under_A5 | 0 |
| OXFORD_KOKAM_POUCH | small_cohort_diagnostic | small_cohort_diagnostic | not_countable_under_A5 | 0 |
| CALCE_A123_SOC | excluded_task_incompatible | task_incompatible | excluded | 0 |

来源数量门通过不等于模型有效性。当前仍缺第 4 个开发来源、2 个过程封存内部留出及 A7 模型结果。
