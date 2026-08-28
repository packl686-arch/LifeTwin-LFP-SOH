# 中期数据门状态 A4｜2026-08-23

判定：**Tongji outcome-free 前缀包和同路径映射封存已就绪；目标包仍不可作为模型输入，
训练、正式 LODO 与留出评分继续 No-Go。**

```text
fully_qualified_original_campaigns = 3
qualified_development_source_families = 3
source_count_gate_passed = true
multi_chemistry_protocol_revision_frozen = true
family_lodo_split_frozen = true
process_sealed_holdout_role_locked = true
process_sealed_holdout_ready = true
process_sealed_prediction_input_open_authorized = false
development_label_release_ready = false
metrics_seeds_model_grid_frozen = false
protocol_freeze_record_issued = false
training_authorized = false
holdout_scoring_authorized = false
```

这里的 `process_sealed_holdout_ready` 只表示：V1 outcome-free 包通过 schema、计数、哈希、
完整网格与共同队列机器门，并且 raw-to-opaque 映射与 key 已在仓库外只读封存。它不表示
目标包已被模型打开，更不表示真值、训练或评分已授权。

Tongji V1 包有 p50 100 个电芯/5,000 行、p100 78 个电芯/7,800 行，共同 opaque 队列
78。两遍均在完整 snapshot 重验后独立扫描 130/130 成员到 EOF/CRC，p 后容量没有被数值
解析或导出。V0 的行顺序假设失败永久保留，没有覆盖或重用旧 package ID。

下一合法主线只剩源数据侧的训练前置物：

1. 实现并测试 MATR/ISU development-release 生成器和精确输出 manifest 计划，但不运行
   逐电芯标签发布；
2. 冻结指标、seed、候选模型网格、成功/失败条件、代码环境和 family split 哈希；
3. 通过泄漏、血缘、计数和未来标签防火墙；
4. 另行生成 `PROTOCOL_FREEZE_RECORD` 和 `TRAIN_AUTHORIZATION`。

机器状态见
[`INTERIM_DATA_GATE_STATUS_20260823_A4.json`](INTERIM_DATA_GATE_STATUS_20260823_A4.json)：

- 规范内容 SHA-256：
  `8a8e3b3fc62819241e32e0c9f923cac672e96062eb789da7a18e25c7300909bd`
- 文件 SHA-256：
  `e02057692444a98ccf7cb117e390874a39b9a46cc1283e175fe1e86e5ebabae5`

A1–A3 与 V0 失败记录均作为历史状态保留。
