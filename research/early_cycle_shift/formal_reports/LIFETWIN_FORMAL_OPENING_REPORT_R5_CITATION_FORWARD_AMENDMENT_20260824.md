# LifeTwin 开题报告 R5 引用链前向修订层

> **文件属性：FORWARD CITATION AMENDMENT / 非同期提交件 / 非独立完整报告**  
> 真实生成日期：2026-08-24。基准正文是
> `LIFETWIN_FORMAL_OPENING_REPORT_RETROSPECTIVE_RECONSTRUCTION_R4_20260824.md`。
> 本文件只前向替换 R4 的“直接竞品差异”与“参考文献”部分，不改写 R4，不倒签，
> 不改变任何科学结果、来源角色、A34 状态或 JCR Q1 No-Go 判断。R4 DOCX/PDF 保持历史
> 快照；后续生成完整 R5 DOCX/PDF 时才可合并本修订。

## 一、共享编号规则

开题、中期和英文竞品矩阵统一使用
`../literature/formal_report_reference_catalog_v1_20260824.csv` 的编号。英文稿仍使用
`references.bib` 的 Pandoc key；
`../manuscript/DIRECT_COMPETITOR_CITATION_MAP_V1_20260824.csv` 负责 key 与编号的机器映射。
没有 DOI 的论文只保留共享文献库中已核验的正式会议页、PMLR 页或 arXiv 地址，不补造 DOI。

用于方法背景而非逐项竞品比较的证据包括：可解释统计学习 [2]、跨工况早周期预测 [3]、
拒绝选项综述 [7]、协变量漂移下的保形预测 [10]、非交换性下的保形预测 [11]，以及早期
电化学信号可预测性边界 [12]。这些文献不能替代本项目自己的跨来源实证。

## 二、替换 R4 第六节：直接竞品差异与可执行比较计划

下表每一项外部工作都给出显式编号。表中“已核验特点”仍受当前本地证据范围约束；没有
完成同任务、同终点、同来源折分和同预算复现前，不作优越性结论。

| 直接近邻 | 引用 | 已核验特点 | 与 LifeTwin 的真实差异 | 本项目完成门 |
|---|---:|---|---|---|
| Severson ΔQ(V) | [1] | 单一 MATR/A123 LFP 家族；早周期曲线特征；点寿命预测 | 电池专用强特征基线；LifeTwin 强调完整来源留出和拒绝门 | 在兼容 p100 输入上按正式定义复现，不得用低信息近似冒名 |
| BatteryML | [4] | 多数据集统一预处理与模型接口 | 适配与复现平台更成熟；标准化本身不是 LifeTwin 创新 | 固定代码、数据版本、许可和共同终点后仅作为适配层比较 |
| BatteryLife/CyclePatch | [5] | 16 个整合数据集；广泛模型清单；主要是构造域内物理电芯拆分 | 数据和模型广度远强于当前 LifeTwin；终点外推/排除与右删失规则不同 | 固定提交、许可和原始轨迹；分开零样本与有标签目标适配 |
| BatLiNet | [6] | 多化学体系、多老化条件；跨电芯深度学习；含少量目标标签迁移 | 预测基线更强、更广；LifeTwin 不能声称跨数据集算法首创 | 用正式版本、相同终点/折分/预算；字段不兼容时明确不可公平比较 |
| 一般回归拒绝 | [8] | 条件方差式拒绝 | 拒绝规则已有理论先例 | 只在样本量与假设可信时执行；否则预声明不可估 |
| 选择性非参数回归 | [9] | 检验式拒绝与估计不确定性 | “局部方差风险”不是 LifeTwin 首创 | 冻结可估门并报告来源级失败，不按结果放宽 |
| Meta-learning | [13] | 3 个数据集、271 个电芯；面向未见工况分布 | 更强迁移方法近邻；未必等同完整来源家族零标签留出 | 审计 supplement、目标暴露和来源 crosswalk 后再进入模型矩阵 |
| Foundation cross-dataset | [14] | 4 个公开数据集；区分 zero-shot 与前缀适配 | 直接覆盖跨数据集预测；当前 LifeTwin 没有 foundation-model 优势证据 | zero-shot、前缀适配和少样本目标标签分别报告 |
| Retrieval-augmented priors | [15] | 早期退化相似电芯检索与轨迹先验 | “邻域歧义/相似前缀”不是 LifeTwin 首创 | 公平比较检索预测和区间，再做风险分数可识别性门 |
| Discovery Learning | [16] | 极少实验与工业级 pouch-cell 证据 | 证据广度和前瞻实验更强，不能用治理模块替代 | 完整核验目标暴露、终点与执行代码后再做定量比较 |
| 电池寿命保形区间 | [17] | 单家族 cell-isolated 校准与经验覆盖 | LifeTwin 不能声称首创电池寿命区间 | 作为同家族交换性参考，与零标签跨来源校准分开比较 |
| Ambiguity + novelty rejection | [18] | 通用时间序列中的歧义与新颖性拒绝；当前共享库记录为预印本 | 两类分数组合不是 LifeTwin 首创 | 保留预印本状态，核验最终版本后再冻结可执行比较 |

## 三、替换 R4 第十四节：共享参考文献

以下编号与中期报告引用修订层完全一致；元数据来自共享 `references.bib` 与编号目录。

