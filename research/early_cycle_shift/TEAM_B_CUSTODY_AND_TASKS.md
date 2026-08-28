# 队员 B：独立复核、数据血缘与确认保管任务板

> **状态：`superseded_historical_plan`。** 用户已于 2026-08-22 取消全部队员互审、双签
> 和队员 B 标签保管任务。本文件仅保留原设计历史，不再产生待办或授权；当前执行规则见
> [`GOVERNANCE_CHANGE_20260822.md`](GOVERNANCE_CHANGE_20260822.md) 和
> [`TWENTY_WEEK_MASTER_BOARD_V1.md`](TWENTY_WEEK_MASTER_BOARD_V1.md)。

版本日期：2026-08-22  
说明：AI 第二路径可以完成结构化复核和底稿，但不能代替真实队员 B 的知情确认、口头
解释、账号授权、对外通信或签字。按用户 2026-08-22 的临时安排，两名真实队员当前不
介入；下列真人动作统一为 `deferred_human_gate`。AI 执行边界见
[`AI_ONLY_INTERIM_EXECUTION_20260822.md`](AI_ONLY_INTERIM_EXECUTION_20260822.md)。

## 已完成

| 任务 | 证据 | 状态 |
|---|---|---|
| 独立审稿式复核 V0 | `SECOND_REVIEW_20260822.md` | 条件通过；发现 6 个 P0 |
| 独立文献缺口搜索 | Noskov 2024、Liu 2026、Energy and AI 2026、Zhang 2026 | 已形成待纳入清单 |
| SNL 处理包身份保管初检 | 仅核验 Zenodo 包 MD5 和 ZIP 中央目录 | 完成；内容/标签读取为 0 |
| 训练停止门 | 数据门未通过前训练、调参、正式 LODO 均禁止 | 已登记 |

## 立即可做且不看真值

1. 对 `DATASET_ELIGIBILITY_REGISTRY_V0.csv` 逐项核对来源 URI、许可证、campaign、
   原始 cell ID 规则、聚合平台别名和版本。
2. AI 只准备 BatteryArchive/SNL 与 MATR 权利询问底稿；发送和接受条款须等待真人执行。
3. 为 HUST、MATR、SNL、UConn 分别建立只含身份和 schema 的 manifest；不得把循环总长度、最终
   容量或寿命字段混入建模方可见文件。
4. 冻结 `p=50/100` 的资格统计脚本输入/输出 schema；输出只给汇总计数和排除原因，不给
   SNL 逐电芯 L80。
5. 维护确认候选访问日志：谁、何时、以何种工具访问了文件名、schema、前缀或真值。

## 四阶段标签保管状态机

### A. `qualification_summary`

必须先冻结 snapshot、campaign/family 血缘、Q_ref/L80、排除规则和最低样本门，之后
队员 B 才可释放逐 campaign、逐 prefix 的守恒汇总或 pass/fail。汇总 schema：

```text
qualification_schema_version
campaign_id
source_family_id
snapshot_id
intended_role
prefix_p
physical_cells_total
prefix_complete_count
prefix_incomplete_count
at_risk_at_landmark_count
not_at_risk_at_landmark_count
observed_l80_after_landmark_count
right_censored_count
outcome_missing_count
other_excluded_after_prefix_count
common_p50_p100_observed_l80_count
excluded_count_by_reason_json
q_ref_rule_id
l80_rule_id
minimum_sample_gate_id
qualification_pass
manifest_sha256
generated_at_utc
guardian_id
```

须验证：

```text
physical_cells_total
  = prefix_complete_count + prefix_incomplete_count

prefix_complete_count
  = at_risk_at_landmark_count
  + not_at_risk_at_landmark_count
  + other_excluded_after_prefix_count

at_risk_at_landmark_count
  = observed_l80_after_landmark_count
  + right_censored_count
  + outcome_missing_count
```

这些汇总仍包含聚合结局信息。建模方只能在规则冻结后接收，不得据此改变方法、版本或
确认来源；若只需决定过门，优先只释放 `pass/fail + manifest_sha256`。

机器校验入口为 `scripts/validate_early_cycle_qualification.py`。它严格检查表头、三条守恒式、
p=50/100 重复行、snapshot/manifest 一致性、共同队列和
`MAIN_LODO_MIN25_V0_20260822`；即使计数门通过，也只返回待独立治理复核状态，绝不会
自动把训练、LODO 或确认评分改成已授权。

