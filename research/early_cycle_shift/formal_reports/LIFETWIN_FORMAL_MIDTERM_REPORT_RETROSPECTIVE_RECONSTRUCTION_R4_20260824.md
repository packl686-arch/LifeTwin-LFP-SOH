# LifeTwin 科研项目中期报告（回顾性重建 R4：含竞品差异与参考文献）

> **文件属性：RETROSPECTIVE RECONSTRUCTION / 非同期提交件**  
> 真实生成日期：2026-08-24；R4 更新于 A34 运行期间  
> 本稿依据当时已形成的 V1 协议、Week 1–13 产物和机器结果回顾性重建；不倒签，
> 不声称曾以本稿同期提交。文中“中期”是研究阶段角色，不是当前科学状态。

## 一、中期目标

中期阶段原计划完成问题冻结、数据资格、无泄漏特征、开发来源 LODO、基线模型、选择性
预测 H1/H2 分析和 Week 13 稳健性，为后续一次性留出确认及论文写作提供依据。

## 二、已完成的阶段工作

### 2.1 问题与证据边界

论文主问题已从不可验证的“真实 15–25 年寿命精度”收窄为早周期寿命跨来源预测与拒绝
决策。明确禁止把公开短期筛查、条件均值轨迹、合成 25 年压力测试、竞赛界面或 CI 通过
写成真实电芯长期验证。

### 2.2 V1 数据与标签流水线

V1 开发审计使用 MATR 与 ISU 两个来源，按物理电芯隔离，构造 p50/p100 早期特征和
first-recorded complete-case L80 标签。训练折内拟合归一化、模型和拒绝阈值，完整来源作为
LODO 目标折。该设计比随机行拆分更严格，但两个来源意味着每折实际上只用一个来源训练，
来源、实验室、化学体系和终点口径完全混杂。

### 2.3 候选模型与评价

候选包括来源中位数、Ridge、Elastic Net、随机森林、Histogram Gradient Boosting、
Gaussian Process 与 log-normal AFT。寿命点误差使用绝对对数误差及其平均值 MALE；拒绝
评价使用 risk–coverage、AURC 和固定覆盖率风险；区间评价检查名义 90% 覆盖。

### 2.4 H1/H2 正式开发结果

- H1：联合风险分数在 20/20 主分析单元中为常数，风险排序不可识别，因此 H1 不可估，
  也不支持。
- H2：p50 的四种非随机排序相同；p100 联合分数相对 uncertainty-only 的 AURC 差值约
  `+0.0283`，80% 覆盖风险差值约 `+0.0458`，正值表示联合分数更差。后者条件式电芯
  bootstrap 95% 区间约为 `[+0.0107,+0.0850]`，但它只是在两个已观察 campaign 内的
  选择后重采样，不能解释为新来源总体显著性。
- 名义 90% 区间覆盖约为 p50 `0.6275`、p100 `0.5255`，明显欠覆盖。

### 2.5 稳健性与伪稳定

冻结小扰动下平均 MALE/AURC 变化较小，只能说指标对这些小扰动变化不大，不能说模型
可靠。后续 700/700 表面决策稳定来自恒定风险分数与固定哈希并列规则，是伪稳定，不是
有效风险排序。A1/A2 等失败尝试已永久保留。

## 三、阶段交付状态

| 项目 | 中期阶段状态 | 科学解释 |
|---|---|---|
| V1 LODO | 已计算 | 两来源探索性开发审计 |
| H1 | 已计算 | 不可估、未支持 |
| H2 | 已计算 | 开发证据不支持 |
| 90% 区间 | 已计算 | 明显欠覆盖 |
| 稳健性 | 已计算 | 描述性；不能挽救 H1/H2 |
| Tongji | 未评分 | 同路径过程封存候选，非外部盲法 |
| 当前 Q1 科学门 | 未通过 | 来源、删失、强基线和留出均不足 |

测试、哈希、文件清单和图件确定性只证明实现与产物可追踪，不提高科学证据等级。

## 四、发现的主要问题

1. **风险分数不可识别**：83 个观察事件中可出现 82 个并列，阈值覆盖常落到 0% 或
   100%，使 AURC 比较缺乏可辨识性。
2. **选择与描述复用**：同一两个开发折参与模型/拒绝配置选择，又被用于 H2 与区间描述。
3. **删失样本被排除**：V1 point-risk 是 complete-case 任务，不能声称解决右删失。
4. **终点观测不等价**：密集常规容量、稀疏 RPT 和处理后坐标的巡检制度不同。
5. **来源数量不足**：两个来源无法做来源级嵌套验证，也无法估计新来源效果分布。
6. **强基线不足**：当代方法尚未在相同输入、端点、折分和预算下公平比较。

## 五、中期后的正式路线调整

### 5.1 V1 与新路线分层

V1 永久命名为“two-source historical exploratory operational
first-recorded complete-case development audit”。所有 V1 数字必须带该限定。新区间删失
主线不继承 V1 的模型性能数字。

### 5.2 新 estimand

主终点改为按冻结观测规则定义的容量阈值穿越区间 (L, R] 与右删失下界。逐来源报告
巡检频率、区间宽度、恢复比例、79%/80%/81% 与 persistence 敏感性；p100 设为下一协议
的主要地标，p50 为次要地标。

### 5.3 来源资格与角色

