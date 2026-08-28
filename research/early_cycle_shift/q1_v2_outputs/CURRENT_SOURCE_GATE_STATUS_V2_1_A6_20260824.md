# LifeTwin 当前来源门（V2.1/A6）

> 这是唯一当前来源门；A5 与 V2.0 状态仅为 historical / superseded。

- interval development：1 / 4。
- process-sealed internal holdout：0 / 2。
- 训练、预测承诺和评分：`No-Go`。
- SDU A6：身份已前向修正，但在第 21 个成员的全局 Test_Time 单调合同处执行失败；没有支持计数，来源增量 0，同一运行不重试。
- XJTU A5：55/55 均为早期参考观测不足的 measurement-contract incompatibility；来源增量 0。

| source family | role | interval execution | scientific gate | contributes |
|---|---|---|---|---:|
| MATR_A123_FASTCHARGE | development_seen | pending_interval_recertification | pending | 0 |
| UCONN_ISU_ILCC_AGING | development_seen | pending_interval_recertification | pending | 0 |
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

Completed computation、测试或哈希不构成模型有效性。V1 仍是历史 two-source complete-case 负证据；A6 尚无模型性能或留出确认。
