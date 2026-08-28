# LifeTwin 科研项目开题报告（回顾性重建 R4：含竞品差异与参考文献）

> **文件属性：RETROSPECTIVE RECONSTRUCTION / 非同期提交件**  
> 真实生成日期：2026-08-24；R4 更新于 A34 运行期间  
> 本文依据 2026-08-23 前后已经存在的研究计划、协议、任务板和机器结果重建，
> 不倒签，不声称曾按本稿在开题时提交。学校尚未提供正式模板，因此本稿采用通用科研
> 开题结构；获得学校模板后只能做版式映射，不得改变时间线和证据等级。

## 一、课题名称

**跨数据集漂移下的早周期电池寿命选择性预测：模型何时应该拒绝给出答案？**

英文工作题目：When Should Early-Cycle Battery Lifetime Models Abstain? A
Leakage-Controlled Cross-Dataset Study。

## 二、选题背景与问题来源

储能系统希望尽早判断电芯寿命，但公开数据通常只能提供有限的循环试验，且不同实验室
在化学体系、温度、倍率、深度放电、容量检查频率和寿命终点定义上并不一致。若把同一
数据集随机拆分训练和测试，模型可能学到实验室或测试协议的“身份”，却在真正的新来源
上失效。

本课题把问题收窄为一个可验证的前置问题：给定电芯前 50 或 100 个已观测循环，能否在
完整留出的新来源上预测按冻结观测规则定义的 80% 容量阈值穿越时间；当训练证据不足时，
风险分数能否识别困难样本并拒绝签发预测。

“拒绝”不是系统故障，而是安全决策：与其强制报出一个看似精确的寿命数字，不如明确
返回“当前不在支持域内，需要更多数据或采用保守基线”。

## 三、研究问题与初始假设

### 3.1 研究问题

1. 早期容量轨迹相似的电芯，后续寿命是否可能高度分散，即存在“前缀歧义”？
2. 寿命模型在完整留出的数据来源上是否显著退化？
3. 由前缀歧义、域外距离和模型不确定性组成的拒绝规则，是否优于随机拒绝、仅不确定性
   拒绝和完全不拒绝？
4. 预测区间在来源漂移和删失样本存在时是否仍能校准？

### 3.2 初始研究假设

- H1：前缀歧义越高，跨来源寿命预测误差越大。
- H2：联合风险分数在相同覆盖率下优于随机拒绝及仅不确定性拒绝。
- H3：少量目标来源校准数据能够改善区间覆盖与风险控制。

这些是假设，不是预设结论；不可估、负结果和失败门都必须保留。

## 四、研究对象与数据纳入原则

分析单位是**物理电芯**，不是循环行、随机窗口或 seed。候选公开来源只有同时满足以下
条件才可进入相应分析角色：

1. 物理电芯身份可追踪，同一电芯不跨折；
2. 至少有冻结地标前的观测前缀；
3. 容量测量、循环或等效循环坐标、参考容量和阈值终点可解释；
4. 未达到阈值的样本保留为右删失，不外推伪造寿命；
5. 训练、模型选择、校准、留出评分的可见字段和时间顺序可审计；
6. 许可与数据血缘明确。

来源家族、实验室、化学体系和终点测量制度若完全混杂，结果只能解释为来源级审计，
不能无条件外推为化学机理或未来实验室总体效应。

## 五、核心方法

### 5.1 无泄漏前缀

特征只能由地标位置及以前的数据生成。地标之后的随访长度、是否下穿阈值、缺失模式、
文件总长度或导入寿命标签都不能决定训练前缀是否入组，也不能进入特征。

### 5.2 观测定义的阈值穿越区间

若最后一次高于阈值的观测为 L，第一次不高于阈值的观测为 R，则只知道穿越发生
在 (L, R]，不是恰好发生在 R。未观察到穿越时记录右删失下界。不同来源的巡检
频率不同，因此必须报告区间宽度，并将“真实物理 L80”收紧为“按冻结观测规则定义的
容量阈值穿越区间”，除非另建潜在退化与测量误差模型。

