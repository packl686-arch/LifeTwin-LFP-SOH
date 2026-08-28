# 阶段决策记录｜2026-08-22

决策：**REVISE；数据资格审计继续；算法开发暂停。**

这是一份阶段记录，不是 V1 机器冻结记录，也不是研究成功/失败结论。队员互审与签字门
已由后续 `GOVERNANCE_CHANGE_20260822.md` 取消。

## 决策依据

1. 第二路径首轮独立复核给出 `conditional_pass_revise_before_freeze`，识别出 6 个
   P0 协议问题；第二轮复核确认 4 个通过、1 个协议通过但待逐库实施、1 个
   campaign/family 问题需修订。登记表随后已拆分 MATR campaign/family、修正独立资格
   布尔字段并补上四阶段过程封存接口；历史人员复核建议不再是当前门禁。
2. 新纳入的直接文献进一步收窄了创新空间：电池寿命 Conformal 区间、跨数据集
   zero-shot/prefix adaptation、Bayesian prefix pooling 以及条件方差拒绝均已有先例。
3. 数据门没有通过：MATR 后续已完成 140 文件/135 ID、许可、活动归属、p50/p100 与
   观察 L80/删失门，成为第 1 个合格原始 campaign；HUST 官方 Mendeley v2 原始快照与
   Zenodo 处理快照的事件数均为 0；SNL 本地原始 30 对表示随后完成资格，但两个地标都
   只有 7 个观察事件，固定处理 snapshot 又只能证明 18 个 LFP 命名条目；UConn 仍是
   页面级条件候选。当前 `fully_qualified_original_campaigns=1`、
   `conditional_lfp_source_families=1`、
   `locked_confirmation_ready=0`。
4. 在数据版本、许可、物理身份、p=50/100 地标在险、真实 L80 与删失均未过门时开始
   训练，会把不可解释的选择偏差和血缘重复固化进后续结论。
5. AI-only 阶段已实现资格 summary、确认前缀包和第 5–6 周通用无泄漏流水线，并以
   合成/静态 fixture 通过 35 项相关测试（既有门 18 项、通用数据层 17 项）；这些工具
   始终保持训练、正式 LODO、确认发布与评分权限为 `false`，直到数据门和机器冻结记录
   同时通过。
6. 全仓回归共 `907 passed / 36 failed / 1 skipped`。36 个失败全部位于冻结
   V0.15/V0.16 环境链：当前环境为 `numpy 2.5.2 / duckdb 1.5.5`，冻结测试要求
   `numpy 2.5.1 / duckdb 1.5.4`；未修改冻结版本或把该结果写成全仓通过。Ruff 全仓通过。

## 允许继续

- 修订协议并运行机器一致性/泄漏测试；
- 文献全文与引用追踪；
- 数据权利、版本、身份、schema、前缀和删失资格审计；
- 标签保管、访问日志和哈希清单设计；
- 多化学体系备用路线的无标签初筛。
- UConn 64-cell 候选的文件清单、snapshot、family crosswalk 与无标签资格审计。

## 暂停

- 寿命模型或拒绝模型训练与调参；
- H1–H3 正式检验；
- 使用目标标签选择数据版本、EOL、阈值、邻居数或成功条件；
- 打开 SNL pkl、预计算 life labels 或确认集结果；
- 对外声称新颖、有效、跨数据集更可靠或已有三个合格 LFP 数据集。

## 下一决策门

只有同时满足下列条件，才讨论 `train_authorization`：

1. 至少 3 个原始实验 campaign 通过权利、版本、物理身份和 crosswalk，且来自 3 个
   可视为相互独立的 source families；
2. 每个 campaign 对 p=50/100 给出不泄露个体结果的地标/L80/删失资格汇总；
3. LODO 与 source-family 去重表冻结；
4. 开发集与过程封存留出候选的血缘完全隔离，受限汇总与一次性评分链可执行；
5. V1、逐 campaign 规则、分区、指标、代码和环境均生成机器可读哈希冻结记录。

若截至 2026-09-20 仍不足 3 个合格 LFP campaign，或不足 3 个独立 source families，
则按计划在
`continue_multi_chemistry / revise_question / stop` 中形成新的书面选择，不能静默放宽门槛。

## 治理状态

- 历史 AI 第二路径复核：已完成两轮，仅保留技术审计记录。
- 队员互审、双签与队员 B 保管：`cancelled_by_user`，不再等待。
- AI-only 连续推进：已启用；当前允许公开元数据、协议、schema、合成校验和通用流水线。
- 独立人员复核：`false`；不得暗示存在。
- V1 机器冻结：未完成。
- 训练授权：`false`。

