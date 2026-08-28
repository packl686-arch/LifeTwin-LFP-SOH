# LifeTwin V2｜模型、强基线与区间评价就绪度审计

日期：2026-08-24  
属性：read-only implementation readiness audit；不是协议、训练结果或科学支持证据  
状态快照：A34 已以计算失败/科学门未评价终态关闭；校正后模型就绪开发来源 0、区间内部留出 0；训练 No-Go

22:19 生成的纯工程收据
`q1_v2_outputs/V2_METHOD_FOUNDATION_ENGINEERING_RECEIPT_20260824.json`
（SHA-256 `4afaea5ff54351cbc620256cbc0406ffbf4c7c2e72fc6ab77d30c1a29fadeb40`）已于
22:34 前向标记为 `superseded_intermediate_engineering_snapshot`：其后代码仍在进行 L=0、
坐标基准、多起点、时间原点和历史锁恢复修订，所以其中“130 passed”和文件哈希不能认证
当前文件集。当前入口为
`q1_v2_outputs/V2_METHOD_FOUNDATION_ENGINEERING_RECEIPT_CURRENT_POINTER.json`；稳定代码矩阵
完成测试并在测试后计算哈希以前，没有有效的替代收据。旧收据保留用于时间线审计，且无论
旧、新工程收据都不提高任何电池科学证据等级。

## 1. 结论先行

仓库已经具备区间删失似然的数学内核和两个可直接拟合 `(L,R]`/右删失结局的 AFT
模型，但还没有一条能完成“来源级嵌套选择 → 冻结预测 → 来源等权评价 → 强基线比较”的
当前主分析流水线。经典 KM、Cox、RSF、离散 HGB、IPCW/IBS、Uno C 和固定时点评价目前
仍以精确事件/右删失时间为输入，不能把区间右端点或中点代入后冒充区间主分析。

23:10 的独立反例复核又发现一个必须前向修正的统计缺口：稀疏 RPT 来源若只能在
`p100` 之后的首次合格检查 `E` 确认仍高于阈值，该电芯是在 `E` 延迟入组，而不只是完成
普通的 p100 风险集校正。事件和右删失似然必须分别使用
`[S(L)-S(R)]/S(E)` 与 `S(C)/S(E)`。该问题已在发现后前向修正：端点内核、时间原点、
逐行评分、Weibull/Log-normal AFT 和离散时间模型现均携带逐行 `E`，并保留 `E=0` 的精确
p100 数值等价。合成反例与回归矩阵已通过；但尚未绑定有效协议、真实端点或替代工程收据，
所以仍只是数学/工程修正，不是 ISU 或任何电池来源的性能结果。

因此，下一版不能只“多跑几个模型”。正确顺序是：

1. 完成各开发来源的 p100 左截断与区间端点统一重认证；
2. 生成共同、无后缀泄漏的 prefix-feature manifest；
3. 建立逐电芯区间评分和来源等权聚合；
4. 先运行真正兼容区间结局的基线；
5. 再扩展曲线、深度和域泛化强基线；
6. 最后冻结模型/评价并接触过程封存内部留出。

## 2. 已实现但尚未形成正式主分析的能力

