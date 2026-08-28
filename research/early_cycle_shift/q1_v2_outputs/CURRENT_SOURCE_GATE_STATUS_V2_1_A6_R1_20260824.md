# LifeTwin 当前来源门（V2.1/A6 R1）

> 这是唯一当前来源门；A6、A5 与 V2.0 快照均为 historical / superseded。

- interval development：2 / 4。
- process-sealed internal holdout：0 / 2。
- 训练、预测承诺和评分：`No-Go`。
- MATR：计算完成且过 25/25，计 1 个 development family；端点事件数 43/83/127，明确 endpoint-sensitive。
- ISU A6：计算完成，但 primary 有 1 个跨 p100 歧义区间；全部 A6 计数仅作诊断，来源增量 0，等待前向修正。
- SDU A6：执行失败且不重试；关闭后结构审计只解释 Test_Time 重置，不产生支持计数。

| source family | role | interval execution | scientific gate | contributes |
|---|---|---|---|---:|
| MATR_A123_FASTCHARGE | development | completed | passed_support_gate_endpoint_sensitive | 1 |
| UCONN_ISU_ILCC_AGING | development_seen | completed_A6_diagnostic | not_countable_pending_forward_landmark_risk_correction | 0 |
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

Completed computation、支持数量门、测试或哈希均不构成模型有效性。当前仍无 A6 模型性能或留出确认。
