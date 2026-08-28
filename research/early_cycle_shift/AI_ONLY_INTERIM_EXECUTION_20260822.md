# AI-only 执行边界｜2026-08-22 更新

用户已明确取消全部队员互审、双签和队员 B 标签保管环节。本文件取代早先的“人工门延后”
状态；当前由 Codex 按 20 周任务板连续推进。详细变更见
[`GOVERNANCE_CHANGE_20260822.md`](GOVERNANCE_CHANGE_20260822.md)。

## 已取消，不再等待

```text
teammate_oral_cross_review = cancelled_by_user
teammate_dual_signature = cancelled_by_user
team_b_rights_email_and_custody = cancelled_by_user
week19_internal_teammate_review = cancelled_by_user
```

取消意味着这些任务从关键路径删除，不代表它们曾经完成，也不能把 AI 检查称为真实成员
复核或独立同行评审。历史复核文件保留，但不再授予或阻塞当前阶段。

## Codex 可连续完成

- 官方公开元数据、许可、版本、schema、物理身份和血缘审计；
- 协议、主张、任务板、数据契约、manifest 和哈希工具；
- 使用合成 fixture 实现适配器、前缀读取上限、L80/删失、物理分区和泄漏测试；
- 在不输出个体结局的受限进程中生成资格汇总；
- 在数据门通过后执行结果前冻结、基线、LODO、H1–H3 和稳健性任务；
- 生成论文、图表、引用核验、复现包和投稿材料。

## 仍不能自动越过

- 数据使用条款不清时，不代替数据所有者作法律承诺；该来源保持排除或只用明确许可版本；
- 未获得完整 snapshot/hash、物理 ID、p=50/100 和真实 L80/删失资格时，不把来源计为
  合格 campaign；
- 数据门未通过时，不训练、调参、运行正式 LODO、H1–H3 或确认评分；
- 不读取或输出确认候选的逐电芯未来结局来选择版本、方法、阈值或成功条件；
- 不把同一路径过程封存评价称为人员独立、完全盲或外部确认；
- 不提交、推送、发布或对外发送信息，除非用户另行明确要求。

## 新的授权模型

训练授权不再要求队员签字，而由机器可读门记录触发：

1. 至少 3 个合格原始 campaign，来自 3 个独立 source families；
2. 权利、snapshot、ID、前缀、Q_ref/L80、删失和 25 例门全部通过；
3. 协议、数据清单、分区、指标、seed 和代码哈希已冻结；
4. 自动一致性测试通过；
5. 生成新的 `TRAIN_AUTHORIZATION_<date>.json`，且明确证据角色。

在这些条件满足前，当前状态仍为：

```text
protocol_and_pipeline_work = allowed
public_metadata_audit = allowed
synthetic_contract_tests = allowed
model_training = no_go
formal_lodo = no_go
confirmation_scoring = no_go
```

默认确认路线改为 `process-sealed retrospective holdout evaluation`。只有未来存在非参赛
队员的独立外部保管方时，才可升级为 `custodian-scored external confirmation`；外部保管
不是继续 20 周研究的必需条件。