| 能力 | 当前实现 | 能够支持什么 | 当前不能支持什么 |
|---|---|---|---|
| 区间删失 NLL 数学内核 | 历史 A4 `interval_survival.py`；前向 `interval_survival_v3.py` | `(L,R]` 使用 `-log[S(L)-S(R)]`，右删失使用 `-log[S(L)]`；V3 允许 landmark 后剩余坐标 `L=0` 并机械返回 `S(0)=1` | 历史 A4 文件已恢复冻结哈希且不改写；正式 runner 仍未建立 |
| 逐电芯评分与来源等权配对 | `evaluation/interval_survival_scoring.py` | 显式 task/landmark/时间基准；`[S(L)-S(R)]/S(E)` 或 `S(C)/S(E)`；cell→seed→family→family-equal；最差来源、LOFO 与 `>0.05` harm 门 | 仅合成/回归测试；尚未绑定真实端点或模型预测 |
| 绝对坐标→剩余寿命转换 | `evaluation/interval_time_origin.py` | 保留绝对 `E/L/R` 血缘并机械生成 `E-p`、`L-p`、`R-p`；严格 task/landmark/time-scale、行与批次 SHA、round-trip | 只在合成端点验证；尚未接入真实重认证 release |
| 多来源风险集校正纯内核 | `data/multi_source_left_truncation.py` | dense exact-p100、sparse RPT 双侧确认、显式 exact/delayed entry、真正 persistence、互斥流量与守恒 | 尚未建立正式来源适配器或读取新的真实来源 |
| 不可重试运行占位 | `experiments/run_reservation.py` | payload 前原子 reservation；旧 PID/中间目录/终态阻止同编号复用；终态前封存全 payload 路径/大小/SHA 并可复核增删改 | 供未来 runner 接入；A34 历史失败由原 runner 产生且不重试 |
| Interval Weibull AFT | `src/lifetwin/models/survival_baselines_v2.py` | 直接优化 delayed-entry 条件区间似然；来源等权；确定性多起点；记录 `E` 诊断 | 尚无电池数据参数恢复、Hessian/可识别性和可信实现对照 |
| Interval Log-normal AFT | 同上 | 直接优化 delayed-entry 条件区间似然；来源等权；确定性多起点 | 同上 |
| 离散时间线性生存 | `models/interval_discrete_time.py` | 固定网格、delayed-entry event-mass/right-censor likelihood、来源等权、确定性多起点；person-period 权重按 cell likelihood 因子重复 | 不是树、集成或深度强基线；尚无真实数据拟合 |
| 结果无关可识别性门 | `evaluation/selective_identifiability_v2.py` | 唯一值、最大并列、effective tie support、coverage/rejection、Jaccard、flip、Spearman；恒定分数和任何 exact-tie 哈希部分切分均失败 | 通过只表示排序/接受集可评价，不表示预测、校准或拒绝有效 |
| 经典右删失基线 | KM、Weibull/Log-normal AFT、Elastic-net Cox、RSF、离散 HGB | legacy operational exact-R 敏感性 | 不能称区间主任务强基线 |
| 经典删失评价 | `evaluation/survival.py`、`evaluation/ipcw.py` | reverse-KM、IPCW Brier/IBS、Uno C、固定时点校准 | 不支持 `L<t<R` 的不确定事件状态；没有 dynamic AUC |
| 来源权重辅助 | interval AFT 与 interval-discrete 中 family 总权重相等辅助 | 已前向接入三类区间模型；加权标准化与损失均保留来源等权，并记录权重诊断 | 仅合成不等来源测试；尚无电池数据拟合或来源折参数恢复 |

上述代码和测试证明的是数学/工程准备，不是电池科学结果。

## 3. 强基线公平执行矩阵

| 基线 | 本地就绪度 | 公平输入条件 | 当前来源兼容性与动作 |
|---|---|---|---|
| Severson `Delta Q(V)` | 已有 `features/curves.py` 与 outcome-free 的 `features/external_curves.py` | cycle 10/100 放电电压与库仑量；2.0–3.5 V 共同域；每曲线至少 50 个有效点 | MATR 最适合，须冻结 raw BEEP→canonical adapter；Michigan/Stanford/ISU 先过曲线字段兼容门；Farasis 尚未读 schema。正式基线禁止使用会联接 `cycle_life` 的旧路径 |
| BatteryLife / CyclePatch | 固定仓库 `D:/LFPData/BatteryLife_code_3b17bb5`，提交 `3b17bb53202e10711deae0448c91f84144bb3dd9` | 每圈电流、电压、充/放电容量、时间，并重采样为官方张量；LifeTwin 来源级折分；独立深度环境 | sparse checkout 缺 `models/`、`layers/`、`utils/`、`train_eval_scripts/` 工作树；当前 `.venv` 缺 torch/accelerate/BatteryML/denseweight/deepspeed。Michigan/Stanford 表示最接近但端点未就绪；若更换生存头，必须称 “CyclePatch representation + LifeTwin interval head” |
| BatLiNet | 只有官方论文/补充笔记和 Code Ocean DOI 线索 | 官方 capsule、许可、可执行 revision、依赖锁、完整跨电芯输入 | 当前所有来源均 `not_fairly_executable`；不得用近似实现沿用 BatLiNet 名称 |
| Retrieval / kNN | 有本地邻域、歧义和最近邻代码 | 共同 prefix 特征；邻居结局需转换成区间生存分布 | 可作为 “LifeTwin kNN retrieval baseline”，不能称 Zou 2026 复现；须等端点与特征 release 就绪 |
| 域泛化 | 规范预列 source-normalized ERM、CORAL、GroupDRO | 至少两个独立训练 family；只在内层来源选择超参数 | 仅 source transforms 存在；尚无 CORAL、GroupDRO、统一 runner。当前 model-ready family=0，不能正式运行 |
| 区间生存 | pooled/feature Weibull、Log-normal AFT 与固定网格 interval-discrete 已有 | 重认证的 p100 prefix、`L/R/event`、来源标识 | Michigan/MATR/ISU 重认证后最先可跑；Stanford 等 A34 后语义修正；Farasis 尚无端点 |

