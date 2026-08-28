# 第二路径独立复核记录｜2026-08-22

> **历史记录说明（2026-08-22 更新）：** 用户随后取消全部队员互审与双签环节。本文件
> 保留当时发现的技术问题和审计轨迹，但其中“真实队员复核/签字”不再是当前授权门；
> 现行规则见 `GOVERNANCE_CHANGE_20260822.md`。

复核角色：第二路径审稿式复核（AI 辅助）  
复核范围：第一阶段问题、H1–H3、LODO、数据隔离、创新对比、主张边界与文献矩阵  
未执行事项：未训练模型、未下载大数据、未打开候选确认集真值、未修改既有冻结结果  

> 本记录可以作为队员 B 的复核底稿，但不能代替真实队员的口头互审、知情确认和签字。
> 两名真实队员仍需在 2026-09-06 前各自解释并确认协议。

## 1. 复核结论

结论：**条件通过（revise before freeze）**。

允许继续的范围仅限于：修订 V1 协议、补全文献与主张登记、开展第 3–4 周的
metadata/许可/标签资格审计。当前仍**不允许进入模型训练、联合分数调参或正式 LODO
结果查看**。

理由：研究问题可以被真实数据否证，LODO 和物理电芯隔离的方向正确，现有文档也较好地
限制了 BatteryLife、BatLiNet、Conformal 和旧 LifeTwin 证据的使用。但 V0 仍有四个会
直接改变样本、标签或结论的协议缺口：`p` 循环地标资格、跨平台数据重复、H2 的接受率
实现方式、H3 与零样本/确认实验的关系。另有数篇 2026 年直接相关工作尚未进入矩阵。

## 2. 已通过的部分

1. **任务迁移合理。** 新论文把“公开短日历数据验证真实 15–25 年精度”移出主结果，
   改为可用公开逐电芯循环数据检验的前置问题，符合旧项目证据边界。
2. **统计单位正确。** 物理电芯而不是循环行/窗口是独立单位；同一电芯派生窗口不得跨
   训练、校准、测试。
3. **LODO 方向正确。** BatteryLife v7 的主实验是随机 `6:2:2`，其 seen/unseen 指老化
   条件，不是完整原始数据集留出；V0 没有把它误称 LODO。
4. **未来标签隔离基本正确。** 输入限制为 `1..p` 循环；总寿命、未来轨迹和用全轨迹
   计算的归一化量均被明确禁止。
5. **Conformal 边界正确。** 零目标标签、covariate shift 和少量目标校准被分开；没有
   把普通 split conformal 包装成任意数据集漂移下的保证。
6. **创新语气总体克制。** 文档已经承认 Zou et al. 的相似电芯检索、Zaoui et al. 的
   kNN 条件方差拒绝、Feng et al. 的 ambiguity/novelty 双拒绝和 Jones et al. 的电池
   不确定性筛选先例。
7. **负结果门存在。** H1 在多数据集方向不稳时必须停止把 prefix-label ambiguity
   作为核心创新；H2/H3 也没有被写成既成结果。

## 3. 冻结 V1 前必须修复的问题

