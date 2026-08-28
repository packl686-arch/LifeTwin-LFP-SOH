# 中期数据门状态 A3｜2026-08-23

判定：**多化学路线、source-family LODO 角色和 development-label release 计划已冻结；
Tongji 前缀包尚未就绪，训练、正式 LODO 与留出评分仍为 No-Go。**

```text
fully_qualified_original_campaigns = 3
qualified_development_source_families = 3
qualified_lfp_source_families = 1
source_count_gate_passed = true
multi_chemistry_protocol_revision_frozen = true
family_lodo_split_frozen = true
process_sealed_holdout_role_locked = true
process_sealed_holdout_ready = false
development_label_release_plan_frozen = true
development_label_release_ready = false
protocol_freeze_record_issued = false
training_authorized = false
```

本次从 A2 关闭了三项设计门：

1. 主任务改为显式 chemistry domain 的多化学跨数据集循环寿命预测，不再作 LFP 专属
   主张；leave-one-chemistry-out 只作可行性门控压力测试。
2. MATR 与 ISU 锁为 development families；Tongji 三个化学档案共同锁为一个
   `process_sealed_same_path_holdout` family。
3. development labels 只允许在未来独立 `TRAIN_AUTHORIZATION` 后释放；Tongji 只允许
   先发 outcome-free opaque-ID 前缀包，预测承诺后再一次性释放真值评分。

A3 没有生成前缀包、释放逐电芯标签、训练模型或查看 Tongji 个体结局。下一合法步骤是
冻结并验证 Tongji 仅前缀包，然后冻结 MATR/ISU 开发包生成器、指标、seed、候选模型、
代码与环境。全部门通过后仍须另行生成 `PROTOCOL_FREEZE_RECORD` 和
`TRAIN_AUTHORIZATION`。

机器状态见
[`INTERIM_DATA_GATE_STATUS_20260823_A3.json`](INTERIM_DATA_GATE_STATUS_20260823_A3.json)：

- 规范内容 SHA-256：
  `8af30fa1d541b65901cb301d6de6597f82738181280bff187e9c42f9f576548c`
- 文件 SHA-256：
  `c1ef72f9b8ac0d79e900aa9ae2ca009fb558a9536ac4de595d0b2d6c82b72e54`

A1、A2 作为资格推进的历史状态保留，不被改写。
