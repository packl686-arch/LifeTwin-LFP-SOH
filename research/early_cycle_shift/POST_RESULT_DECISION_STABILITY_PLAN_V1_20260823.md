# 第 16 周补充分析计划 V1｜接受集合与风险排序稳定性

记录日期：2026-08-23  
分析类型：**post-result supplementary analysis（看过第 13 周平均稳健性指标后的补充描述）**  
确认角色：非预注册、非确认性、不改变第 13 周正式报告

## 1. 为什么现在做

第 13 周正式稳健性报告只比较平均点误差、AURC、80% 风险、区间覆盖/宽度和拒绝率。平均值变化小并不能说明同一批电芯仍被接受：两套决策可能接受完全不同的电芯，却有相似平均误差。

本补充分析在不重训、不改阈值、不接触 Tongji 的前提下，回答四个纯描述问题：接受集合是否稳定、逐电芯决策是否翻转、风险排序是否稳定、哪个 source family 的变化最坏。

## 2. 已见与未见信息

写本计划前已经看见：第 13 周平均稳健性报告、H1/H2 development 结果、当前区间欠覆盖与分数饱和事实。

写本计划前尚未计算：本计划定义的接受集 Jaccard、cell-level 决策翻转率、扰动前后风险排序相关，以及这些量的逐 family 最坏值。

因此结果只能标为 post-result/exploratory，不能回写成原第 13 周预冻结成功门。

## 3. 唯一输入

文件：`authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/robustness_v1/truth_free/robustness_predictions.csv`  
字节数：28,148,961  
SHA-256：`D403DD1B9EE0FDCC99068E2DD5FFC98EF8486819103A6CD48BDFFEEDF2183C01`

不读取 Tongji 输入、Tongji 真值或任何新结果标签。本分析只使用冻结预测表中的 identity、risk score 和 accept/reject。

## 4. 比较单元和对齐规则

每个比较单元由以下字段定义：

`source_family_id × campaign_id × prefix_p × model_seed × robustness_seed × scenario_id`

每个非 baseline 场景与同一 family、campaign、p、model seed、robustness seed 的 `baseline_unperturbed` 对齐。电芯必须按 `physical_cell_id` 一一匹配；重复身份、集合不一致、无效前缀或缺失决策均 fail-closed，不静默删除。

## 5. 冻结指标

### 5.1 接受集 Jaccard

令 baseline 接受集合为 A、扰动接受集合为 B：

`J(A,B)=|A∩B|/|A∪B|`

越接近 1 表示两次接受的是同一批电芯。若并集为空则报告 `not_estimable_empty_union`。

### 5.2 cell-level 决策翻转率

`flip_rate = count(decision_baseline != decision_perturbed) / aligned_cell_count`

同时报告 `accept→reject` 与 `reject→accept` 数量，防止净拒绝率不变掩盖双向换人。

### 5.3 风险排序相关

对同一批电芯的 baseline 与扰动 `joint_risk_score` 计算 Spearman 等级相关，使用平均秩处理并列。若任一侧少于 2 个唯一有限分数，报告 `not_estimable_constant_score`，不得填 0。

### 5.4 逐 family 最坏变化

对每个 `prefix_p × scenario_id`，跨冻结 model/robustness seeds 分别报告：

- 各 family 的 median/min Jaccard；
- 各 family 的 median/max flip rate；
- 可估单元的 median/min Spearman；
- Spearman 不可估单元比例。

“最坏 family”只按上述方向机械选取，不做显著性检验。

## 6. 汇总与边界

- baseline 本身不作为扰动场景重复报告。
- 不跨 p 合并主结论；p50、p100 分开。
- 不把两个 families 的 pooled cell 平均当作主汇总；先单元、再 family。
- 不设事后通过/失败阈值，不声称模型可靠。
- 任何新发现只用于解释当前失败模式和设计下一协议。

## 7. 输出

V1 原计划长目录在 A1 首次写文件时触发 Windows 260 字符路径限制。指标定义不变，V2 机械修复后的新目录缩短为：

`research/early_cycle_shift/week16_outputs/decision_stability_v1_a2/`

计划文件：

- `decision_stability_units.csv`：每个比较单元的四类指标；
- `decision_stability_summary.csv`：逐 p、场景、family 汇总；
- `decision_stability_report.json`：输入哈希、断言、计数和主要描述；
- `decision_stability_manifest.json`：输出哈希与执行环境。

所有输出为新增目录，不覆盖第 13 周正式文件。
