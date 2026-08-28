# 早期循环寿命论文｜20 周总任务板 V1

版本日期：2026-08-23  
计划周期：2026-08-24 至 2027-01-10  
治理：队员互审与双签已取消；见
[`GOVERNANCE_CHANGE_20260822.md`](GOVERNANCE_CHANGE_20260822.md)。

执行权限：用户已授予从开题、数据与实验、论文写作到结题报告的完整自主权限；独立审查只提供质量建议，不是阻断门。科学 fail-closed、许可证和证据等级仍须遵守。

> **唯一当前状态入口：[`CURRENT_STATUS.md`](CURRENT_STATUS.md)。** 本任务板用于保存路线与历史执行队列；任何与 `CURRENT_STATUS.md` 冲突的“待授权、未执行、等待 Tongji”措辞均为 historical/superseded，不得作为恢复训练或打开 Tongji 的依据。

## 总状态

当前已提前完成大部分第 1–2 周设计工作，并提前完成第 3–4 周的三来源数量门。项目门为：

```text
fully_qualified_original_campaigns = 3
qualified_development_source_families = 2
qualified_process_sealed_source_families = 1
qualified_lfp_source_families = 1
source_count_gate_passed = true
multi_chemistry_protocol_revision_frozen = true
family_lodo_split_frozen = true
process_sealed_holdout_role_locked = true
process_sealed_holdout_ready = true
process_sealed_prediction_input_open_authorized = false
development_label_release_plan_frozen = true
development_release_generators_frozen = true
development_label_release_ready = true
metrics_seeds_model_grid_frozen = true
week5_6_pre_authorization_engineering_complete = true
week7_8_pre_authorization_engineering_complete = true
week9_h1_synthetic_analysis_implementation_complete = true
formal_lodo_completed = true
formal_h1_completed = true
formal_h1_status = not_estimable_constant_joint_risk_not_supported
week10_12_h2_synthetic_analysis_implementation_complete = true
analysis_code_supplement_lock_valid = true
analysis_code_supplement_lock_current_version = V2
h2_truth_free_lodo_export_complete = true
formal_h2_development_completed = true
formal_h2_confirmatory_completed = false
week13_target_robustness_scenario_generator_complete = true
week13_descriptive_robustness_reporting_complete = true
formal_robustness_analysis_completed = true
h3_role_locked_target_count = 0
h3_ready = false
protocol_freeze_record_valid = true
locked_confirmation_ready = 0
development_training_authorized = true
process_sealed_holdout_authorized = false
current_h2_confirmation_stopped_before_input = true
new_method_training_no_go_until_new_protocol = true
```

### 2026-08-23 正式执行更新

唯一权威状态现为 [`CURRENT_STATUS.md`](CURRENT_STATUS.md)。用户精确开发授权已签发；MATR/ISU 开发发布、统一 prepare、20 个正式 LODO
折单元、H1/H2 development 分析和第 13 周冻结稳健性范围均已执行。H1 因 20/20 主单元
联合风险常数而 `not_estimable` 且不支持；H2 development 中 p50 与单项打平，p100 联合
80% 风险弱于 uncertainty-only。第 13 周 152,000 行冻结预测经 A1/A2 失败留痕、V7/V8
机械修复/双回执冻结后完成描述性评分。

Tongji 输入、真值与评分仍未打开。当前配置已在输入门前停止确认，不是继续等待授权；第 16–20 周仅可推进不消耗 Tongji 的制图、写作、复现与新协议准备。详细说明见
[`CURRENT_STATUS.md`](CURRENT_STATUS.md) 和
[`LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md`](LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md)。

### Historical / superseded：授权前工程记录

以下第 5–13 周“待授权、真实执行关闭”等段落是执行前的历史快照，现已被 `CURRENT_STATUS.md` 取代，仅用于解释实现顺序和审计血缘。

MATR/ISU 开发包生成器以及指标、seed、模型网格现已冻结，第 5–6 周授权前工程完成。
第 7–8 周授权前工程也已收口：7 类 V1 主候选、源域 CV、选择性分数、区间、family-LODO、
预测 commitment、聚合式密封评分器与 Windows CPU 环境均通过合成验证，协议冻结记录
有效。LSTM/TCN/CyclePatch 经结果前修订保留为后续复现槽，不进入 V1 主网格。在用户
另行签发 `TRAIN_AUTHORIZATION.json` 前，真实开发发布、训练、正式 LODO、H1–H3 和
留出评分仍 No-Go。

第 9 周 H1 的授权前统计实现也已完成：风险分数与结果物理分表，分数哈希和“目标标签
输入数为 0”回执先于标签合并验证；按 campaign/seed 报告相关、配对 AURC、80% 风险、
含并列的四分位组，并以物理电芯为配对 bootstrap 单位。该实现只通过合成测试，不是
H1 科学结果；代码已纳入当前 V2 补充锁，真实执行仍须另行精确授权。

