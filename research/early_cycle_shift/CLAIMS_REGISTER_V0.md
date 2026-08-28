# 论文主张登记表 V0

版本日期：2026-08-22  
适用范围：`research/early_cycle_shift/` 新论文方向。旧 LifeTwin 事实仍受
`competition/EVIDENCE_AND_CLAIMS.md` 约束。

## A. 当前可以直接表述的事实

| 类型 | 当前允许表述 | 证据 |
|---|---|---|
| 范围决策 | 新论文候选主任务已从真实 15–25 年 SOH 转为早期循环寿命的跨数据集可靠性与拒绝问题 | `RESEARCH_QUESTION_AND_HYPOTHESES_V0.md`；这是研究计划，不是实验结论 |
| 既有资产 | 仓库已有物理电芯身份审计、固定前缀特征、未来标签隔离、Conformal 工具和结构化拒绝机制，可作为新基准的工程起点 | `src/lifetwin/data/`、`features/`、`evaluation/probabilistic.py`、`models/calendar_v4_hybrid.py` |
| BatLiNet | BatLiNet 以电芯间学习处理多老化工况；公开正文含 MIX-100/MIX-20 和使用少量目标化学标签的跨化学迁移 | DOI `10.1038/s42256-024-00972-x` |
| BatteryLife | BatteryLife 是 KDD 2025 的多数据集与多方法循环寿命基准，官方仓库提供数据与代码入口 | DOI `10.1145/3711896.3737372`；官方 GitHub |
| BatteryLife 分区 | v7 主实验采用大域内物理电芯随机 6:2:2；seen/unseen 是老化条件重叠，不是完整数据集 LODO | `BATTERYLIFE_V7_FULLTEXT_NOTE_20260822.md` |
| 选择性预测 | 通用机器学习已有 reject option、SelectiveNet 和 risk–coverage 评价 | Geifman & El-Yaniv (2019)；Hendrickx et al. (2024) |
| 最接近的电池工作 | Zou et al. (2026) 已检索相似早期电芯并聚合邻居 EOL/轨迹；Jones et al. (2022) 已在电池域偏移下按预测不确定性筛选预测 | DOI `10.3390/batteries12080284`；DOI `10.1038/s41467-022-32422-w` |
| 双拒绝先例 | Feng et al. 已在时间序列预测中组合 ambiguity 与 novelty rejection | `arXiv:2503.19656`；正式版本仍待复核 |
| 条件方差拒绝先例 | Zaoui et al. (2020) 与 Noskov et al. (2024) 已把条件方差/其估计不确定性用于回归拒绝 | NeurIPS 2020；PMLR 222 |
| 电池寿命 Conformal 先例 | Liu et al. (2026) 已在 MATR/Severson 家族 124 个 LFP 电芯上以首 100 循环、Random Forest 和 Conformal 输出寿命区间 | DOI `10.32604/ee.2026.074783`；单数据家族，不是 LODO |
| 跨数据集前缀先例 | Zhang et al. (2026) 已在 NASA/CALCE/HUST/MIT 上研究 zero-shot 与 prefix-adapted foundation-model 寿命预测 | DOI `10.1016/j.egyai.2026.100771` |
| 前缀层次建模先例 | Zhang, Feng & Jiang (2026) 已提出 prefix treatment 与 Bayesian partial pooling，并含 Oxford 电池外部案例 | DOI `10.37965/jdmd.2026.1320` |
| Conformal 边界 | 普通有限样本覆盖依赖交换性；covariate shift 扩展还需要额外条件，如可得或可准确估计的密度比 | Tibshirani et al. (2019)；Barber et al. (2023) |
| 术语边界 | `forecastability` 不是新词；ForeCA 已用它表示谱熵意义上的时间序列可预测性 | Goerg (2013) |
| UConn LFP 候选 | UConn 官方页公开一项 64 节商业 LithiumWerks APR18650M1B LFP/石墨老化活动，标注 11 种条件、至 80% EOL 和 CC BY 4.0；当前只完成公开元数据级登记 | `PUBLIC_DATA_SOURCE_AUDIT_20260822.md`；官方 UConn REIL Datasets 1 |

## B. 必须带限定词的候选表述

- “新研究问题”：只能说**候选问题/待冻结方向**，不能说已经完成或验证。
- “prefix-label ambiguity”：只能说**候选操作定义**；在 H1 通过前不能称为有效风险指标。
- “跨数据集”：只有完整数据集留出才写 LODO；混合数据集内随机测试只能按原协议命名。
- “外部测试”：必须说明数据集、物理电芯数、化学体系、EOL 定义和是否看过真值。
- “过程封存留出”：同一路径预测先哈希、真值后评分时，只能称
  `process-sealed retrospective holdout evaluation`，不得称人员独立或外部确认。
- “外部确认”：只有非参赛队员外部保管方实际完成一次性评分，且访问暴露记录完整时，
  才称 `custodian-scored external confirmation`；仍不得直接称“完全盲测”。
- “预测区间”：零目标域标签下只能报告经验覆盖，除非明确列出并检验形式保证的假设。
- “LFP 论文”：只有在至少 3 个合格 LFP campaign、且来自 3 个可视为独立的 source
  families，通过身份、标签、许可和分区审计后
  才能限定为 LFP；否则必须按多化学体系研究处理并分化学报告。
