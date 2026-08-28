# 20 周研究治理变更记录｜取消队员互审

生效日期：2026-08-22  
依据：用户明确指令“取消所有队员互审环节，继续推进 20 周总任务”。

## 1. 取消项

以下环节从当前 20 周主流程中删除，状态统一为 `cancelled_by_user`，不是待办、阻塞或已通过：

- 队员 A/队员 B 交叉审稿、口头互审和互相提问；
- V1 协议双人签字；
- 由队员 B 单独承担数据血缘复核、标签保管或一次性评分；
- 第 19 周由两名队员完成的内部审稿；
- 以“另一名队员已复核”为论文主张或实验授权前提。

历史 `SECOND_REVIEW_20260822.md`、`SECOND_DATA_AUDIT_20260822.md` 和
`TEAM_B_CUSTODY_AND_TASKS.md` 保留为当时的审计记录，但从本记录生效后不再定义当前
流程或授权条件，不得把历史 AI 第二路径写成真实队员签字。

## 2. 替代机制

内部互审取消后，使用下列可复现机制替代流程检查，但不把它们称为独立同行评审：

1. **机器一致性门**：schema、计数守恒、血缘、哈希、未来标签隔离和禁止主张由自动测试
   fail closed；
2. **单路径证据日志**：每次公开元数据、文件目录、前缀或结局访问均记录时间、粒度和
   暴露级别；
3. **结果前冻结**：协议、数据版本、EOL、分区、指标、seed 和成功条件先生成哈希记录，
   再允许相应阶段运行；
4. **过程封存留出**：默认采用自动化的 prediction-first / truth-later 流程；同一路径
   可以执行，但不得称为人员独立或完全盲确认；
5. **可选外部保管**：若未来存在非参赛队员的独立数据保管方，可升级为
   `custodian-scored external confirmation`；这不是 20 周推进的必需依赖。

## 3. 不因取消互审而放宽的硬门

- 至少 3 个合格原始 campaign、来自 3 个可视为独立的 source families；
- 每个主 campaign 对 p=50/100 满足冻结的 25 例在险、观察 L80 和共同队列门；
- 权利、版本、物理电芯身份、同源去重、Q_ref/L80 和删失规则全部可追溯；
- 训练集拟合的归一化/表示不读取目标域标签或全目标未来；
- 未达到 80% SOH 的样本保持删失，不外推成完整标签；
- 数据门未通过前不训练、调参、运行正式 LODO 或 H1–H3；
- 公开页面汇总、处理包或 wrapper 不能被重写成独立确认；
- 所有失败、终止和 No-Go 记录继续保留。

## 4. 确认证据等级

| 流程 | 允许称谓 | 禁止称谓 |
|---|---|---|
| 同一路径自动封存、预测先哈希、随后评分 | `process-sealed retrospective holdout evaluation`（过程封存的回顾性留出评价） | 独立外部确认、完全盲测 |
| 非项目开发路径的外部保管方一次性评分 | `custodian-scored external confirmation`，并披露公开汇总暴露 | 完全未知数据、任意新域保证 |
| 目标数据参与 few-shot 适配或校准 | `few-shot target calibration/test` | zero-label LODO、外部确认 |

若没有外部保管方，论文仍可完成 LODO、选择性预测和过程封存留出研究，只是外部确认主张
降级；不得为了维持“独立确认”字样重新引入队员互审。

## 5. 当前机器状态

```text
internal_teammate_peer_review = cancelled_by_user
dual_signature_gate = cancelled_by_user
team_b_label_custody = cancelled_by_user
automated_governance = active
external_custodian = optional_not_available
fully_qualified_original_campaigns = 3
qualified_development_source_families = 3
qualified_lfp_source_families = 1
conditional_lfp_candidate_families = 1
source_count_gate_passed = true
multi_chemistry_protocol_revision_frozen = false
process_sealed_holdout_ready = false
development_label_release_ready = false
training_authorized = false
formal_lodo_authorized = false
```

2026-08-23 数据附记：SNL 本地原始 30 对表示已按新版本冻结规则完成 p50/p100 资格，
每个地标为 28 个在险、7 个观察 L80、21 个右删失，未通过 25 事件门；固定处理表示另因
仅能证明 18 个 LFP 命名条目而不能进入确认。上述机器状态和 Training No-Go 不变。

2026-08-23 ISU 附记：ISU-ILCC raw v2 已按结果前冻结规则完成 p50/p100 两次独立全量
资格读取，两个地标各有 203 个观察 L80、共同 203，成为第 2 个合格 campaign 和第 2 个
合格开发 family。它是 NMC，并与 UConn 候选共同 family；因此合格 LFP family 仍只有
MATR，确认集仍为 0，训练与正式 LODO 授权继续为 `false`。

2026-08-23 Tongji 附记：三个官方 cycling ZIP 已按结果前冻结规则完成两次独立 130-CSV
全量读取，p50/p100 分别有 85/63 个观察 L80、共同 63，成为第 3 个合格 campaign 和
第 3 个合格开发 family。三个化学档案共同计一个非 LFP family。来源数量门由此通过，但
多化学协议、family-LODO、过程封存与 development-label release 尚未冻结，确认集仍为 0；
训练与正式 LODO 授权继续为 `false`，队员互审不会重新加入门禁。