### B. `authorized_development_release`

只有书面 `train_authorization` 后，MATR/HUST 等 development campaign 才能向队员 A
释放逐电芯训练标签。发布包必须绑定 campaign、snapshot、规则版本、可用 opaque ID、
前缀/标签 schema 和文件 SHA-256。confirmation campaign 永不进入此阶段。

### C. `confirmation_prefix_release`

只交付稳定 opaque cell ID、严格 `1..p` 的前缀、地标时已知工况、feature schema、
package ID 和哈希。禁止包含原始 ID 映射、总循环长度、p 后行、最终容量、逐电芯 L80、
寿命排序 ID、结局型文件名、结果相关排除理由或预计算 life label。接口见
`CONFIRMATION_PREFIX_PACKAGE_SPEC.md`。机器入口为
`scripts/validate_confirmation_prefix_package.py`：严格检查包库存、schema、字段名、完整
`1..p` 网格、p 后循环、计数和 SHA-256。它只返回
`valid_pending_human_release_gate` 或 `invalid`，不会自动签发发布或评分权限。

### D. `one_time_scoring`

评分前同时冻结并保存不可变副本：

- confirmation prefix package 与 eligible opaque-ID 清单；
- prediction 与 config；
- 源代码提交 ID 或源归档、环境锁；
- scoring script、指标实现和随机种子；
- 所有文件 SHA-256、UTC 与 Asia/Shanghai 时间戳；
- 双方 prior-exposure 声明。

队员 B 只运行一次预定评分，将机器可读结果、stdout/stderr 和哈希归档。任何补跑都按
协议偏差登记，不能静默替换正式结果。

## 真实队员必须完成

- [ ] `deferred_human_gate`：不看稿解释 `campaign_id`、`source_family_id` 为什么不同于 BatteryLife 文件夹名。
- [ ] `deferred_human_gate`：不看稿解释 `SOH(p)>80%` 和 `L80>p` 的地标资格。
- [ ] `deferred_human_gate`：区分 selective coverage 与 interval coverage。
- [ ] `deferred_human_gate`：区分 source-threshold 与 target-unlabeled-batch-ranking。
- [ ] `deferred_human_gate`：说明为什么 few-shot H3 不再是 zero-label LODO。
- [ ] `deferred_human_gate`：审阅并发送必要的数据权利询问信；把回复原文归档。
- [ ] `deferred_human_gate`：填写本人和队员 A 的 prior-exposure 声明，并记录 SNL、HUST
  与 UConn 公开汇总暴露。
- [ ] `deferred_human_gate`：与队员 A 共同签署 V1 或明确选择 revise/stop。

## 硬边界

- 队员 B 不参与用 SNL 结果选择模型、特征、阈值或成功条件。
- 如果队员 B 意外看到确认真值，立即登记暴露，SNL 证据角色降级为锁定回顾性评价。
- SNL 已审计 snapshot 是 Zenodo `SNL.zip`，MD5
  `900a5bb283ffb0b3255da618118510b7`。当前文件名证据只有 18 个 LFP 条目，低于 25
  个确认门，故该 snapshot 确认 No-Go。改用原始 CSV 或其他版本会重置确认资格。
- 若 SNL 因许可、版本、alias、最低 25 个可评分案例或删失门失败，先停止确认流程，
  UConn 64-cell LFP 活动先作为预留的过程盲候选做文件级资格审计；UConn 108-cell
  second-life 只作同 family 备用，不能独立计数。若取得 BatteryArchive 原始路径权利，
  可将其作为新 snapshot 完整重审；若 LFP 路线仍失败，再按 ISU-ILCC → Tongji → RWTH
  → Stanford formation 的顺序做无标签多化学资格审计。ISU-ILCC 与 UConn 暂共同留出；
  CALCE 与 XJTU 的公开总数低于 25，不列为主确认候选。禁止依据候选误差或“更容易出
  好结果”切换。
- 数据公开可下载不等于允许再分发；处理包许可证不自动替代原始文件条款。
- 正式预测必须先写出不可变文件和 SHA-256，再允许评分。