第 10–12 周 H2 的授权前比较器和聚合式一次性密封评分器也已完成合成验证。V3 结果前
补充关闭了跨 LODO 折的阈值泄漏风险：来源阈值按留出数据族、前缀、模型 seed 和方法
独立冻结。truth-free 导出层把 LODO 预测、目标无标签分数、来源交叉拟合分数和零标签
回执组装成 H2 分数/阈值表；其 API 不接收结果表，也不修改冻结 LODO。V2 分析代码锁
机器有效。V1 commitment 没有全部单一分数的 source-threshold action，所以该项固定
报告 `not_estimable`，不能在看真值后补做。H3 仍因没有独立 role-locked few-shot 目标
而阻塞。

第 13 周已冻结 8 个目标前缀稳健性场景与 5 个独立 robustness seed，并完成只接受合成
输入的确定性生成器和描述性报告器。噪声、内部循环缺失和一个联合场景都固定为目标侧、
模型不重训、权重阈值不重选；报告按 campaign 等权后汇总全部冻结 seed，并对无效扰动
单元返回 `not_estimable`。p20、替代 EOL、源训练扰动和 H3 没有混入。代码已纳入 V2
补充锁；真实稳健性执行仍未授权，且当前真实执行入口故意保持关闭。

## 20 周路线与当前进度

| 周次与日期 | 主任务 | 当前状态 | 当前可执行/完成门槛 |
|---|---|---|---|
| 第 1–2 周｜08-24–09-06 | 冻结问题、H1–H3、文献和创新边界 | **冻结范围已完成** | 已形成协议草案、文献矩阵、创新/禁用主张；V6 是 post-result amendment，不能把全流程统称完整预注册 |
| 第 3–4 周｜09-07–09-20 | 筛选至少 3 个合格 campaign 与确认路径 | **数据门、路线与角色已收口** | MATR/ISU development 已执行；Tongji 包准备完成但保持未触碰。外部确认仍为 0 |
| 第 5–6 周｜09-21–10-04 | 统一数据与无泄漏流水线 | **真实开发发布与 prepare 完成** | MATR/ISU 发布包已授权生成并校验；首次 prepare 因跨来源测量语义失败关闭，V4 改为 Q(t)/Q(1) 相对放电保持率后形成 760 行物理分离特征/结果 |
| 第 7–8 周｜10-05–10-18 | 强基线复现 | **7 类候选正式 family-LODO 完成** | 2 family×2 p×5 seed 的 20 个单元完成；p50 选 HGB，p100 选 RF；LSTM/TCN/CyclePatch 仍为未完成复现槽；Tongji 未打开 |
| 第 9 周｜10-19–10-25 | 前缀歧义与可预测性分析 | **正式 H1 完成：不可估计/不支持** | 20/20 主单元联合风险分数均为常数；不填 0、不删单元、不改分数，forecastability/prefix ambiguity 不再作为已支持核心贡献 |
| 第 10–12 周｜10-26–11-15 | 选择性预测方法 | **H2 development 完成；H3 阻塞** | p50 联合与单项打平且排序高度并列；p100 联合 80% 风险弱于 uncertainty-only；当前配置停止确认，H3 无独立目标 |
| 第 13 周｜11-16–11-22 | 消融与稳健性 | **冻结目标前缀范围正式完成** | 152,000 行预测覆盖 8 场景×5 model seed×5 robustness seed×p50/p100；指标变化作描述，无二元成功门；90%区间基线覆盖仅约62.8%/52.6%；p20、替代EOL、源扰动和H3未做 |
| 第 14–15 周｜11-23–12-06 | 留出评价/可选外部确认 | **暂停在 Tongji 输入门前** | 工程通过合成验证，但当前选择性配置不可识别/不可用；不打开输入、真值或评分，Tongji 保留给新协议 |
| 第 16 周｜12-07–12-13 | 统计与六张核心图 | **投稿候选图组 V4 A1 已完成** | 6 图×PNG/SVG/PDF、8 份数据和 manifest 已生成；图1/6版式修复，六图原尺寸视觉复核；图3不再绘制p50伪排序，图6为非因果证据地图；独立重建27/27哈希一致；补充稳定性显示 Jaccard=1/翻转=0 只是 700/700 常数风险下的机械哈希稳定 |
| 第 17 周｜12-14–12-20 | Methods 与 Results | **英文 V0 与证据追溯已完成** | 4,662 词 Methods/Results、37 项证据映射、9 组数字机器复核通过；完整保留负结果、删失、修订时序和 Tongji 未打开边界 |
| 第 18 周｜12-21–12-27 | Introduction、Discussion、Abstract | **完整英文论文 V3 已完成** | V1 8,043 词全文完成后，V2 收窄为 two-source development audit；V3 把六图与完整图注接入正文，16/16 证据审计及删图注负对照通过 |
| 第 19 周｜12-28–01-03 | 自动复现审计与期刊适配 | **完成** | 历史 V1 为192文件宽规则候选；Week20 V2 改成171文件成员锁定/内容扫描清单，纳入正文V3、图V4和竞品矩阵；209项回归测试通过；未发布、无 DOI、未打开 Tongji |
| 第 20 周｜01-04–01-10 | 引用核验、补充材料和投稿决策 | **完成（阶段结题；当前投稿 No-Go）** | 直接竞品矩阵、Q1缺口、正式结题/学习总报告和DOCX已形成；来源级精度A3用60个假设情景说明family数量敏感性且6/6确定性通过；这些设计/文档产物不替代新增来源、删失感知评价和强基线，不虚构 DOI |

