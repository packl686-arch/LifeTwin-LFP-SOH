# 创新对比表 V0

版本日期：2026-08-22  
证据状态：首轮核验；标有“待全文确认”的行不能用于 `first/novel` 主张。

| 工作 | 已核验的核心任务/协议 | 与候选新论文的重叠 | 当前可安全区分之处 | 尚需核验 |
|---|---|---|---|---|
| Severson et al. (2019) | 早期循环数据预测 LFP/石墨快充电芯循环寿命；经典 ΔQ(V) 特征与线性模型 | 早期前缀、寿命标签、简单强基线 | 新论文拟把完整未见数据集、拒绝决策和风险—覆盖作为主协议，而非只做既有数据内预测 | 复核原始 train/primary/secondary test 身份及所有排除规则 |
| Attia, Severson & Witmer (2021) | 在既有电池数据上比较容量矩阵、人工特征、线性/统计/深度方法，强调小样本可解释基线 | 强基线和特征审计 | 候选贡献不依赖“更复杂网络”，而关注跨数据集风险排序与拒绝 | 全文整理每个模型的输入和分区 |
| Li et al. (2024) | 225 个 NMC/石墨电芯，跨充放电倍率与 DoD；摘要报告层次贝叶斯模型的 OOD 外推 | 使用工况知识、跨条件外推、早期特征 | 候选主协议是跨独立公开数据集且含选择性预测；不能把单一新生成数据集的 OOD 直接等同 LODO | 全文核验 OOD 分区、区间及是否有拒绝机制 |
| BatLiNet (Zhang et al., 2025) | 聚合 MATR/HUST/CLO/CALCE/HNEI/UL-PUR/RWTH/SNL，构造 MATR-1/2、HUST、MIX-100/20；补充表给出合并后 train/test，但不是逐数据集 LODO | 多数据来源、跨工况/化学迁移、前 100/20 循环 | 正文/补充材料未发现区间、拒绝或 AURC；跨化学实验使用 1/2/4/8/16 个目标域带标签电芯 | Code Ocean capsule 可定位但本轮 403，许可证待人工确认 |
| BatteryML (Zhang et al., ICLR 2024) | 统一电池数据预处理、特征、模型和评测的开源平台 | 数据适配器和基准工程 | 候选贡献是风险与拒绝问题，不把数据管道本身包装成算法创新 | 对拟纳入数据逐一核验适配器版本和许可 |
| BatteryLife (Tan et al., KDD 2025) | v7 整合 16 个数据集、比较 18 种方法；按大域内电芯随机 6:2:2，seen/unseen 指老化条件是否在 train/val 出现；FT/DA 使用目标域训练标签 | 跨域基准、数据统一、近期强模型、前 100 循环 | 不是完整原始数据集 LODO；v7 无区间、拒绝或 AURC。其部分寿命标签用 2.5% 窗内线性外推，与本计划删失规则不同 | 逐原始数据集许可；冻结可复用的数据版本和标签重算结果 |
| Zou, Zhang & Lv (2026) | 前 10/20/50/100 循环；以早期容量形状检索相似历史电芯，距离加权聚合邻居 EOL，并用邻居轨迹 10–90% 分位带表示 analogue dispersion；含 BatteryLife 外部筛查 | 与“相似前缀对应未来寿命分布”高度重叠 | 全文未使用邻居标签离散度做 abstention/risk–coverage/AURC，也不是全数据集 LODO 主协议；本项目只能主张并检验这一增量 | 代码公开状态；与其 repeated cell-wise external screen 的逐项公平比较 |
| Feng et al. (2025 arXiv；ICASSP 2026 同题条目) | 时间序列预测中联合 prediction-error variance 的 ambiguity rejection 与 VAE/Mahalanobis novelty rejection | 与候选 ambiguity/domain 双分量拒绝直接重叠 | 本项目不能把双拒绝结构称为新；差异只能来自电池 EOL、近邻寿命标签离散、LODO 和确认协议 | 以最终 ICASSP 版本复核作者、公式和实验；不沿用预印本中未经验证的保证性表述 |
| Noskov, Fishkov & Panov (2024) | 非参数回归中以条件方差及其估计不确定性构造拒绝检验 | 与“局部前缀邻居标签离散度决定是否拒绝”高度重叠 | 候选分数必须证明在固定地标电池 LODO 中，相对通用条件方差/域距离/模型不确定性有增量价值 | 小样本电池折下的假设、估计稳定性与公平实现 |
| Jones, Stimming & Lee (2022) | 电池容量预测在协议域偏移下输出集成不确定性，并按置信度保留样本展示误差下降 | 电池域偏移下的选择性评估先例 | 任务是基于 EIS/未来协议的容量预测，不是早期前缀到 EOL，也未形成 LODO 寿命基准 | 其保留比例曲线与正式 AURC 的对应关系 |
| Liu et al. (2026) | MATR/Severson 家族 124 个 LFP 电芯；前 100 循环；Random Forest 点预测与 Conformal 区间 | 电池早期寿命、L80 标签与区间覆盖直接重叠 | 单一数据家族内的 cell-isolated train/calibration/test，不是完整数据集 LODO，也没有选择性风险—覆盖主协议 | 精确分区数量、删失样本排除偏差及交换性表述 |
| Discovery Learning (Zhang et al., 2026) | 用历史公共数据和物理特征对新工业级设计做零样本/主动学习式寿命预测；正文摘要报告前 50 循环 | 新设计、跨数据来源、少样本目标原型 | 候选论文不能泛称“首次跨域早期寿命预测”；仍可研究何时拒绝及完整数据集风险 | 全文拆解 51% 原型选择、目标标签使用与分区 |
| Zhang et al. (Energy and AI, 2026) | NASA/CALCE/HUST/MIT 跨数据集 foundation-model zero-shot 与 target-prefix adaptation；使用目标寿命比例前缀 | 跨数据集、零样本与早期前缀高度重叠 | 候选差异只能是固定 p=50/100 地标资格、原始 campaign LODO、L80 删失和可审计拒绝；不能泛称首次 cross-dataset forecasting | 全文中的源/目标电芯数、目标标签暴露和不确定性评价 |
| Zhang, Feng & Jiang (JDMD, 2026) | degradation prefix treatment、Bayesian partial pooling、leave-one-out；含 Oxford 电池外部案例 | 早期前缀、层次共享与不确定性估计重叠 | 其电池案例用 95% 容量阈值且非拟定的 L80 原始 campaign LODO；候选增量仍需由选择性评价证明 | 电池样本数、先验构造与区间校准 |
| Zhang et al. (Energy Storage Materials, 2026) | 271 电芯、三种化学体系；meta-feature selection 与 domain generalization，测试未见寿命/倍率/温度分布 | 跨未见工况与特征可迁移性 | 候选差异是完整数据集 LODO 和选择性风险，而非一般 domain generalization | 补充材料中的数据集身份、分区和是否跨完整数据集 |
| Attia, Weng & Chueh (2026) | 论证许多失效模式没有早期电化学信号，早期数据可能根本不可辨识 | 直接支持研究“何时不可预测” | 这是问题动机与边界，不是 H1 已成立的实证替代 | 把失效模式边界映射到公开数据可观测字段 |
| Goerg (2013) ForeCA | 以谱密度 Shannon 熵定义时间序列 forecastability，并用于可预测分量提取 | 使用了 `forecastability` 术语 | 本项目的候选量是近邻前缀对应寿命标签的离散度，不是谱熵；因此优先称 prefix-label ambiguity | 继续检索该术语在电池和 time-series extrinsic regression 中的使用 |
| SelectiveNet (Geifman & El-Yaniv, 2019) | 同时优化分类/回归与拒绝，评价 risk–coverage | 回归拒绝和 risk–coverage | 它是通用方法，不是电池跨数据集前缀歧义研究；不能声称本项目首创回归拒绝 | 是否适合作为小样本电池基线及训练稳定性 |
| Hendrickx et al. (2024) | reject-option 综述，区分 ambiguity rejection 与 novelty rejection | 歧义、域外和拒绝分类 | 候选三分量与已有“歧义/新颖性”分类存在概念重叠；创新必须来自电池问题定义、可检验分数和跨数据集证据 | 从综述追溯 selective regression、AURC 和统计检验基线 |
| Tibshirani et al. (2019) | covariate shift 下的加权 Conformal；需要已知或可准确估计的似然比，并可使用未标注目标协变量 | 跨域区间 | 候选零样本设置不自动满足其条件，因此只报告经验覆盖；少量目标域校准另设协议 | 评估电池小样本下密度比估计是否可行 |
| Barber et al. (2023) | 研究非交换数据下 Conformal，并以加权分位数处理漂移和非对称算法 | 分布偏移下覆盖 | 不能把“beyond exchangeability”简化成任意新数据集上的无条件覆盖 | 明确可适用的漂移模型和误覆盖界 |
| Romano et al. (2019) | Conformalized Quantile Regression，在交换性条件下构造适应异方差的有限样本区间 | 寿命区间与区间宽度 | CQR 解决区间构造，不等价于拒绝；跨数据集保证仍需额外假设/校准 | 小样本和删失寿命扩展 |

