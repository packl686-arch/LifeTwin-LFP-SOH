# LifeTwin 当前来源门（V2.1/A8 R1）

> 这是唯一当前来源门；A8 支持快照及更早文件均为 historical / superseded。

- 通过 25/25 支持数量的 development：4。
- 暂时具备分析可比性的 development：3 / 4。
- process-sealed internal holdout：0 / 2。
- 训练、预测承诺和评分：`No-Go`。
- SDU A8 原 66/66/0 支持结果保留，但只对应 routine/operational-capacity crossing。
- 构念审计：49,181 个循环中容量关联 Step 仅 1 个保留 RPT 分类，35,620 个无法绑定；跨来源测量可比性未建立。
- 16 个 SDU protocol 始终只算一个 family；审计是 post-result 描述，不是预注册门。

| source family | role | interval/construct status | analysis contribution |
|---|---|---|---:|
| MATR_A123_FASTCHARGE | development | passed_support_gate_endpoint_sensitive | 1 |
| UCONN_ISU_ILCC_AGING | development | passed_support_gate_post_result_development_only | 1 |
| NASA_AMES_18650 | development_diagnostic | not_countable_under_A5 | 0 |
| MICHIGAN_BATTERY_LAB_NMC | development | passed_support_gate | 1 |
| STANFORD_FORMATION_NMC | development_candidate | not_evaluable | 0 |
| SDU_MULTI_STAGE_NMC | development_measurement_diagnostic | operational_routine_capacity_support_passed_but_cross_source_measurement_comparability_not_established | 0 |
| XJTU_NMC | process_sealed_internal_holdout_candidate | failed_support_gate | 0 |
| RWTH_NMC | process_sealed_internal_holdout_candidate | pending | 0 |
| FARASIS_COMMERCIAL_NMC | development_candidate | pending | 0 |
| CALCE_LIFETIME | development_candidate | pending | 0 |
| TONGJI_COMMERCIAL_18650 | process_sealed_internal_holdout_with_aggregate_qualification_exposure | pending | 0 |
| HUST_LFP_DISCHARGE_PROTOCOLS | auxiliary_censoring_stress | not_countable_under_A5 | 0 |
| SNL_COMMERCIAL_18650 | auxiliary_censoring_stress | not_countable_under_A5 | 0 |
| OXFORD_KOKAM_POUCH | small_cohort_diagnostic | not_countable_under_A5 | 0 |
| CALCE_A123_SOC | excluded_task_incompatible | excluded | 0 |

支持计数、构念审计、测试或哈希均不是模型性能。当前仍缺 1 个可比开发来源、2 个过程封存内部留出及任何 A8 模型结果。