### 5.3 来源级验证

外层按完整来源家族留出；内层只用开发来源完成模型、超参数和拒绝阈值选择。随机
cell-wise 拆分最多作为对照，不能冒充跨来源验证。seed 是重复计算，不是独立来源。

### 5.4 候选预测器与强基线

计划比较来源中位数、Ridge、Elastic Net、随机森林、梯度提升、Gaussian Process、
删失感知生存/AFT 基线，以及在相同输入、终点、折分和调参预算下可公平执行的
Severson 类特征、BatteryLife/CyclePatch、BatLiNet 等近期方法。若字段或官方实现不兼容，
必须写“不可公平比较”，不能用近似实现沿用原方法名。

### 5.5 选择性预测

候选风险分数为歧义度、域支持距离和模型不确定性的预先冻结组合。主要评价包括：

- risk–coverage 曲线与 AURC；
- 80% 接受率下的误差；
- 相对不拒绝、随机拒绝、仅不确定性和仅域距离的增益；
- 分数唯一值比例、最大并列比例、拒绝率是否为 0 或 1；
- 接受集 Jaccard、决策翻转率、排序相关与拒绝成本。

在风险分数不可识别时，不绘制成连续有效排序，也不继续消费确认性留出。

### 5.6 删失感知评价

完整案例误差只能作为敏感性分析。主任务计划同时报告区间删失似然、右删失生存指标、
IPCW 支持诊断、校准、判别与来源等权汇总；并对不同删失分布、检查频率和共同支持范围
做预设敏感性。

## 六、直接竞品差异与可执行比较计划

下表只采用已经写入本项目竞品矩阵和参考文献库的核验信息，不宣称 LifeTwin 首创早周期
寿命预测、跨数据集学习、拒绝机制、邻域检索或电池寿命区间。当前 LifeTwin 的差异主要是
更严格的来源家族隔离、删失/观测过程披露和风险分数可识别性门；这些差异尚未形成优于强
基线的实证结论。

| 直接近邻 | 已核验特点 | 与 LifeTwin 的真实差异 | 本项目完成门 |
|---|---|---|---|
| Severson 2019 ΔQ(V) | 单一 MATR/A123 LFP 家族；早周期曲线特征；点寿命预测 | 电池专用强特征基线；LifeTwin 强调完整来源留出和拒绝门 | 在兼容 p100 输入上按官方定义复现，不得用低信息近似冒名 |
| BatteryLife/CyclePatch 2025 | 16 个整合数据集；广泛模型清单；主要是构造域内物理电芯拆分 | 数据和模型广度远强于当前 LifeTwin；其终点外推/排除规则与右删失主张不同 | 固定提交、许可和原始轨迹；分开零样本与有标签目标适配 |
| BatLiNet 2025 | 多化学体系、多老化条件；跨电芯深度学习；含少量目标标签迁移 | 预测基线更强、更广；LifeTwin 不能声称跨数据集算法首创 | 用官方版本、相同终点/折分/预算；字段不兼容时明确不可公平比较 |
| Meta-learning 2026 | 3 个数据集、271 个电芯；面向未见工况分布 | 更强的迁移方法近邻；未必等同完整来源家族零标签留出 | 审计 supplement、目标暴露和来源 crosswalk 后再进入模型矩阵 |
| Foundation cross-dataset 2026 | 4 个公开数据集；区分 zero-shot 与前缀适配 | 直接覆盖跨数据集预测；当前本项目没有通用 foundation-model 优势证据 | zero-shot、前缀适配和少样本目标标签必须分开报告 |
| Retrieval 2026 | 早期退化相似电芯检索与轨迹先验 | 说明“邻域歧义/相似前缀”不是本项目首创 | 公平比较检索预测和区间，再对风险分数做并列与可识别性门 |
| Zaoui 2020 / Noskov 2024 | 一般回归中的条件方差/检验式拒绝 | 拒绝规则已有理论先例；LifeTwin 只能主张电池任务与来源审计上的应用问题 | 样本量和假设可信时执行；否则预声明不可估 |

