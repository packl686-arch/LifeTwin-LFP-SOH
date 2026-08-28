# LifeTwin 中期报告 R5 引用链前向修订层

> **文件属性：FORWARD CITATION AMENDMENT / 非同期提交件 / 非独立完整报告**  
> 真实生成日期：2026-08-24。基准正文是
> `LIFETWIN_FORMAL_MIDTERM_REPORT_RETROSPECTIVE_RECONSTRUCTION_R4_20260824.md`。
> 本文件只前向替换 R4 的“直接竞品差异”与“参考文献”部分；R4 及其 DOCX/PDF 保持
> 历史快照。它不改变 V1 负结果、当前 0 个校正后模型就绪来源、0 个区间内部留出、
> 无 V2 模型/强基线结果和 JCR Q1 No-Go 的科学状态。

## 一、共享编号与方法背景

本修订与开题报告 R5 引用修订层共同使用
`../literature/formal_report_reference_catalog_v1_20260824.csv`。可解释统计学习 [2]、
跨工况早周期预测 [3]、拒绝选项综述 [7]、协变量漂移下保形预测 [10]、非交换性保形
预测 [11] 与早期电化学信号可预测性边界 [12] 是解释背景，不是 LifeTwin 的性能证据。

## 二、替换 R4 第八节：直接竞品差异摘要

| 近邻工作 | 引用 | 已有能力 | 当前 LifeTwin 不能跨越的证据差距 |
|---|---:|---|---|
| Severson ΔQ(V) | [1] | 电池专用早周期曲线特征与固定测试 | V2 尚未在兼容输入上公平复现 |
| BatteryML | [4] | 多数据集适配、统一预处理和模型接口 | 尚未固定同端点、同来源折分和同版本适配层 |
| BatteryLife/CyclePatch | [5] | 16 数据集与广泛模型基准 | 数据广度、深模型与统一适配均更强；终点/删失规则需重建 |
| BatLiNet | [6] | 多来源、跨条件深度迁移 | 本项目暂无同预算正式强基线结果 |
| 条件方差式拒绝 | [8] | 一般回归中的固定拒绝率方法 | 当前小来源折可能不可估，不能把拒绝机制称首创 |
| 检验式选择性回归 | [9] | 估计条件方差及其不确定性 | 必须预设样本量/假设门，不能结果后挑可用设置 |
| Meta-learning | [13] | 未见工况的 domain-generalization | 目标标签暴露、来源边界和完整 family 留出仍需核验 |
| Foundation cross-dataset | [14] | 跨数据集 zero-shot 与目标前缀适配 | 当前项目没有通用 foundation-model 优势证据 |
| Retrieval-augmented priors | [15] | 相似前缀检索、轨迹先验与区间 | 邻域歧义不是 LifeTwin 首创，仍需同协议比较 |
| Discovery Learning | [16] | 极少实验和工业级 pouch-cell 证据 | 当前来源广度与前瞻实证远弱，不能以治理工程替代 |
| 电池寿命保形区间 | [17] | 单家族 cell-isolated 校准与覆盖 | 当前跨来源欠覆盖不能被写成区间方法首创 |
| Ambiguity + novelty rejection | [18] | 通用时间序列中的歧义与新颖性拒绝；共享库保留预印本身份 | 组合分数不是首创；当前联合分数还出现不可识别失败 |

因此，中期负结果不能外推为“所有当代方法均失败”。新协议必须在相同输入、终点、来源级
折分和调参预算下完成可执行比较，或明确记录不可公平比较。

## 三、替换 R4 第十节：共享参考文献

以下 18 条与开题 R5 引用修订层和共享机器目录逐项一致。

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

引用链通过只证明“文本里的竞品工作可追到共享书目”，不证明这些方法已经在新区间终点
或来源级留出上执行，更不提高任何模型精度、确认性证据或投稿档位。