- “更可靠”：必须对应预注册的风险、coverage 工作点、区间覆盖或最差数据集指标。
- “少量目标域校准”：必须给出校准电芯数，并与最终目标测试电芯物理隔离。
- “BatteryLife 标签”：必须说明其原论文允许阈值上方 2.5% 窗内线性外推且 CALB 用
  90% EOL；本项目若坚持删失原则，必须自行重算，不能沿用后仍称真实 `L80`。

## C. 当前禁止表述

1. “我们首次提出 forecastability / 拒绝预测 / risk–coverage / 多数据集电池预测。”
2. “已经证明前缀歧义越高，寿命误差越大。”H1 尚未运行。
3. “联合拒绝优于 BatLiNet、BatteryLife 或普通不确定性。”H2 尚未运行。
4. “Conformal 在任意未见电池数据集上保证 90%/95% 覆盖。”
5. “已经拥有至少 3 个合格 LFP 数据集。”当前只有 MATR 一个合格 campaign；HUST 的
   官方原始与处理快照都因观察事件为 0 而失败；SNL 原始本地表示虽各有 28 个在险但
   只有 7 个观察事件，处理 snapshot 又只能证明 18 个 LFP 命名条目；UConn 仍为唯一
   条件候选。
6. “未达到 80% SOH 的电芯也有完整寿命标签。”删失样本不得外推伪造标签。
7. “BatLiNet 使用 leave-one-dataset-out/零目标域标签/拒绝预测。”首轮全文核验不支持。
8. “BatteryLife v7 已经采用完整 LODO，并报告了预测区间、拒绝、风险—覆盖曲线或 AURC。”没有；其主基准是各大域内按物理电芯随机 6:2:2 划分，seen/unseen 指老化条件是否与训练集重叠。
9. “首次用相似早期电芯/邻居寿命分布预测 EOL。”Zou et al. (2026) 已有直接工作。
10. “首次把歧义与 OOD 结合做时间序列拒绝。”Feng et al. 已有双拒绝预印本/会议条目。
11. “首次在电池域偏移下按不确定性拒绝。”Jones et al. (2022) 已展示按置信度保留预测。
12. “现有 LifeTwin 已验证循环寿命跨数据集精度。”旧结果的任务、数据与证据角色不同。
13. “真实预测 15–25 年”“已验证海辰电芯/电站”“企业级精度”。
14. 将 NASA 四个第三方 CSV、Naumann 条件均值或 Geisbauer 120 天筛查改称新论文确认集。
15. 为获得好看结果而在查看完整 LODO 测试结果后改变 EOL、前缀、分区、seed 或成功条件。
16. “首次将 Conformal 用于电池寿命预测。”Liu et al. (2026) 已有直接先例。
17. “首次做跨数据集 zero-shot / 早期前缀电池寿命预测。”Energy and AI 2026 已有直接先例。
18. “首次做 uncertainty-aware prefix pooling。”JDMD 2026 已有直接先例。
19. “首次用局部条件方差或邻域标签离散决定回归拒绝。”通用 selective regression 已覆盖。
20. “当前已有一个可锁定外部确认集。”SNL 原始表示是已暴露的开发资格路径且事件门
    失败，处理 snapshot 也过不了最低身份门；UConn
    64-cell 只是预留的过程封存留出候选，其 snapshot、样本映射、前缀和标签资格仍未通过，
    当前也没有非队员外部保管方。
21. “SNL 已完成完全盲测/盲法确认。”当前没有正式评分；原始表示已在开发路径读取
    cycle_data 的冻结资格字段并导出聚合计数，处理表示也有公开汇总与文件名级暴露，
    均须写入 prior-exposure 声明。
22. “UConn 64-cell 已经是完全盲确认集/第三个合格 LFP 数据集。”目前只看过官方公开
    汇总，角色尚未锁定，也没有读取或核验逐电芯资格。

## D. 允许升级主张的证据门

| 候选主张 | 升级前必须满足 |
|---|---|
| H1 成立 | 至少 3 个合格原始 campaign 且来自 3 个独立 source families；p=50/100 分别满足 L80>p；共同幸存者敏感性分析；预定相关/分层分析；按数据集方向稳定；完整负结果报告 |
| H2 成立 | 同 coverage 的配对比较；随机、单分量和最强普通不确定性基线；多 seed；最差数据集不恶化 |
| H3 成立 | 目标校准/最终测试物理隔离；样本量预定；同时报告覆盖偏差和区间宽度；不偷换零样本保证 |
| LFP 专用 | 3 个 LFP campaign 来自 3 个独立 source families，并通过许可、身份、前缀、EOL 和 LODO 资格门 |
| 过程封存留出 | 与开发 campaign 血缘隔离；权利和版本通过；受限评分器不向开发过程输出个体真值；代码/配置/指标/成功条件先冻结；预测先锁定并哈希；正式运行一次；明确 `independent_human_review=false` |
| 外部确认 | 满足过程封存全部门，并由非参赛队员外部保管方执行一次性评分；披露所有公开汇总与先前访问 |
| “新颖” | 检索式、日期、数据库、全文证据、向前/向后引用和排除理由可复现；没有直接同构工作；用限定范围表述。AI 检索不冒充两人独立复核 |