## 数据门后的自动决策

1. 若至少 3 个 LFP campaign 来自 3 个独立 families 且全部过门：继续 LFP 主论文。
2. 若 LFP 不足但至少 3 个多化学 campaign 过门：形成新的结果前修订记录，显式加入
   chemistry domain 与 leave-one-chemistry-out，题目不再限定 LFP。
3. 若仍不足 3 个合格 campaign：暂停模型主线，选择 `revise_question` 或 `stop`；不得
   降低 25 例门、合并同源 family 或使用外推寿命补数。

当前命中第 2 条：MATR、ISU、Tongji 构成 3 个合格多化学 families，但只有 MATR 是 LFP；
其中只有 MATR/ISU 是 development，Tongji 是过程封存留出。
因此已经选择 `multi-chem revise`；这不是训练授权，须先完成下列连续执行队列中的协议、
分区、过程封存与标签发布冻结。

## 当前连续执行队列

- [x] 问题、H1–H3、文献矩阵、创新对比和 claims register；
- [x] 资格 registry、source-family crosswalk、访问日志和数据门判定；
- [x] 资格 summary 与确认前缀包的 fail-closed 校验器；
- [x] 取消队员互审/双签并建立自动治理替代规则；
- [x] 建立第 5–6 周 canonical cycle-life 数据契约 V0；
- [x] 实现通用 p=50/100 读取接口、L80/删失、family-LODO、source-only scaler、snapshot manifest 与 17 项合成测试；
- [ ] 实现 MATR、HUST、SNL、UConn 及多化学来源的数据特定适配器（MATR/HUST/SNL direct-prefix、ISU/Tongji 资格适配器和 Tongji V1 prefix-only 包已完成；UConn 待官方字节，不再阻塞已选多化学路线）；
- [ ] 为 MATR、HUST、SNL、UConn 逐一形成可冻结 snapshot/manifest（MATR 已通过单来源资格门；HUST 两个表示与 SNL 原始表示均已冻结并按观察事件门失败；SNL 处理表示另按确认身份门失败；UConn 待完成）；
- [x] 多化学备用逐源数量门（ISU-ILCC 与 Tongji 均完成官方 raw 快照、身份、结果前规则和双地标资格；与 MATR 合计 3 个合格 families，其中 MATR/ISU 为 2 个 development families、Tongji 为 1 个过程封存 family；RWTH/Stanford 不再为凑数下载）；
- [x] 冻结多化学协议修订、source-family LODO、MATR/ISU development、Tongji 过程封存留出角色和 development-label release 计划；
- [x] 生成并验证 Tongji outcome-free opaque-ID 前缀包，关闭过程封存 package/custody 准备门；V0 失败保留，V1 共同队列 78；当前配置停止在输入门前；
- [x] 冻结并执行 MATR/ISU development-release 生成器与精确输出 manifest；
- [x] 冻结主风险、AURC、80%接受点、区间、seed、候选模型和 H1–H3 成败条件；
- [x] 用合成数据实现共享特征、7 类经典候选、源域 CV、交叉拟合不确定性、联合分数与区间；
- [x] 实现 family-LODO/预测 commitment/密封评分编排并冻结 Windows CPU 环境；LSTM/TCN、CyclePatch 以无结果修订保留为后续复现槽，不进入 V1 主网格；
- [x] 生成并验证 `PROTOCOL_FREEZE_RECORD_V1_20260823.json`；该记录不生成或替代训练授权；
- [x] 第 9 周 H1 分表评估、分数冻结回执、campaign/seed 统计和主张判断已正式执行；结果为 20/20 常数、不可估计且不支持；
- [x] 第 10–12 周 H2 development 比较已正式执行；p50 打平、p100 联合弱于 uncertainty-only；聚合式过程封存评分器只做合成验证，Tongji 未执行；
- [x] 集成 LODO→H2 源百分位/源阈值的 truth-free 导出：不接收目标结果，按留出 family×前缀×seed×方法冻结阈值并生成哈希回执；
- [x] 冻结并正式执行第 13 周目标前缀噪声/缺失场景、确定性扰动生成器及 campaign-macro/冻结 seed 描述性报告；
- [x] 生成并验证 `ANALYSIS_CODE_SUPPLEMENT_LOCK_V2_20260823.json`，纳入 H1、H2 导出/评估/密封评分和第 13 周报告；机器有效不构成授权；
- [x] 冻结 H3 readiness gate：当前无独立 few-shot 目标、样本量网格和宽度容忍值，Tongji 明确不可复用；该门保持 Blocked；
- [ ] H3 须先有独立 role-locked few-shot 目标和结果前样本量网格；不得复用 Tongji 过程封存角色；
- [x] 真实第 7–13 周冻结范围已完成；任何新方法训练须先建立新协议、扩充 source families 并通过结果前数据/可识别性门。
