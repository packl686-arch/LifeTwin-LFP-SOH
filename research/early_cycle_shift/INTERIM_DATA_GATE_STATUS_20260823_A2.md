# 中期数据门状态 A2｜2026-08-23

判定：**三个开发 source families 的数量门已通过；训练、正式 LODO 与确认评分仍为
No-Go。**

```text
fully_qualified_original_campaigns = 3
qualified_development_source_families = 3
qualified_lfp_source_families = 1
additional_qualified_independent_families_required = 0
source_count_gate_passed = true
multi_chemistry_protocol_revision_frozen = false
family_lodo_split_frozen = false
process_sealed_holdout_ready = false
development_label_release_ready = false
locked_confirmation_ready = 0
training_authorized = false
```

第 3 个合格 campaign/family 是 Tongji：p50 有 85 个、p100 有 63 个地标后观察 L80，
共同队列 63；它与 MATR、ISU 分别属于三个保守独立 families。Tongji 的三个 chemistry
档案共同计为一个 family，不得拆分。当前三家中只有 MATR 是 LFP，因此项目必须按总任务
板转入**多化学路线的结果前协议修订**，不能继续以“三个 LFP 数据集”表述。

本次通过的只是数据来源数量条件。训练前仍须依次冻结：

1. chemistry 显式域变量与 leave-one-chemistry-out 压力测试；
2. source-family LODO 成员与平台/化学分层去重；
3. 过程封存回顾性留出的 prediction-first / truth-later 链；
4. development-label release 与精确训练输入 manifest；
5. 自动泄漏、血缘、计数、环境门，并另行生成 `TRAIN_AUTHORIZATION`。

A1 记录作为 Tongji 审计前的历史状态保留，不被改写。机器状态见
[`INTERIM_DATA_GATE_STATUS_20260823_A2.json`](INTERIM_DATA_GATE_STATUS_20260823_A2.json)，
规范内容 SHA-256 为
`7a79ef575676ee5bb0d0e0633768ec2bad3c3e0400264fc554cfd5955c98533e`。
