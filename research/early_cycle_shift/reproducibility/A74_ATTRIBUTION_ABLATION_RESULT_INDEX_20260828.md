# A74 归因/消融结果索引

- 状态：`completed_post_result_attribution`；不是新训练、不是新留出、没有重开 Tongji。
- 机器结论：`no_clear_general_holdout_value_add_over_direct_pos5`。
- RWTH 固定 margin=0.10、同一 603 个可识别接受对子：accuracy 增量 0；AUC 增量 +0.002292；主模型 log loss 与 Brier 均劣于 direct_pos5。
- 主模型分数就是 pooled-logistic 分数，因此同对子 scoring 增值按构造恒为 0；主流程相对未选择 pooled score 的差别只来自拒绝门。
- 8 档 margin 与预先固定的难度分层全部报告；没有 n≥25 且 accuracy/AUC 同时优于 direct_pos5 的 RWTH 分层。
- 开发来源异质：MATR 明显受益；Farasis 的 direct_pos5 明显更好；ISU 差异小；Michigan 在 0.10 被整源拒绝。
- Tongji 只做冻结聚合归因：化学混合原因未识别；端点/观测坐标不匹配与前缀外推失败是可支持的可能机制，但不是因果结论。
- 当前效能稿已同步，结果—稿件一致性验证通过。

规范入口：

- 机器结果：`research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1/attribution_ablation.json`
- 人读报告：`research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1/attribution_ablation_report.md`
- 语义复算：`research/early_cycle_shift/reproducibility/A74_ATTRIBUTION_ABLATION_SEMANTIC_VALIDATION_20260828.json`
- 稿件同步：`research/early_cycle_shift/reproducibility/A74_ATTRIBUTION_ABLATION_MANUSCRIPT_SYNC_20260828.json`