## 第一周得到的关键定位

1. **不能把“多数据集训练”写成创新。** BatLiNet、BatteryML 和 BatteryLife 已经覆盖该方向。
2. **不能把“拒绝预测”写成通用算法首创。** SelectiveNet 和 reject-option 文献已覆盖回归拒绝。
3. **不能把 `forecastability` 这个词写成新概念。** 必须用更可操作的 prefix-label ambiguity，
   并证明它在真实电池数据上与误差相关。
4. **不能把“相似早期前缀检索历史寿命”写成创新。** Zou et al. (2026) 已直接实现；
   候选增量必须是邻居寿命离散度的风险排序、选择性决策和 LODO 证据。
5. **不能把“歧义 + 新颖性双拒绝”写成创新。** Feng et al. 已在通用时间序列预测中组合。
6. **不能把电池寿命 Conformal 区间、跨数据集早期前缀预测或 Bayesian prefix
   pooling 写成首创。** Liu 2026、Energy and AI 2026 和 JDMD 2026 已分别覆盖。
7. **不能把局部条件方差或邻域标签离散用于拒绝写成通用算法创新。** Zaoui 2020 与
   Noskov 2024 已提供直接 selective-regression 先例。
8. 最可能成立的差异化组合进一步收窄为：**真实前缀—寿命反例 + 固定地标资格 +
   原始实验 campaign 完整 LODO +
   近邻标签离散相对域距离/模型不确定性的增量价值 + 风险—覆盖 + 无泄漏确认协议**。
9. 这仍只是创新假设，不是“已证明新颖”。完成 2026-09-06 前的全文矩阵和引用追踪后，
   才能决定是否保留该主线。