| 优先级 | 问题 | 为什么会改变结论 | V1 最小修复 |
|---|---|---|---|
| P0 | `p=50/100` 的地标资格未定义 | 若某电芯在第 `p` 循环前已越过 80% SOH，输入本身已显示 EOL，任务会变成泄漏或事后识别 | 对每个 `p` 单独限定在地标时仍存活：首次合格 L80 必须 `>p`，且 `SOH(p)>80%`；明确预测总 L80 还是剩余寿命 `L80-p` |
| P0 | `p=50` 与 `p=100` 的可评价队列可能不同 | 直接比较两个前缀的歧义下降会混入幸存者选择 | 主比较使用共同合格队列，或分别报告队列并禁止把差异解释成纯前缀增益 |
| P0 | LODO 的“数据集”尚未定义为原始实验来源 | BatteryLife、BatteryML、BatLiNet 是聚合/处理入口，同一 MATR/Severson 等物理电芯可能在多个入口重复；把包装版本当独立数据集会导致跨折泄漏 | 建立 `canonical_experimental_campaign_id`、原始 cell ID、来源 URI、文件哈希和跨平台别名表；LODO 按原始实验活动留出，不按聚合平台名称留出 |
| P0 | H2 的固定接受率实现未冻结 | 在测试标签上选阈值是泄漏；用整批未标注目标样本的分数分位数又是 transductive batch 场景，不等于单电芯在线签发 | 分开报告：A）源校准冻结阈值，观察目标域实际 coverage；B）仅用目标批次无标签分数取 80% 分位的 batch-ranking；两者都不得看目标标签 |
| P0 | `accept / fallback / abstain` 三动作的评价含义未定义 | fallback 若仍输出点预测，究竟算已接受还是拒绝会改变 risk–coverage | 冻结动作与损失：accept 使用主模型；fallback 使用哪个预定模型、是否计入 selective coverage；abstain 不签发数值。主 RC 曲线先采用二元 accept/abstain，三动作另列决策成本 |
| P0 | H3 与零样本 LODO/外部确认混在同一叙事 | 使用目标域带标签电芯后，该折不再是完整零样本 LODO；若目标数据参与适配，也不能再称完整盲确认 | 设两个互斥主设置：`LODO-zero-label` 与 `few-shot-target-calibration`。确认集另行锁定，不能在迭代 LODO 或 H3 调参中使用 |
| P1 | 只分析真实达到 L80 的完整案例会产生删失选择偏差 | 长寿命/测试截止较早的电芯更容易被排除，误差与拒绝结论只适用于“已观察到 EOL 的子群” | 每库先报告地标后在险数、观察到 L80 数、右删失数、删失比例与随访截止；点预测结论明确限定完整标签队列，必要时另立生存分析路线 |
| P1 | prefix-label ambiguity 可能混合已知工况差异和 OOD 稀疏性 | 邻居若跨化学/协议，标签离散可能由已知元数据解释；若近邻很远或有效邻居过少，局部离散度并不可靠，并会与 domain score 重复 | 明确表示是否条件化温度/倍率/DoD/化学；加入有效邻居数和最大距离支持门。无局部支持时将 ambiguity 记为不可识别，由 domain 分量处理，不强行赋高值 |
| P1 | H1 的“增量价值”统计尚未操作化 | 单一相关系数不能证明 ambiguity 在域距离/普通不确定性之外有信息，且折内小样本相关很不稳定 | 预定源域训练的风险模型或分层回归，比较加入 `A_p` 前后的配对风险排序；每折给区间，跨折做等权汇总，禁止只做 cell-weighted 总体相关 |
| P1 | AURC 的回归定义与小样本不确定性未冻结 | 当前 Zhou et al. 2025 的直接理论对象是 selective classifier，不能把其收敛结论自动转成连续寿命损失 | 冻结 RC 中的主风险（建议绝对对数寿命误差或 MAE 二选一）、积分网格/端点、fold-macro 汇总和 bootstrap 区间；AURC 只作一项指标，同时给固定 coverage 风险 |
| P1 | H3 的“改善”没有最小效应和重复抽样规则 | 只要区间变宽就可能提高覆盖，容易得到不可证伪的“改善” | 预定校准样本量、重复目标校准抽样、覆盖偏差—宽度联合判据、拒绝阈值误差和失败条件；说明完整 L80 标签的获取成本 |

## 4. H1–H3 的独立判定

### H1：条件可执行

方向可保留，但 `A_p(x)` 实质上接近局部条件响应离散/条件方差估计，不应包装成全新
算法。Zaoui, Denis & Hebiri 已证明固定拒绝率回归的最优规则依赖条件方差，并给出 kNN
实现；Noskov, Fishkov & Panov 又研究了条件方差估计本身不确定时的选择性非参数回归。

H1 的科学价值应放在：这种局部标签离散在**跨原始电池数据集**时是否仍有稳定的风险
排序作用，而不是“首次提出近邻标签离散”。完成上节的地标、条件化和支持门后可运行。

### H2：当前不可执行，修订后可执行

联合分数的组成和基线足够清楚，但阈值、fallback、batch 排名与在线签发尚未定义。
这些不是实现细节，而是决定 coverage 和风险的协议。还应固定同一基础点预测器来比较
不同拒绝分数，否则 AURC 的变化会同时混入基础预测精度和排序能力。

随机拒绝必须做多次随机排列并报告区间；“不拒绝”只作为 100% coverage 锚点，不能
表述为所有 coverage 下的同等策略。

### H3：需要拆成独立 few-shot 研究问题

H3 可以检验，但不能与零目标标签 LODO 合并成同一证据等级。若目标标签用于微调预测
器，则目标域必须至少拆成 `adaptation / conformal calibration / final test` 三个物理
隔离部分；若不微调，则至少为 `calibration / final test`。目标库内部若含互不交换的
协议或温度组，普通 pooled split conformal 仍只提供在其交换性假设下的边际解释。

## 5. 文献与主张审计

### 5.1 现有关键判断复核结果