## 七、统计对象与判定规则

主要统计单位为来源家族，其次才是电芯。未来协议需同时定义平均来源效应、新来源预测
区间、候选优于比较器的概率、有害来源概率或下分位数。多个地标、模型和拒绝分数必须
明确主次终点并处理多重比较。

最低工作流门拟定为至少 4 个可比开发来源和 2 个过程封存留出来源，但该数量只是执行
下限，不自动赋予来源总体推断能力；还需根据来源间异质性做功效和区间宽度规划。

## 八、20 周计划

| 周次 | 工作 | 阶段交付 |
|---|---|---|
| 1–2 | 冻结问题、假设、文献与禁止主张 | 研究协议、竞品矩阵 |
| 3–4 | 数据血缘、身份、许可、终点与删失资格 | 来源资格台账 |
| 5–6 | 统一前缀、端点、物理隔离和哈希 | 无泄漏数据合同 |
| 7–8 | 复现简单与当代强基线 | 公平基线表 |
| 9 | 前缀歧义与反例分析 | forecastability 审计 |
| 10–12 | 选择性预测与区间方法 | 风险—覆盖与校准结果 |
| 13 | 消融、扰动、最差来源和删失敏感性 | 稳健性报告 |
| 14–15 | 冻结后一次性过程留出评分 | 预测承诺与评分包 |
| 16 | 统计分析与六张核心图 | 图件与统计说明 |
| 17 | Methods、Results | 正文初稿 |
| 18 | Introduction、Discussion、Abstract | 全文初稿 |
| 19 | 复现、期刊适配与内部质量审查 | 候选发布包 |
| 20 | 引用、补充材料、投稿与结题 | 论文与结题交付 |

## 九、预期创新与边界

预期创新不是“又一个神经网络”，而是：

1. 将风险分数可识别性作为选择性预测的前置门，避免并列分数产生伪稳定；
2. 在来源家族完整留出和未来信息隔离下联合评价寿命、删失、校准与拒绝；
3. 公开失败模式、协议变更和一次性评分时间线，形成可审计基准。

哈希、协议编号、测试数量和下载工程属于治理证据，不是算法或电池科学创新。

## 十、风险与备选路线

- 若可比来源不足：收窄为探索性多来源失败审计，不消费最有价值留出。
- 若风险分数饱和：报告不可识别负结果，重构前先冻结唯一值、并列和增益门。
- 若终点不等价：按 measurement/coordinate class 分层，或改为来源特定观测模型。
- 若删失比例高：将生存/区间删失任务升为主评价，不用完整案例替代。
- 若强基线字段不兼容：换兼容任务或明确不可公平比较。

## 十一、研究诚信与数据治理

不改写失败结果，不因结果好坏改变来源角色，不把过程封存内部留出称为外部盲法，不把
机器测试当模型精度，不公开个体真值或受限数据。所有事后修订按真实时间生成新版本，
旧文件保留。

## 十二、回顾性偏差披露（开题时并未知晓）

本节是 2026-08-24 重建时加入的时间线说明，不能伪装成开题时预见：V1 两来源开发审计
后来出现联合风险分数恒定、H1 不可估、H2 不支持和区间欠覆盖；随后主任务改为区间删失，
并暴露多个来源的测量构造与风险集问题。当前校正后模型就绪开发来源为 0、有效内部留出
为 0，尚无 V2 模型或强基线结果，因此 JCR Q1 仍为 No-Go。

## 十三、当前执行附录（2026-08-24 21:02 后附，不属于开题时记录）