至少 4 个测量构造可辩护的开发来源和 2 个过程封存留出来源才进入完整训练—确认工作流。
support-qualified 与 analysis-eligible comparable 必须分列；单纯 25/25 样本数量通过不等于
测量同构。留出角色一旦冻结不可因结果失败改作开发。

### 5.4 选择性方法可用门

任何新确认前冻结最小唯一值数、最大并列比例、阈值实际覆盖范围、非退化拒绝率、接受集
稳定性，以及相对 random/no-rejection 的最低增益。失败门在结果前机械判定。

### 5.5 删失感知与来源级统计

新区间似然、IPCW、生存校准、time-dependent discrimination、integrated Brier score 与
适当生存损失进入主评价或并列主评价。来源等权汇总；同时规划平均来源效应、新来源预测
区间、有害来源概率和异质性敏感性。

## 六、计划偏差与时间顺序

| 变更 | 当时已经看见什么 | 当时尚未看见什么 | 定性 |
|---|---|---|---|
| V6 解释性修订 | H1 结果 | 新留出结果 | post-result amendment |
| V7/V8 指标实现修复 | 实现问题 | 修复后的指标结果 | mechanical pre-metric fix |
| A4 区间 L80 | V1 负结果及删失边界 | A4 模型结果 | forward post-result redesign |
| 后续来源重认证 | 各来源先前资格/结构结果 | 新协议模型结果 | dated forward amendments |

这些材料不称完整预注册；所有旧失败和原结果不覆盖。

## 七、当前恢复检查点（2026-08-24 重建时附加）

本节不是中期时已有事实，而是为防止旧报告被误读而附加：当前校正后模型就绪端点开发
来源为 0、区间内部留出为 0；尚无 V2 删失感知模型、强基线或一次性评分结果。A30 是
Stanford 全队列语义-QC诊断失败，A32 是归档访问前入口失败；A33 在匿名进度 70/181 后
进程中断且没有完成产物。A34 使用新 run ID 复用未改动的 A32 位置级科学引擎，已于
2026-08-24 20:57:46 启动并等待自然原子关闭；中间目录和匿名进度不是科学结果。当前
JCR Q1 结论仍为 **No-Go**。

## 八、直接竞品差异摘要（2026-08-24 重建时补充）

| 近邻工作 | 已有能力 | 当前 LifeTwin 不能跨越的证据差距 |
|---|---|---|
| Severson ΔQ(V) | 电池专用早周期曲线特征与固定测试 | V2 尚未在兼容输入上公平复现 |
| BatteryLife/CyclePatch | 16 数据集与广泛模型基准 | 数据广度、深模型与统一适配均更强；终点/删失规则需重建 |
| BatLiNet | 多来源、跨条件深度迁移 | 本项目暂无同预算官方强基线结果 |
| Meta-learning / foundation models | 未见工况或跨数据集 zero-shot/适配 | 目标标签暴露与来源角色需分开；LifeTwin 不能声称跨数据集首创 |
| 选择性回归理论 | 条件方差或检验式拒绝 | LifeTwin 的价值只能来自电池删失、来源审计与可识别性实证 |

因此，中期负结果不能外推为“所有当代方法均失败”。新协议必须在相同输入、终点、来源级
折分和调参预算下完成可执行比较，或明确记录不可公平比较。

## 九、后半程完成判据

1. 每个当前来源完成左截断、区间删失和互斥流量重认证；
2. 至少 4 个开发 family 同时通过支持与预模型测量构造门；
3. 强基线在统一输入、终点、折分和预算下完成；
4. 风险分数可识别性门通过，或诚实报告通用失败模式；
5. 模型、校准、拒绝规则与统计计划先锁定，再接触留出资格/真值；
6. 至少 2 个来源级留出按预声明规则一次性评分；
7. 正文、补充、图表、复现包和正式结题材料的证据等级一致。

## 十、参考文献

| 编号 | 文献 |
|---|---|
| [1] | Severson, K. A. et al. Nature Energy 4, 383–391 (2019). DOI: 10.1038/s41560-019-0356-8. |
| [2] | Attia, P. M. et al. Journal of The Electrochemical Society 168, 090547 (2021). DOI: 10.1149/1945-7111/ac2704. |
| [3] | Tan, R. et al. BatteryLife. KDD 2025, 5789–5800. DOI: 10.1145/3711896.3737372. |
| [4] | Zhang, H. et al. Battery lifetime prediction across diverse ageing conditions with inter-cell deep learning. Nature Machine Intelligence 7, 270–277 (2025). |
| [5] | Hendrickx, K. et al. Machine learning with a reject option: a survey. Machine Learning 113, 3073–3110 (2024). |
| [6] | Zaoui, A. et al. Regression with reject option and application to kNN. NeurIPS 33 (2020). |
| [7] | Tibshirani, R. J. et al. Conformal Prediction Under Covariate Shift. NeurIPS 32 (2019). |
| [8] | Barber, R. F. et al. Conformal prediction beyond exchangeability. Annals of Statistics 51(2) (2023). |

## 十一、重建依据（仓库内证据）

- `../CURRENT_STATUS.md`（唯一当前状态入口）
- `../authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/analysis_v3/h1_report.json`
- `../authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/analysis_v3/h2_development_report.json`
- `../authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/robustness_v1/robustness_report.json`
- `../manuscript/WEEK20_Q1_SUBMISSION_READINESS_20260823.md`
- `../q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A4_INTERVAL_L80_20260823.md`
- `../LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md`