## 2026-08-23 进展附记

MATR 聚合 validator 已返回 `declared_qualified_pending_train_policy_gate`：p50/p100 各
135 个候选、134 个完整且在险、83 个观察 L80、51 个右删失、1 个前缀不足，共同观察
事件 83。该结果只把项目从 `0/3` 推进到 `1/3`，没有改变本记录的 REVISE、算法暂停和
Training No-Go 决策。

HUST 原始官方归档的后续资格审计同样返回 p50/p100 各 77 个在险、0 个观察 L80、77 个
右删失，聚合 validator 为 `blocked_as_designed` 且结构问题为 0。该结果关闭了“换原始
HUST snapshot 可能过门”的条件路径，但不改变阈值、删失规则或本记录的算法暂停决定。

SNL 本地原始表示的 V1R1 资格审计返回 p50/p100 各 28 个在险、7 个观察 L80、21 个
右删失、2 个前缀不合格，共同观察事件 7；聚合 validator 同样为
`blocked_as_designed` 且 `issues=[]`。第一次 V0 结构失败与第一次 V1 输出 schema 偏差
均原样保留，V1R1 只修正聚合原因字段格式，没有改变规则或计数。SNL 不增加合格或条件
family，Training No-Go 不变。

ISU-ILCC 随后完成两个官方 raw ZIP 的完整哈希、251-ID 三方守恒、有界流式解析和两次
独立全量地标资格。p50/p100 各有 203 个观察 L80，共同观察事件 203，validator 为
`declared_qualified_pending_train_policy_gate` 且 `issues=[]`。项目由此从 `1/3` 推进为
`2/3` 个合格开发 families；但 ISU 是 NMC、与 UConn 共同 family，当前合格 LFP family
仍只有 MATR，确认集仍为 0。本记录的 REVISE、算法暂停和 Training No-Go 决策不变。

Tongji revision 2 随后完成三个官方 cycling ZIP 的精确快照、66/55/9 共 130-ID 守恒、
结果前规则和两次独立 EOF 资格读取。p50/p100 分别观察 85/63 个 L80，共同事件 63，
validator 为 `declared_qualified_pending_train_policy_gate` 且 `issues=[]`。项目由此达到
`3/3` 个合格开发 families 的来源数量条件，但只有 MATR 是 LFP，且过程封存、标签发布、
多化学协议和 family-LODO 未冻结。阶段选择因此从“继续寻找第 3 家”推进为
`multi-chem revise`；REVISE、算法暂停和 Training No-Go 仍不变，直至另行生成
`TRAIN_AUTHORIZATION`。

随后 A3 冻结 MATR/ISU development 与 Tongji process-sealed holdout 角色。Tongji 前缀
包 V0 因真实 CSV 行顺序不满足停止哨兵假设而 fail closed；失败发生在包和预测承诺前，
身份与结局未导出，同一 package ID 没有重试。结果无关的 V1 访问规则在新一轮真实读取前
冻结，只扫描全文件 cycle-control 列并仅数值化 `cycle<=p` 的容量。V1 最终得到 p50 100
cells/5,000 rows、p100 78 cells/7,800 rows、共同 78，机器校验 issues 为空，映射与 key
在仓库外只读封存。A4 因而把 `process_sealed_holdout_ready` 置为 true，但目标输入打开、
开发标签释放、训练、正式 LODO 和评分仍全部为 false。

随后第 5–6 周授权前工程收口：MATR/ISU development-release 生成器、精确输出清单、
资格计数和授权先于原始源访问规则已冻结，但未生成真实包或逐电芯标签。实验设计锁进一步
冻结绝对对数寿命主风险、AURC、80% 接受点、90% 区间、随机与 bootstrap 规则、五组
seed、经典/深度/近期强模型候选和 H1–H3 成败条件。共享特征、7类经典候选、源域内层
CV、交叉拟合不确定性、歧义/domain/uncertainty 分数和源域区间只在合成 fixture 上实现，
108 项集成测试通过。A5 因此把第 5–6 周授权前工程标为完成并进入第 7–8 周合成实现，
但 family-LODO 编排、LSTM/TCN、CyclePatch、最终环境、协议冻结记录和真正授权未齐；
Training No-Go、Tongji 输入关闭和一次性评分关闭均不变。