## 4. 区间主分析缺口

### 4.1 条件寿命时间原点的纯转换层已实现，真实 release 尚待接入

V2.0 规范把主任务写成 landmark `p` 之后的剩余寿命 `R=T-p`，但 A4 以后端点表保存的
`left_bound_coordinate`/`right_bound_coordinate` 是绝对观测坐标，现有 interval AFT 接口也只
接收一组正的 `L/R`，没有机械记录调用者传入的是绝对坐标还是剩余寿命。当前尚无 V2 模型
运行，因此这个矛盾还没有污染性能结果，但在新模型锁前必须前向修正，不能由 runner 暗中
决定。

推荐主合同是：端点 release 继续保存绝对观测坐标和 `landmark_coordinate` 以便审计；进入
条件寿命模型和评分器时，机械转换为 `L_R=L-p`、`R_R=R-p`，右删失为 `L_R=C-p`，模型输出
`S_R(r)=P(T-p>r | T>p, X_p)`。若另做绝对时间敏感性，则模型必须显式输出
`P(T>t | T>p, X_p)`，并使用条件似然，而不是把截断后的样本直接放进无条件 AFT。两种时间
基准不得在同一表、同一 seed 或同一候选—比较器配对中混用。

`evaluation/interval_time_origin.py` 已把这套合同做成纯转换层：每行保留绝对端点，生成
`remaining_after_landmark` 坐标、输入/转换 SHA，并严格 round-trip；混合 p50/p100、landmark
或 time scale 会 fail closed。`interval_survival_v3.py` 也已前向支持 `(0,R]`，而历史 A4
实现与测试已精确恢复锁定哈希。剩余完成门是：把真实重认证 release 接入转换层，新模型
manifest 锁定唯一时间原点，并在正式评分前核对端点行与模型行的批次 SHA。

上述转换只覆盖在 landmark 时已精确确认 `T>p` 的电芯。对稀疏 RPT 的双侧确认，若首个
post-p100 above-threshold 观测位于 `E_abs>p`，必须另外保存 `entry_absolute=E_abs`、
`entry_remaining=E_abs-p`、左右风险确认锚和 `entry_mode`。模型目标仍可写成 p100 后剩余
寿命，但观测似然须条件于 `T>E_abs`；也就是事件减去 `log S(E)`，右删失同样减去
`log S(E)`。当前纯工程层已实现该条件项；未来 runner 若不能逐行提供 `E`，则只能把这部分
电芯拆成“post-p100 RPT 锚点条件寿命”独立估计对象，不能与 exact-p100 来源混合为同一 NLL。

此外，区间似然还依赖巡检过程相对潜在 crossing 可忽略（coarsening/inspection at
random）的假设。正式来源适配器必须报告 planned 与 realized RPT schedule、缺访/提前终止、
检查时点与既往容量/工况的关系，并预声明共同网格和 schedule-shift 敏感性；只报告 interval
width 不足以证明跨来源可比。

### 4.2 逐电芯评分

纯评分实现现已输出：任务、匿名键、family、landmark、时间尺度/基准、`L`、`R`、
event/right-censor、interval width、likelihood mass、NLL 与 clip flag，并对 `L>=R`、
坐标不一致、重复匿名键、混合 landmark/时间基准及批次内不同 clip epsilon fail closed。
该实现尚未绑定正式新协议、真实端点 release 或冻结模型预测，因此是工程就绪，不是已完成
主分析。

### 4.3 来源等权聚合

冻结顺序必须是：

```text
cell NLL
→ 每个 seed 的 family 均值
→ 同一 family 内 seed 平均
→ 候选减比较器的 family contrast
→ family 等权总体差值
```

现实现输出每个 family 的样本数、事件/删失数、裁剪计数、区间宽度、差值、最差 family、
leave-one-family-out 和严格 `delta>0.05` 的有害 family 指标，并强制全部 family 使用相同
seed 集、同一 family 跨 seed 使用相同 cell 集。来源级置信/预测区间和 family-level
重采样仍未实现。禁止 cell pooling，也禁止把 seed 当独立来源。

### 4.4 区间兼容模型

第一批正式候选应限制为：

1. pooled/intercept-only interval baseline；
2. Interval Weibull AFT；
3. Interval Log-normal AFT；
4. 真正以区间内 bin 概率总和优化的 interval discrete-time model。