- BatteryLife v7 的 16 数据集、990 电芯、随机 `6:2:2`、2.5% 窗内外推和 CALB 90%
  EOL 等记录与全文一致。其 v7 全文未报告 interval、reject、RC 或 AURC；所有否定性
  表述必须继续带 `v7` 版本限定。主来源：
  [arXiv v7](https://arxiv.org/html/2502.18807v7)、
  [官方仓库](https://github.com/Ruifeng-Tan/BatteryLife)。
- BatLiNet 的 MIX-100/MIX-20、少量带标签目标化学电芯和非 LODO 判断与正文/补充材料
  一致。Code Ocean 代码许可仍未核验，当前权利门正确保持关闭。主来源：
  [Nature Machine Intelligence](https://www.nature.com/articles/s42256-024-00972-x)。
- Zou et al. 已对相似早期电芯做距离加权 EOL 聚合，并形成检索轨迹的 10%–90% 经验带；
  因而“相似前缀 + 邻居 EOL/未来轨迹”不能作为首创。主来源：
  [Batteries 2026](https://doi.org/10.3390/batteries12080284)。
- covariate-shift weighted conformal 需要相应加权交换性/似然比条件；当前 H3 条件表没有
  夸大。主来源：[NeurIPS 2019](https://proceedings.neurips.cc/paper/2019/hash/8fb21ee7a2207526da55a679f0332de2-Abstract.html)。

### 5.2 本轮发现的矩阵缺口

以下工作尚未进入 `literature_matrix.csv`，冻结“创新”前必须补入并完成相应等级核验：

1. **Noskov, Fishkov & Panov, Selective Nonparametric Regression via Testing，PMLR 222。**
   它直接处理条件方差及其估计不确定性下的非参数拒绝，是 H1/H2 的必要基线：
   [PMLR](https://proceedings.mlr.press/v222/noskov24a.html)。
2. **Liu et al. (2026), Toward Reliable Battery Life Prediction: A Hybrid Data-Driven
   Framework with Uncertainty Quantification，DOI `10.32604/ee.2026.074783`。**
   已把早期电池寿命随机森林与 Conformal 区间结合；虽不是 LODO/abstention，也限制了
   “首次电池寿命区间/Conformal”的表述：
   [期刊全文](https://www.techscience.com/energy/v123n8/68007/html)。
3. **Cross-dataset battery life forecasting with time-series foundation models:
   From zero-shot to prefix-adapted (Energy and AI, 2026)，DOI
   `10.1016/j.egyai.2026.100771`。** 它已在四个公开基准上做 cross-dataset、zero-shot/
   adaptation。其输入按目标总寿命的 10%/20%/30% 确定，不能与固定 50/100 循环任务
   混称，但必须纳入跨数据集对比：
   [出版社页面](https://doi.org/10.1016/j.egyai.2026.100771)。
4. **Zhang, Feng & Jiang (2026), Prefix Treatment and Bayesian Partial Pooling for
   Early-Stage Lifetime Prediction from Degradation Data，DOI
   `10.37965/jdmd.2026.1320`。** 它含固定早期前缀和 Oxford 电池外部评价，是“前缀处理/
   不确定性”邻近工作：[期刊页面](https://doi.org/10.37965/jdmd.2026.1320)。
5. Feng et al. 同题工作已进入 ICASSP 2026 官方议程；最终会议稿作者、公式和正式 DOI
   仍应以 IEEE 正式记录核验。当前只引用 arXiv 并注明“正式版本待复核”是安全的，但
   不应继续把它仅描述为普通候选预印本。

### 5.3 内部一致性问题

- `SEARCH_LOG_20260822.md` 第 6 节仍把 BatteryLife 写成核验等级 2，而第 8 节及全文
  笔记已经升级为全文核验；V1 应统一状态。
- `Zhou2025PopulationAURC` 明确研究 selective classifier。矩阵已经把“向回归损失
  扩展”列为开放问题，论文方法中也必须保留这一限定。
- `references.bib` 中 Severson 条目使用 `and others`。这不是事实错误，但投稿前应从
  出版社元数据换成完整作者表，避免把“BibTeX 已核验”理解为最终参考文献已完成。
- 当前没有发现把“近邻最终寿命离散 + 完整原始数据集 LODO + 回归 RC/AURC”三者完整
  组合的直接论文，但本轮不是系统综述，不能由此升级为“首次”主张。

## 6. 队员 B 的后续职责清单

这些职责可以立即开始，但不需要也不允许提前查看正式测试结果：

1. **文献独立线**：把上节 5 个缺口加入矩阵，记录全文/摘要/官方程序各自证据等级；
   对 Zou、Zaoui、Noskov 和 Feng 做一轮向前/向后引用追踪。
2. **数据权利与血缘线**：第 3–4 周维护每个候选库的原始来源、许可、允许用途、版本、
   物理电芯 ID、别名、哈希和聚合平台映射；公开可下载不能自动记为许可通过。
3. **标签资格线**：在不向建模方暴露正式结果的前提下，统计每个 `p` 的地标在险数、
   真实 L80 数、删失数和异常恢复数；不得用外推值补齐 L80。
4. **确认保管线**：在任何适配前登记团队是否已看过候选确认库真值。已公开并被团队
   使用过的库只能称“锁定外部评价”，不能伪装成完全盲法；预测文件先哈希再评分。
5. **口头互审线**：真实队员 B 不看稿解释研究问题、H1–H3、原始数据集 LODO、两个
   coverage 和零样本 Conformal 边界；无法解释的内容不得签字冻结。

## 7. 由条件通过升级为 V1 通过的门槛

只有同时满足以下条件，第一阶段才能标记为 `continue`：

1. P0 六项协议缺口写入 V1，且两名真实队员确认；
2. 补入本轮发现的直接文献，仍未发现完全同构工作；
3. H1 的歧义分数明确条件化已知元数据并设局部支持门；
4. H2 冻结 source-threshold 与 target-unlabeled-batch 两个不同场景；
5. H3 与零样本 LODO、最终确认严格分线；
6. 第 3–4 周至少 3 个**原始实验来源**通过身份、许可、前缀、地标和 EOL/删失资格门，
   其中一个在开发前锁定为确认用途；否则按原计划暂停算法开发。
