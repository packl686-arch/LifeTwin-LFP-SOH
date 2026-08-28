# 文献检索日志｜2026-08-22

状态：**范围检索启动，不是系统综述完成声明**

## 1. 检索问题

1. 早期循环寿命预测是否已有跨数据集或跨化学强模型？
2. 是否已有工作把早期前缀歧义直接用于电池寿命拒绝？
3. selective regression、reject option、risk–coverage 和 AURC 的基础工作是什么？
4. Conformal 在 covariate shift、非交换数据和少量目标域校准下分别需要什么条件？
5. `forecastability` 是否已有明确定义，是否与候选“前缀—寿命标签歧义”冲突？

## 2. 本轮使用的来源

- OpenAlex：题名/主题检索、DOI、作者、摘要和开放全文入口。
- arXiv：BatteryLife v7、Conformal 教程、CQR 等版本与摘要。
- 期刊官网：Nature Machine Intelligence 的 BatLiNet 全文 HTML。
- PMLR：SelectiveNet 和 Forecastable Component Analysis 的官方页面/BibTeX。
- NeurIPS Proceedings：Conformal Prediction Under Covariate Shift 的官方摘要页。
- 官方代码仓库：`Ruifeng-Tan/BatteryLife`。
- 官方补充材料：BatLiNet Springer Nature Supplementary Information。
- 2026 年最新直接工作：Nature、Energy Storage Materials、Joule、Nature Communications
  和 Batteries 的期刊官网/正式 PDF。
- 仓库既有一手索引：`docs/references.md`。

通用 `research_search` 路由在本次会话返回 `search_unavailable`，Semantic Scholar 连接器
返回 `ECONNREFUSED`。因此本轮改用上述一手/学术连接器，并把检索完整性列为阻塞。

## 3. 主要检索式

以下为实际使用或等价的核心检索式：

```text
BatLiNet battery lifetime prediction
BatteryLife battery lifetime prediction dataset
selective prediction abstention regression risk coverage AURC
conformal prediction covariate shift weighted conformal
Predicting battery lifetime under varying usage conditions from early aging data
Statistical learning for accurate and interpretable battery lifetime prediction
BatteryML open-source platform battery degradation ICLR 2024
SelectiveNet integrated reject option
Conformalized Quantile Regression
forecastability time series entropy ambiguity prediction difficulty
Forecastable Component Analysis Goerg ICML 2013
ambiguity rejection novelty rejection machine learning reject option survey
```

## 4. 首轮纳入标准

- 与以下至少一项直接相关：早期循环寿命、跨数据/跨工况、选择性回归、跨域 Conformal、
  forecastability/ambiguity。
- 优先已发表论文、官方 proceedings、作者仓库和 DOI 元数据。
- 论文主张与代码/数据许可分开记录。
- 摘要级证据不用于断言“论文没有某方法”；只能写“当前摘要/入口未显示，待全文确认”。

## 5. 首轮排除/降级规则

- 仅做 SOH 当前状态估计、与寿命前缀任务无直接关系的论文不进入核心矩阵。
- 仅新闻、二手博客、搜索摘要不作为最终引用。
- 不能确认正式出版信息的候选先保留在检索笔记，不进入 BibTeX 主表。
- 旧 LifeTwin 合成 25 年、Naumann 条件均值和 Geisbauer 短期日历数据不进入新主任务矩阵。

## 6. 核验等级

1. `full_text_official`：已看期刊/proceedings 官方全文或完整 HTML。
2. `abstract_plus_official_repo`：已看正式摘要与作者仓库，但方法细节仍待全文核验。
3. `metadata_abstract`：DOI、题名、作者和摘要已核验。
4. `candidate_only`：只发现入口，不能进入创新结论。

当前 BatLiNet 与 BatteryLife 均为 1；多数方法论文为 1–3。见
`literature_matrix.csv` 的逐行状态。这里的等级只表示本轮读到了什么，不等于论文质量、
数据许可或本研究可复用资格。

## 7. 首轮留下的下一轮要求（执行结果见第 8–10 节）

- [已完成] 下载/精读 BatteryLife arXiv v7，逐项搜索 `abstain`、`reject`、`uncertainty`、
  `risk-coverage`、`leave-one-dataset-out`、`unseen domain`。
