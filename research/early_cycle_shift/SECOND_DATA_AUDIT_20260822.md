# 第二轮数据与保管独立复核｜2026-08-22

> **历史记录说明（2026-08-22 更新）：** 用户随后取消全部队员互审、双签和队员 B
> 标签保管环节。本文件的技术缺口、SNL 18<25 和 Training No-Go 记录继续有效；其中
> 人员分工与签字建议已被 `GOVERNANCE_CHANGE_20260822.md` 取代。

复核范围：`STUDY_PROTOCOL_V1_DRAFT.md`、`DATASET_ELIGIBILITY_REGISTRY_V0.csv`、
`DATASET_AUDIT_REPORT_20260822.md`、`TEAM_B_CUSTODY_AND_TASKS.md`  
复核方式：第二路径只读审计；未训练、未调参、未运行 LODO、未打开三个候选库的曲线/
PKL/Life labels 或逐电芯结局  

> 本文件是 AI 辅助的第二路径底稿，不能替代真实队员 B 的口头互审、访问授权、对外
> 权利询问或签字。

## 1. 总结判定

| 对象 | 判定 | 说明 |
|---|---|---|
| V1 协议逻辑 | **Revise** | 首轮 6 个 P0 已有明确响应，5 个在协议层基本关闭；LODO campaign/family 语义仍未在登记表中落实 |
| 数据资格门 | **No-Go** | `fully_qualified_original_campaigns = 0`，当前没有训练授权 |
| SNL 确认角色 | **No-Go / role-reserved only** | 只能保留为候选角色；版本、身份、最小样本门、资格规则和保管流程尚未冻结 |
| 模型训练、调参、正式 LODO | **No-Go** | 当前文档中的停止表述正确，应继续保持 |
| 真实队员签字 | **No-Go** | 尚未完成不看稿口头互审、访问暴露确认和双人签字 |

`DATASET_AUDIT_REPORT_20260822.md` 的主判定总体克制：它明确写出 0 个完全合格来源、
0 个可立即确认来源和训练未授权，没有把 3 个 LFP 桌面候选升级成 3 个可用数据集。
目前主要问题不是报告结论夸大，而是机器可读登记字段和保管输出契约仍可能被误读或无法
真正执行。

## 2. 首轮 6 个 P0 关闭检查

| 首轮 P0 | 第二轮状态 | 复核意见 |
|---|---|---|
| `p=50/100` 地标资格 | **Pass at protocol / implementation pending** | 已规定 `SOH(p)>0.80`、已观察 L80 时 `L80>p`、右删失不外推，并固定主输出为总 L80。逐 campaign 的 `Q_ref`、RPT、恢复和缺失规则仍是数据门，不算已实施 |
| 两个前缀的幸存者队列差异 | **Pass** | 已规定主比较使用共同合格队列，各自全地标队列只作补充 |
| 原始实验活动 LODO 与跨平台去重 | **Revise** | 协议定义正确，但登记表把 `MATR_FASTCHARGE_FAMILY` 同时放在 `campaign_id`，实际上混合了 Severson/Attia 相关活动；必须先拆出 campaign，再用 `source_family_id` 保守合并。聚合器不计折的规则已通过 |
| H2 固定接受率实现 | **Pass** | 已拆成 source-threshold 与 target-unlabeled-batch-ranking，且明确后者是 transductive batch，不是在线签发 |
| accept/fallback/abstain 评价语义 | **Pass** | 主 RC 已收敛为 accept/abstain；fallback 单列三动作分析，不再混入主 coverage |
| H3 与 zero-label/confirmation 分线 | **Pass at protocol / custody pending** | 三条证据线已互斥；但角色锁定、资格统计、目标前缀交付和一次性评分仍需更完整的保管状态机 |

结论：不能把“6 个 P0 全部关闭”写入状态。准确说法是：**4 个通过、1 个协议通过但
待实施、1 个仍需修订；confirmation 的协议分线通过但保管执行仍未通过。**

## 3. 数据资格登记复核

### 3.1 通过项

- 12 行 `campaign_id` 当前没有重复；3 个聚合器均标为 `not_a_dataset_fold`。
- `confirmation_eligible_now` 全部为 `false`，与审计报告的
  `locked_confirmation_ready = 0` 一致。