| 编号 | work key | 文献 |
|---:|---|---|
| [1] | Severson2019DataDriven | Severson, K. A. et al. Data-driven prediction of battery cycle life before capacity degradation. *Nature Energy* 4, 383–391 (2019). DOI: 10.1038/s41560-019-0356-8. |
| [2] | Attia2021Statistical | Attia, P. M., Severson, K. A. & Witmer, J. D. Statistical Learning for Accurate and Interpretable Battery Lifetime Prediction. *Journal of The Electrochemical Society* 168(9), 090547 (2021). DOI: 10.1149/1945-7111/ac2704. |
| [3] | Li2024VaryingUsage | Li, T. et al. Predicting battery lifetime under varying usage conditions from early aging data. *Cell Reports Physical Science* 5(4), 101891 (2024). DOI: 10.1016/j.xcrp.2024.101891. |
| [4] | Zhang2024BatteryML | Zhang, H. et al. BatteryML: An Open-source Platform for Machine Learning on Battery Degradation. *ICLR 2024*. arXiv:2310.14714; https://arxiv.org/abs/2310.14714. |
| [5] | Tan2025BatteryLife | Tan, R. et al. BatteryLife: A Comprehensive Dataset and Benchmark for Battery Life Prediction. *KDD 2025*, 5789–5800. DOI: 10.1145/3711896.3737372. |
| [6] | Zhang2025BatLiNet | Zhang, H. et al. Battery lifetime prediction across diverse ageing conditions with inter-cell deep learning. *Nature Machine Intelligence* 7(2), 270–277 (2025). DOI: 10.1038/s42256-024-00972-x. |
| [7] | Hendrickx2024RejectSurvey | Hendrickx, K. et al. Machine learning with a reject option: a survey. *Machine Learning* 113(5), 3073–3110 (2024). DOI: 10.1007/s10994-024-06534-x. |
| [8] | Zaoui2020RegressionReject | Zaoui, A., Denis, C. & Hebiri, M. Regression with reject option and application to kNN. *NeurIPS* 33 (2020). Official proceedings: https://proceedings.neurips.cc/paper/2020/hash/e8219d4c93f6c55c6b10fe6bfe997c6c-Abstract.html. |
| [9] | Noskov2024SelectiveNonparametric | Noskov, F., Fishkov, A. & Panov, M. Selective Nonparametric Regression via Testing. *PMLR* 222, 1023–1038 (2024). https://proceedings.mlr.press/v222/noskov24a.html. |
| [10] | Tibshirani2019CovariateShift | Tibshirani, R. J. et al. Conformal Prediction Under Covariate Shift. *NeurIPS* 32 (2019). Official proceedings: https://proceedings.neurips.cc/paper/2019/hash/8fb21ee7a2207526da55a679f0332de2-Abstract.html. |
| [11] | Barber2023BeyondExchangeability | Barber, R. F. et al. Conformal prediction beyond exchangeability. *The Annals of Statistics* 51(2) (2023). DOI: 10.1214/23-AOS2276. |
| [12] | Attia2026Limits | Attia, P. M., Weng, A. & Chueh, W. C. Limits of electrochemical data for predicting battery lifetime and failure. *Joule* 10(5), 102423 (2026). DOI: 10.1016/j.joule.2026.102423. |
| [13] | Zhang2026MetaLearning | Zhang, Y. et al. A meta-learning framework for battery lifetime prediction across unseen operating conditions. *Energy Storage Materials* 90, 105296 (2026). DOI: 10.1016/j.ensm.2026.105296. |
| [14] | Zhang2026FoundationCrossDataset | Zhang, L. et al. Cross-dataset battery life forecasting with time-series foundation models: From zero-shot to prefix-adapted. *Energy and AI* 25, 100771 (2026). DOI: 10.1016/j.egyai.2026.100771. |
| [15] | Zou2026Retrieval | Zou, Y., Zhang, Y. & Lv, K. Retrieval-Augmented Degradation Priors for Data-Efficient Early Lithium-Ion Battery Lifetime Prediction. *Batteries* 12(8), 284 (2026). DOI: 10.3390/batteries12080284. |
| [16] | Zhang2026DiscoveryLearning | Zhang, J. et al. Discovery Learning predicts battery cycle life from minimal experiments. *Nature* 650(8100), 110–115 (2026). DOI: 10.1038/s41586-025-09951-7. |
| [17] | Liu2026BatteryConformal | Liu, M. et al. Toward Reliable Battery Life Prediction: A Hybrid Data-Driven Framework with Uncertainty Quantification. *Energy Engineering* 123(8) (2026). DOI: 10.32604/ee.2026.074783. |
| [18] | Feng2025ReliableTimeSeries | Feng, N. et al. Towards Reliable Time Series Forecasting under Future Uncertainty: Ambiguity and Novelty Rejection Mechanisms. arXiv preprint arXiv:2503.19656 (2025); https://arxiv.org/abs/2503.19656. |

## 四、当前证据边界

本修订只修复“表格工作—编号—共享目录—BibTeX key—DOI/正式定位”的引用闭环。
它不证明任何竞品已在 LifeTwin 当前端点上公平执行，不增加模型就绪来源、留出来源、
模型性能或 JCR Q1 证据。