A30 已原子完成但只是全序列语义-QC诊断失败；A32 在归档访问前入口失败；A33 在匿名进度
70/181 后进程中断，没有结果、清单、发布或完成标志。A34 使用新 run ID、复用未改动的
A32 位置级前缀—后缀科学引擎，于 2026-08-24 20:57:46 启动并等待自然原子关闭。本附录
编写时只有匿名进度，中间目录不是科学结果。当前校正后模型就绪开发来源仍为 0、区间
内部留出为 0，且无 V2 删失感知模型或强基线结果。

A34 锁定执行器还存在一个已知工程局限：它不能机械拒绝所有其他 PID 遗留的同名
`.inprogress-*` 目录。运行中实现不修改；若 A34 中断，其 run ID 不复用。未来执行器需在
任何 payload 访问前原子创建不可复用的 run reservation，并持久化启动命令与标准输出/错误。

## 十四、参考文献

| 编号 | 文献 |
|---|---|
| [1] | Severson, K. A. et al. Data-driven prediction of battery cycle life before capacity degradation. Nature Energy 4, 383–391 (2019). DOI: 10.1038/s41560-019-0356-8. |
| [2] | Attia, P. M., Severson, K. A. & Witmer, J. D. Statistical Learning for Accurate and Interpretable Battery Lifetime Prediction. Journal of The Electrochemical Society 168, 090547 (2021). DOI: 10.1149/1945-7111/ac2704. |
| [3] | Li, T. et al. Predicting battery lifetime under varying usage conditions from early aging data. Cell Reports Physical Science 5, 101891 (2024). DOI: 10.1016/j.xcrp.2024.101891. |
| [4] | Zhang, H. et al. BatteryML: An Open-source Platform for Machine Learning on Battery Degradation. ICLR (2024). arXiv:2310.14714. |
| [5] | Tan, R. et al. BatteryLife: A Comprehensive Dataset and Benchmark for Battery Life Prediction. KDD 2025, 5789–5800. DOI: 10.1145/3711896.3737372. |
| [6] | Zhang, H. et al. Battery lifetime prediction across diverse ageing conditions with inter-cell deep learning. Nature Machine Intelligence 7, 270–277 (2025). DOI: 10.1038/s42256-024-00972-x. |
| [7] | Hendrickx, K. et al. Machine learning with a reject option: a survey. Machine Learning 113, 3073–3110 (2024). DOI: 10.1007/s10994-024-06534-x. |
| [8] | Zaoui, A., Denis, C. & Hebiri, M. Regression with reject option and application to kNN. NeurIPS 33 (2020). |
| [9] | Noskov, F., Fishkov, A. & Panov, M. Selective Nonparametric Regression via Testing. PMLR 222, 1023–1038 (2024). |
| [10] | Tibshirani, R. J. et al. Conformal Prediction Under Covariate Shift. NeurIPS 32 (2019). |
| [11] | Barber, R. F. et al. Conformal prediction beyond exchangeability. Annals of Statistics 51(2) (2023). DOI: 10.1214/23-AOS2276. |
| [12] | Attia, P. M., Weng, A. & Chueh, W. C. Limits of electrochemical data for predicting battery lifetime and failure. Joule 10, 102423 (2026). |
| [13] | Zhang, Y. et al. A meta-learning framework for battery lifetime prediction across unseen operating conditions. Energy Storage Materials 90, 105296 (2026). |
| [14] | Zhang, L. et al. Cross-dataset battery life forecasting with time-series foundation models: From zero-shot to prefix-adapted. Energy and AI 25, 100771 (2026). |

## 十五、重建依据（仓库内证据）

- 用户提供的 `lifetwin科研计划.txt`（私有本地输入；不进入公开发布包）
- `../CURRENT_STATUS.md`（唯一当前状态入口）
- `../manuscript/WEEK20_Q1_SUBMISSION_READINESS_20260823.md`
- `../q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A4_INTERVAL_L80_20260823.md`
- `../PROSPECTIVE_SOURCE_LEVEL_ESTIMAND_AND_PRECISION_V0_20260823.md`
- `../../../competition/EVIDENCE_AND_CLAIMS.md`