- 所有候选来源的 `gate_status` 都是 blocked/conditional，没有伪造 fully qualified。
- HUST 的来源页支持“77 个 LFP/graphite 电芯、Mendeley Data v2、CC BY 4.0”这一桌面
  资格事实；这仍不替代文件级身份、固定前缀和真实 L80 审计。官方来源：
  [Mendeley Data v2](https://data.mendeley.com/datasets/nsc7hnsg4s/2)。
- BatteryLife 处理快照的记录、文件数、SNL ZIP 的大小/MD5 与 Zenodo 元数据相符；报告
  没有把 2026-04-22 的快照冒充 2026-07 发布的 v12。官方来源：
  [Zenodo 19688272](https://zenodo.org/records/19688272)。

### 3.2 必须修订项

1. **`counts_as_independent_dataset` 字段产生过度肯定。** 当前 9 个尚未完成身份/版本/
   标签审计的候选都填 `true`，而审计报告又写完全合格数为 0。建议把字段拆成：
   `provisionally_distinct_original_source` 与 `qualified_as_lodo_fold_now`；后者当前全部为
   `false`。在此之前，任何统计只能从 `gate_status` 推导，不能对这个布尔列求和。
2. **MATR 的 campaign/family 层级未落实。** `MATR_FASTCHARGE_FAMILY` 不是单一、已冻结
   的原始实验活动。应为 Severson 主活动、后续 Attia/CLO 活动分别建立行，再用共同的
   `source_family_id` 表示血缘；在 crosswalk 未冻结时可在 LODO 汇总中保守共同留出，
   但不能用 family ID 假装 campaign ID。
3. **“3 个 LFP 条件候选”缺少最小可评价样本门。** 当前没有预定每个 campaign 在
   `p=50/100` 下至少需要多少个地标在险、观察到 L80 的完整案例，以及 confirmation
   至少需要多少可评分电芯。样本过少时 80% coverage 和 AURC 几乎没有分辨率。必须在
   标签保管方返回资格计数前冻结这些最小门，不能看完 30/18/8 或真实 L80 数再设门槛。
4. **HUST 的 `explicit_raw_and_processed` 证据等级偏宽。** Mendeley 的 CC BY 4.0 对其
   实际存档文件是明确的，但在未检查文件结构前，不宜额外断言它同时构成“raw 和
   processed”两种独立权利状态。可改成 `explicit_deposited_dataset_license`。
5. **SNL 的确认资格必须绑定唯一 snapshot。** 30/18/8 不能只作为“计数漂移”保留；
   在任何资格结局读取前，应先固定使用原始路径还是 Zenodo 处理路径、snapshot 哈希、
   cell alias 规则和预定排除规则。若以后切换版本，原确认角色必须重新审计而不是沿用。

## 4. 标签保管与 confirmation 可执行性

### 4.1 当前已正确建立的边界

- 队员 B 不参与用 SNL 结果选择模型、特征、阈值或成功条件。
- 确认预测必须先形成不可变文件和 SHA-256，再打开真值。
- 意外看到确认真值会触发访问登记和证据角色降级。
- 文件公开可下载与原始数据/派生结果权利分开处理。

### 4.2 尚未关闭的执行缺口

1. **输出契约没有区分开发库和确认库。** 当前写成“对每个 campaign，队员 B 只向
   建模方提供汇总”。资格期可以如此，但训练授权后 MATR/HUST 等源训练库必须提供逐
   电芯训练标签；SNL 确认库则必须继续封存。应把契约拆成：
   `qualification summary`、`authorized development release`、
   `confirmation prefix release`、`one-time scoring` 四个阶段。
2. **确认前缀交付物未定义。** 队员 A 最终需要包含稳定 opaque cell ID、严格 `1..p`
   前缀、允许元数据、schema 版本和哈希的 target package；不能包含总循环长度、未来行、
   寿命排序 ID、结局型文件名或排除原因。当前文档只有汇总计数，没有这份接口。
3. **资格汇总本身含目标结局信息。** `observed_l80_after_landmark_count`、
   `right_censored_count` 和部分 `excluded_count_by_reason` 是聚合结局，不是“完全不暴露
   outcome”。它们只应在 snapshot、Q_ref/L80、排除规则、最小样本门和候选角色均先
   冻结后释放；对建模方只给预定必要统计或 pass/fail，禁止据此改方法。
4. **计数守恒关系不完整。** 输出 schema 需增加或明确 `prefix_incomplete_count`、
   `not_at_risk_at_landmark_count`，并冻结守恒式，例如
   `prefix_complete = at_risk + not_at_risk + other_excluded_after_prefix`、
   `at_risk = observed_l80_after_landmark + right_censored + outcome_missing`。
5. **一次性评分冻结对象不完整。** 除 prediction/config SHA-256 外，还要冻结并保存：
   target-prefix package、代码提交/源归档、环境锁、scoring script、eligible opaque-ID
   清单、指标实现、随机种子和 UTC/Asia-Shanghai 时间戳。只有哈希而没有不可变副本不足以
   恢复审计。
6. **公开确认不等于真正盲法。** 在 SNL 被正式指定前，真实两名队员应分别填写 prior
   exposure 声明。若只看过论文级汇总而未看逐电芯标签，可称
   `role-locked/process-blinded external confirmation`；不得直接称完全盲确认。
7. **确认失败的切换规则未冻结。** 若 SNL 的许可、版本、可评分数或删失门失败，应按
   预先列出的候选顺序停止或切换；不能在看到哪个候选更容易/误差更好后选择确认库。

## 5. 本轮访问纪律记录

- 未打开 SNL、MATR、HUST 的本地/下载曲线、PKL、Life labels、最终容量或逐电芯寿命。
- 未读取 SNL 或 MATR 新的结果信息。
- 为复核 HUST 许可打开官方 Mendeley 元数据和出版入口时，检索结果同时显示了论文公开
  的总体寿命范围；未获得逐电芯身份或标签，也未将该汇总用于数据选择。建议真实队员 B
  把这一“公开聚合信息暴露”加入访问日志。它不影响 SNL 当前的候选保管状态。

## 6. 真实队员 B 必须完成的口头互审与签字任务

在任何 V1 冻结或训练授权前，真实队员 B 必须完成并留痕：

- [ ] 不看稿说明 `campaign_id`、`source_family_id`、wrapper alias 三者区别，并解释为何
  MATR/Severson/Attia 不能按文件夹数量计成多个独立折。
- [ ] 用一个例子解释 `SOH(p)>80%`、`L80>p`、右删失和共同合格队列。
- [ ] 区分 source-threshold 的实际 target coverage 与 target-unlabeled-batch 的固定
  80% 排名，并说明二者都不使用目标标签。
- [ ] 解释主 RC 为什么只用 accept/abstain，fallback 为什么单列。
- [ ] 解释 H3 为何不是 zero-label LODO，以及 adaptation/calibration/final-test 如何物理
  隔离。
- [ ] 说明 qualification summary 为什么仍可能泄露聚合结局，以及哪些规则必须先冻结。
- [ ] 核对并签署 SNL prior-exposure 声明、snapshot/alias/许可清单和访问日志。
- [ ] 审阅数据权利询问信，并由真实队员账号发送、保存原始回复。
- [ ] 与队员 A 共同选择 `revise`；当前不得签 `continue/train_authorized`。

## 7. 下一次复核的通过门

下一轮只有同时满足以下条件，才可把本轮 `Revise/No-Go` 升级：

1. 修复 `campaign_id`/`source_family_id` 和独立数据集布尔字段；
2. 在任何资格结局统计返回前冻结逐前缀最小样本门、Q_ref/L80 和排除规则；
3. 将队员 B 契约拆成四阶段，并完成 confirmation prefix package schema；
4. SNL 唯一 snapshot、opaque ID、alias、许可和 prior exposure 全部登记；
5. 至少 3 个原始来源真正通过身份、许可、地标和真实 L80/删失门；
6. 真实两名队员完成口头互审并共同签字。

在此之前，数据准备可以继续，**模型训练、联合分数调参、正式 LODO 和确认评分全部保持
No-Go**。

## 8. 修订后闭环检查

检查日期：2026-08-22  
检查范围：仅核对修订文档与机器可读 schema；未打开曲线、PKL、Life labels 或逐电芯
结局，未训练、调参或评分。

### 8.1 第二轮问题逐项状态

| 第二轮问题 | 状态 | 修订后结论 |
|---|---|---|
| independent 布尔字段 | `closed-at-design` | 已拆成 `provisionally_distinct_original_source` 与 `qualified_as_lodo_fold_now`；当前 10 个原始来源仅是 provisional，`qualified_as_lodo_fold_now=true` 为 0，不能再由候选数推导资格数 |
| MATR campaign/family | `implementation-pending` | 登记表已拆成 `MATR_SEVERSON_FASTCHARGE_2019` 与 `MATR_ATTIA_CLO_FASTCHARGE_2020`，共同 family 为 `MATR_A123_FASTCHARGE`，协议要求共同留出；但 45-cell 计数、wrapper-to-campaign 映射、barcode crosswalk 和 permitted snapshot 尚未冻结，两个 campaign 都不能定义正式折 |
| 最低样本门 | `closed-at-design` | 已在资格结局返回前冻结每个主 campaign、每个 p 及共同前缀比较至少 25 个真实可评分案例，确认集也须至少 25 个；禁止事后下调或用 wrapper 副本补足 |
| HUST license wording | `closed-at-design` | 已从含混的 raw/processed 表述收紧为 `explicit_deposited_dataset_license`，仅主张 Mendeley v2 存档及其 CC BY 4.0；文件级身份、前缀与标签资格仍未通过 |
| SNL 唯一 snapshot | `blocked-human-or-data` | 已固定为 Zenodo `SNL.zip`、115,187,861 bytes、MD5 `900a5bb283ffb0b3255da618118510b7`，切换版本会重置审计；但当前中央目录只有 18 个 LFP-named pkl，尚无证据能达到确认门的 25 个可评分电芯，且 30/18/8 alias 与原始来源条款未解决，因此不能继续称可锁定确认集 |
| 四阶段 custody | `closed-at-design` | 已明确 `qualification_summary → authorized_development_release → confirmation_prefix_release → one_time_scoring`，development 标签释放与 confirmation 封存不再混用 |
| 资格计数守恒 | `implementation-pending` | 状态机和 `QUALIFICATION_SUMMARY_TEMPLATE.csv` 已包含 prefix incomplete、not-at-risk、outcome missing 等字段及三条守恒式；尚无填充后的合格 summary，也未见自动验证器运行证据 |
| 一次性评分冻结对象 | `closed-at-design` | prefix package、eligible opaque IDs、prediction/config、代码/环境、scoring script、指标、seed、哈希和双时区时间戳均已列入不可变冻结对象；当前没有授权创建正式对象，实际冻结自然未执行 |
| prior exposure | `blocked-human-or-data` | `DATA_ACCESS_LOG_20260822.csv` 已记录两条重建访问和第二路径的 HUST 公开聚合暴露，但两名真实队员的 prior-exposure declaration 尚未创建/签署，且最初访问时间只能标为 reconstructed |
| confirmation 失败切换 | `implementation-pending` | 已冻结“先停止、书面重决策、不得按误差或好看结果切换、snapshot/角色变化重启审计”；但尚无按无标签资格标准冻结的候选优先顺序。当前 SNL 元数据已明显低于 25-entry 门，下一步应先形成书面 `SNL confirmation gate failed/pending identity proof` 记录，再决定多化学/改题/停止，不能继续等待结果后选择 |

### 8.2 机器可读一致性结果

- `DATASET_ELIGIBILITY_REGISTRY_V0.csv`：13 行、13 个唯一 `campaign_id`；
  `qualified_as_lodo_fold_now=true` 为 0，`confirmation_eligible_now=true` 为 0。
- MATR 已有两个 campaign 行并共享一个 family，二者均
  `requires_joint_family_holdout=true`。
- `SOURCE_LINEAGE_CROSSWALK_V0.csv` 正确把 BatteryLife/MATR 与 BatteryML/MATR 保持为
  unresolved wrapper mapping，没有强行分配给某个 campaign。
- `QUALIFICATION_SUMMARY_TEMPLATE.csv` 的字段可以表达文档中的三条计数守恒式，并包含
  `minimum_sample_gate_id`、规则 ID、manifest hash、生成时间和 guardian。
- `CONFIRMATION_PREFIX_PACKAGE_SPEC.md` 明确相同 opaque ID 命名空间、严格 `1..p`、禁止
  总循环长度/未来轨迹/逐电芯 L80，并要求生成器和环境冻结。
- `DECISION_RECORD_20260822.md` 仍为 `REVISE / 算法开发暂停`，与所有机器可读资格位一致。

### 8.3 最终 Training 判定

**Training No-Go。**

修订已基本关闭协议和保管的设计缺口，但没有关闭数据与人工授权门：当前 0 个正式 LODO
折、0 个确认合格来源、0 份填充并通过守恒/最低样本校验的资格汇总，也没有两名真实队员
的 prior-exposure 声明、口头互审与签字。尤其是固定的 SNL 处理 snapshot 当前只有 18 个
LFP-named 条目，低于预先冻结的 25 个确认可评分案例门；不得降低门槛、合并 wrapper
副本或切换到未审计版本补足。

允许继续的仅是：完成 MATR/HUST/SNL 权利与血缘审计、冻结 Q_ref/L80/排除规则、生成
不泄露个体结局的资格 summary、由真实队员完成 exposure/口头互审，并对 SNL confirmation
候选形成书面门判定。以上全部完成后才能重新申请 `train_authorization`；本次检查不授予
任何训练、调参、正式 LODO 或评分权限。

### 8.4 后续收口核对

**一致。** 主登记已将固定 SNL snapshot 改为
`blocked_minimum_identity_evidence_for_confirmation`，明确 18 个 LFP 命名条目不能证明
达到冻结的 25 例门；数据审计与决策记录均把 LFP 条件 source families 收紧为 2
（MATR、HUST）。协议和审计已透明披露门槛冻结前团队知道 30/18/8 粗计数，但未读取逐
电芯 L80/真实资格数。改用 BatteryArchive raw 或其他 snapshot 必须完整重启角色、身份、
权利和暴露审计；无标签多化学确认资格审计顺序已冻结为
`ISU-ILCC → Tongji → RWTH → Stanford formation`，CALCE/XJTU 不进入主确认候选。

最终结论不变：**Training No-Go**。当前只有设计收口，没有合格数据、确认集、真实队员
签字或训练授权。