Turnbull NPMLE 可作为非参数基线；若没有可靠实现，至少保留无特征的 interval AFT。
Cox、RSF、当前离散 HGB 只能降为 legacy exact-R 敏感性，直到获得真正区间适配实现。

### 4.5 IBS、AUC 与校准

当前经典 IPCW 不能直接处理 `L<t<R`。主结果继续使用区间 log likelihood。时点风险、
Brier 与校准应优先报告不确定事件状态的部分识别上下界；Turnbull 或多重插补只能作为
预声明敏感性并写清假设。现有 IPCW/IBS、Uno C 与固定时点校准保留给 exact-R operational
sensitivity；dynamic AUC 尚未实现。

## 5. 最小可执行实现顺序

### P0-1：统一端点与特征 release

- A34 已以路径长度导致的计算失败关闭；另立 post-result development-only 候选，前向修正
  短路径写入、optional temperature、charge/rest 零放电与 capacity-producing cycle 语义；
- 用一个共用内核重认证 Michigan、MATR、ISU 的 p100 左截断与区间端点；
- 纯内核已将“排除 p100 前已 crossing 的 landmark 风险集校正”与“post-p100 右锚造成的
  delayed entry”分开，并在全链携带 `E`；尚待真实适配器和 manifest 绑定；
- 每源每变体输出互斥流量、风险确认类别、测量类型与检查间隔；
- 每源报告 planned/realized inspection schedule、缺访机制与共同网格/schedule-shift 敏感性；
- 生成只依赖 p100 及以前的共同 prefix manifest。

### P0-2：实现评分与来源聚合

- 纯工程层已实现逐电芯 interval NLL、family-equal aggregation、paired family contrast、
  最差 family、leave-one-family-out，并用不等大小来源合成反例区分 family-equal 与
  cell-pooled；
- 尚待正式协议把这些函数绑定到真实端点、模型预测、匿名身份 manifest 和来源级推断。

### P0-3：强化 interval AFT 与补基线

- 来源权重、确定性多起点和边界/梯度诊断已进入两个 interval AFT 与离散线性生存基线；
- Hessian/参数可识别性、可信实现数值对照和电池数据收敛诊断仍缺；
- 参数恢复、行序不变、权重复制等价、极宽区间压力测试；
- 用冻结的 R `survival`/`icenReg` 数值夹具交叉核验 interval AFT/Turnbull；
- 用 `scikit-survival 0.28.0` 对照经典 IBS、Uno C、dynamic AUC 敏感性实现。

### P0-4：可识别性门

纯工程实现已覆盖冻结的唯一值、最大并列、effective tie support、运输 coverage、rejection、
Jaccard、flip 与 rank correlation；恒定分数和阈值处 exact tie 的 hash/index 部分切分均不能
再制造“稳定通过”。下一步必须把它接入内层来源选择，并与 outcome-aware utility gate、
matched random、no rejection 严格分离。

### P0-5：来源级嵌套 runner

外层完整留出一个 family；内层只能用剩余开发 families 选择模型、超参数、时间网格和
拒绝策略。预处理、删失模型、区间校准、风险阈值和强基线预算均不得看到外层结果。

### P1：富曲线与深度基线

- MATR outcome-free `Delta Q(V)`；
- 独立锁定环境中的 CyclePatch representation；
- source-normalized ERM、CORAL、GroupDRO；
- BatLiNet 只有在官方 capsule与许可落地后才进入可执行矩阵。

## 6. 必须具备的测试

- 手算 interval event、right censor、极宽区间、零 probability mass、landmark 条件化和
  delayed-entry `S(E)` 条件项；
- 同一潜在寿命、不同首个 post-p100 检查 `E` 不得制造伪来源效应；`E=0` 必须与 exact-entry
  历史实现数值等价，且 `0<=E<=L/C` 之外 fail closed；
- prefix 后缀不变性和 inspection schedule 攻击；
- 候选/比较器匿名键不一致、缺 family、重复 seed、cell pooling 和 cell-level bootstrap
  必须 fail closed；
- Interval AFT 参数恢复、多起点一致、权重复制等价和极端删失；
- `R<=t`、`L>=t`、`L<t<R`、右删失早于/晚于时点的全部状态；
- 来源级 bootstrap/permutation 只能重采样 family。

## 7. 当前证据边界

- 本审计没有运行电池数据、模型或留出评分；
- 没有增加 development/holdout family 计数；
- “本地代码存在”不等于“已经公平运行”；
- “官方仓库存在”不等于许可证、环境、输入和 split 已兼容；
- 只有端点、特征、来源角色和评价在结果前冻结后，强基线结果才可进入当前论文证据。