- [已完成] 打开 BatLiNet supplement，记录所有数据集的样本数、分区和重复表示规则。
- [已完成首轮] 从 Hendrickx 2024 的参考文献中追踪 selective regression 与 AURC 的原始定义。
- 组合检索：`battery lifetime` × (`abstention` OR `selective prediction` OR `reject option`)
  × (`dataset shift` OR `domain shift`)。
- 组合检索：`early-cycle` × (`ambiguity` OR `identifiability` OR `nearest-neighbor label dispersion`)。
- 对所有候选做可复现的向前/向后引用追踪，记录数据库、日期、检索式和排除理由；队员
  独立复核环节已取消，不声称两人复核。

## 8. 2026-08-22 第二轮更新

- 已完成 BatteryLife arXiv v7 全文与官方代码提交
  `3b17bb53202e10711deae0448c91f84144bb3dd9` 的方法级核验。
- 已确认 BatteryLife 的 seen/unseen 是老化条件标签，不是完整数据集 LODO；其 DA
  代码损失直接使用目标域训练标签。
- 已完成 BatLiNet Supplementary Information；Code Ocean capsule 可定位，但本轮
  返回 403，许可证保持未确认。
- 新发现 Zou et al. (2026) 已实现相似前缀历史电芯检索、邻居 EOL 聚合和 analogue
  dispersion；这是当前最接近工作。
- 新发现 Feng et al. 已组合时间序列 ambiguity 与 novelty rejection；双拒绝结构不再
  是可主张的创新。
- 已纳入 Discovery Learning、2026 unseen-condition meta-learning、Jones et al. 的电池
  不确定性筛选和 Attia et al. 的早期信号极限观点。

下一轮优先级改为：对 Zou 2026、Feng 最终会议稿和近邻条件方差拒绝做引用追踪，寻找
是否已有“邻居最终标签离散度 + LODO + AURC”的直接同构工作；BatteryLife/BatLiNet
不再停留在摘要级比较。

## 9. 2026-08-22 第三轮更新

- Noskov, Fishkov & Panov (ACML/PMLR 2024) 已通过官方全文核验。该工作把条件方差及其
  估计不确定性用于非参数回归拒绝，因此“局部标签离散/条件方差拒绝”不是可主张的新概念。
- Liu et al. (Energy Engineering, 2026) 已通过出版社全文核验：使用 MATR/Severson
  家族的 124 个 A123 LFP 电芯、前 100 循环、Random Forest 与 Conformal 区间；
  未采用跨完整数据集 LODO。由此禁止“首次做电池寿命 Conformal 区间”的表述。
- Zhang et al. (Energy and AI, 2026) 的官方页面确认了 NASA、CALCE、HUST、MIT
  之间的 foundation-model zero-shot 与 prefix-adapted 寿命预测。因此禁止泛称
  “首次跨数据集早期前缀预测”；本研究只能检验固定地标、L80 资格、风险排序与拒绝增量。
- Zhang, Feng & Jiang (JDMD, 2026) 的官方页面确认了前缀处理、Bayesian partial
  pooling 与电池外部案例。因此也不能把“不确定性感知的前缀寿命建模”写成首创。
- Feng et al. 同题工作已出现在 ICASSP 2026 官方议程；最终 DOI/正式稿仍未锁定，
  暂按“会议条目已确认、最终稿待核验”管理。

## 10. 第三轮数据来源检索

- HUST 原始数据以 Mendeley Data v2、DOI `10.17632/nsc7hnsg4s.2` 为权威入口，
  页面列出 77 个 LFP/石墨 1.1 Ah 电芯和 CC BY 4.0。
- SNL 的论文任务与工况通过 OSTI/DOI `10.1149/1945-7111/abae37` 核验；
  Battery Archive 当前下载入口需申请，页面未给出清晰的数据集许可证。
- BatteryLife 当前处理包通过 Zenodo 记录 `10.5281/zenodo.19688272` 核验。
  仅下载 README 与 SNL 压缩包做文件级中央目录审计；未解压、未反序列化、未读取容量或
  生命周期标签，且没有下载 `Life labels.zip`。
- BatteryML/BatteryLife/BatLiNet 被登记为聚合器或工具层，不能当作三个独立原始
  campaign 来满足 LODO 数据集数量。

详细资格结论见 `../DATASET_AUDIT_REPORT_20260822.md`。截至本轮，没有任何候选同时
通过原始 campaign 身份、固定前缀、L80 可观测性、权利、快照和标签隔离全部门禁。
