# 早期循环跨数据集选择性预测协议 V1（冻结正文）

版本日期：2026-08-23  
状态：**协议 V1 已具备机器冻结条件；真实开发发布、训练与调参仍 No-Go，等待独立的
`TRAIN_AUTHORIZATION.json`**  
来源：V0 候选稿、历史只读复核、2026-08-22–23 自动治理变更与无结果协议修订。本正文
连同设计锁、修订、环境锁和协议冻结记录构成 V1 预注册对象；任何一个对象均不单独构成
实验授权。

## 0. 2026-08-23 多化学路线与角色冻结补充

A2 数据门得到 MATR、ISU-ILCC、Tongji 三个合格 source families，但只有 MATR 是 LFP。
因此已按预定分支选择 `multi_chem_revise`，详细机器规则冻结于
[`MULTI_CHEMISTRY_ROUTE_AMENDMENT_V0.json`](MULTI_CHEMISTRY_ROUTE_AMENDMENT_V0.json)，
初始来源角色冻结于 [`SOURCE_FAMILY_ROLE_LOCK_V0.csv`](SOURCE_FAMILY_ROLE_LOCK_V0.csv)；
V0 前缀包结构失败后，在任何 V1 真实读取前以
[`SOURCE_FAMILY_ROLE_LOCK_V1.csv`](SOURCE_FAMILY_ROLE_LOCK_V1.csv) 保持同一角色并只
修订 Tongji 前缀访问策略。
本补充优先于第 9 节保留的 2026-08-22 历史执行门：

- 主任务扩为显式标注 chemistry domain 的跨公开数据集可充电电池循环寿命预测；不得
  作三个 LFP 数据集或 LFP 专属验证主张。
- MATR 与 ISU 是 development families；两折 development LODO 只用于冻结 H1/H2 的
  表示、模型、权重和阈值。
- Tongji 三个化学档案合并为一个 `process-sealed_same_path` 留出 family；不得参与表示、
  scaler、模型、阈值、选择器或 H1–H3 调参，也不得进行 few-shot 校准。
- leave-one-chemistry-out 仅作至少两个源训练 families、每地标至少 25 个观察事件的
  feasibility-gated sensitivity；不满足就报告 `not_estimable`。
- 当前已冻结路线、角色、标签发布计划、Tongji 仅前缀包、MATR/ISU 开发包生成器、指标、
  seed、V1 可执行候选网格和代码环境；独立训练授权仍不存在，训练继续 No-Go。

该修订的规范内容 SHA-256 为
`e1ed489608ffadaf8a73f2a0fbaa913ab148b9f786f0c1fc1922e18b53c08582`。

2026-08-23 后续执行已生成并验证 Tongji `confirmation-prefix-v0.4` outcome-free 包：
p50 100 个、p100 78 个、共同 78 个 opaque cells。V0 的循环行顺序假设失败原样保留；
V1 只解析全文件的 cycle-control 列，并只在 `cycle<=p` 时数值化容量。包和仓库外映射
custody 已冻结，但目标包作为模型输入、逐电芯真值和评分仍未授权。详见
[`TONGJI_PREFIX_PACKAGE_RESULT_V1.md`](TONGJI_PREFIX_PACKAGE_RESULT_V1.md) 与
[`INTERIM_DATA_GATE_STATUS_20260823_A4.json`](INTERIM_DATA_GATE_STATUS_20260823_A4.json)。

### 0.1 2026-08-23 第 5–8 周工程锁

MATR/ISU development-release 生成器、精确计数和授权先于源访问规则已冻结于
[`DEVELOPMENT_RELEASE_MANIFEST_PLAN_V0.json`](DEVELOPMENT_RELEASE_MANIFEST_PLAN_V0.json)。
主风险、AURC、80% 接受点、90% 区间、seed、候选模型库存及 H1–H3 成败条件冻结于
[`EXPERIMENT_DESIGN_LOCK_V0.json`](EXPERIMENT_DESIGN_LOCK_V0.json)。经典模型、源域内层
CV、交叉拟合不确定性、歧义/domain/uncertainty 分数、区间、family-LODO、无真值预测
commitment 与聚合式密封评分器已完成合成实现；集成回归为 147 passed、1 个仅限合成
GPR 优化边界 warning，未运行真实数据拟合。

结果前修订 [`PROTOCOL_AMENDMENT_V1_20260823.json`](PROTOCOL_AMENDMENT_V1_20260823.json)
明确：V1 主网格为 7 类已实现的经典/生存候选；缺少已安装固定 PyTorch 环境的 LSTM、
TCN，以及无法由冻结容量/SOH 发布无损构造官方曲线张量的 BatteryLife cycle-patching
模型，保留为后续复现槽但不进入 V1 主网格。阈值、分区、指标、seed、H1–H3 与 Tongji
角色均未改变。最终 Windows CPU 环境冻结于
[`ENVIRONMENT_LOCK_V1_20260823.json`](ENVIRONMENT_LOCK_V1_20260823.json)。Training
No-Go 不变，Tongji 输入、真值与评分均关闭。

## 1. 研究设置分线

四个设置必须互斥报告，不得合并证据等级：

1. `LODO-zero-label`：一个完整原始实验活动作为目标域；目标域不提供任何标签用于训练、
   阈值、模型选择或校准。
2. `few-shot-target-calibration`：目标域提供少量带标签电芯。若预测器需要适配，目标电芯
   必须拆成 `adaptation / conformal calibration / final test` 三个物理隔离集合；若不
   适配，至少拆成 `calibration / final test`。
3. `process-sealed-retrospective-holdout`：完全不参与开发、模型选择、H1–H3 调参或
   few-shot 抽样；同一自动化路径先锁定预测与配置哈希，再运行只输出预定指标的评分器。
   该设置不是人员独立，也不得称外部确认或完全盲测。
4. `custodian-scored-external-confirmation`：仅在未来存在非参赛队员外部保管方时启用；
   预测先锁定，由外部保管方评分一次并返回冻结结果。它是可选升级，不阻塞 20 周主线。

## 2. 统计单位与 LODO 域

- 统计单位是物理电芯。
- `campaign_id` 代表实际生成电芯轨迹的原始实验活动，不代表
  BatteryLife、BatteryML、BatLiNet、CellJAR 等聚合或处理平台。
- `source_family_id` 表示共享设备、同一电芯批次、连续实验计划或其他可能造成相关性的
  campaign 家族。campaign 是资格与报告单位；在 family crosswalk 未证明相互独立前，
  同一 family 的 campaign 在 LODO 中保守地共同留出，不能拆成多个独立外部证据。
- 每个电芯必须登记原始 cell ID、campaign、来源 URI、原始/处理版本、文件哈希及所有
  聚合平台别名。同一物理电芯的不同文件、批次续段或平台副本只能属于一个折。
- 主 LODO 先按 `campaign_id` 定义，再应用冻结的 `source_family_id` 共同留出约束。
  是否把同机构、同硬件、同型号的连续活动归入同一 family，必须在资格结局统计返回前
  依据实验血缘冻结。MATR/Severson 与相关 Attia/CLO 活动当前必须共同留出；UConn
  64-cell、UConn 108-cell second-life 与 ISU-ILCC 在权威 crosswalk 闭合前也按共同
  `UCONN_ISU_ILCC_AGING` family 保守留出。

## 3. 地标任务与标签

主前缀 `p ∈ {50, 100}`；`p=20` 仅作预定敏感性分析。主输出预测总寿命 `L80`，
`L80-p` 只作为可推导的剩余寿命次指标，避免在不同前缀间偷换标签。

每个前缀单独执行地标资格门：

1. 电芯存在完整、合格且只含 `1..p` 的输入前缀；
2. 第 `p` 循环仍在险：`SOH(p) > 0.80`；
3. 若已观察到 `L80`，必须满足 `L80 > p`；
4. 未观察到 L80 的电芯登记为右删失，并保留随访截止，不得外推成完整标签；
5. 在点预测主分析中只使用真实观察到 L80 的地标后完整案例，同时报告这一限定造成的
   选择边界。

`p=50` 与 `p=100` 的前缀效果主比较采用两者共同合格队列。每个前缀各自的全体地标
队列另作补充，禁止把不同幸存者队列的差异解释成纯粹的“多看 50 个循环”的增益。

L80 只由原始容量轨迹的实际阈值事件得到。具体 `Q_ref`、异常恢复、RPT 和缺失循环规则
必须逐 campaign 在数据审计中预先登记；任何线性外推寿命都不进入主标签。

### 3.1 预先冻结的最低可评价样本门

门槛 ID：`MAIN_LODO_MIN25_V0_20260822`。以下门槛在逐 campaign 的资格结局计数返回前
于 2026-08-22 冻结。冻结前团队已经知道 30/18/8 这类公开或文件名层面的粗计数，因此
它不是“对候选总数完全盲”的设定；但逐电芯 L80、地标资格和真实可评分数均未读取。
门槛来自 80% 接受率下
至少保留 20 个可评分点的离散度要求，不根据 30/18/8 或逐电芯 L80 结果下调：

- 每个拟作为主 LODO 目标折的 campaign，在 p=50 和 p=100 下均须有至少 25 个
  `at_risk_at_landmark` 电芯及至少 25 个真实观察到 `L80>p` 的完整案例；
- p=50 与 p=100 的主前缀比较须有至少 25 个共同合格、真实观察 L80 的物理电芯；
- role-locked holdout/confirmation 在每个主前缀须至少有 25 个可正式评分电芯，使 80% 接受率下
  至少有 20 个 accepted predictions；
- 低于门槛的来源可作为描述性/补充数据，但不计入“3 个合格主 campaign”，也不能通过
  合并 wrapper 副本或事后降低门槛补足。

该样本门只保证最基本的指标分辨率，不代表统计功效充分。删失机制、族内相关或 bootstrap
不稳定仍可触发暂停；正式功效分析须在不读取目标结局的前提下另行冻结。

## 4. 输入与未来标签防火墙

允许输入：截至循环 `p` 已获得的容量/SOH、充放电曲线特征、时间、温度、倍率、DoD、
协议、化学体系、测量质量和缺失标记。

禁止输入：`p` 后的任何轨迹、总寿命、EOL 标记、最终文件长度、以完整轨迹拟合的参数、
全数据集归一化统计、含结局暗示的文件名或缓存字段。归一化、表示学习、缺失填补和邻居
距离只在源训练电芯拟合。

## 5. H1：歧义的可检验定义

候选歧义度仍为源训练近邻最终寿命的稳健离散度，但增加两个停止门：

- 已知化学体系、温度、倍率和 DoD 的处理方式必须冻结：条件化、分层或作为距离特征，
  不能在查看目标误差后选择。
- 必须满足最小有效邻居数和最大训练域距离。局部支持不足时，歧义记为
  `not_identifiable`，交由 domain score 处理，不强行赋成“大歧义”。

训练样本的歧义分数必须交叉拟合。H1 的主证据不是一个汇总相关系数，而是比较源域训练
的风险排序模型在加入 `A_p` 前后的配对增量；每个目标 campaign 单独报告，再等权汇总。

## 6. H2：两种拒绝场景与动作定义

主 risk–coverage 只使用二元动作：

- `accept`：签发固定基础预测器的点预测；计入 selective coverage 和 accepted risk。
- `abstain`：不签发数值；不计入 selective coverage。

`fallback` 作为单独三动作决策分析：使用预先指定的简单模型，其预测不混入主 RC 曲线；
另行报告主模型接受率、fallback 率、完全拒绝率和预定决策成本。

拒绝阈值分两种不同场景：

1. `source-threshold`：阈值仅由源训练/校准电芯冻结；到目标域后报告实际接受率，不能为
   达到 80% 而使用目标标签调阈值。
2. `target-unlabeled-batch-ranking`：只使用目标批次无标签风险分数的排序选择 80%；这是
   transductive batch 场景，不等同单电芯在线签发，必须单列。

所有拒绝分数共用同一基础预测器。主风险为绝对对数寿命误差
`|log(L80_hat)-log(L80)|`；MAE、MAPE 为次指标。完整经验 AURC 按每折所有可达到接受数
计算并采用 campaign-macro 汇总，同时报告 bootstrap 区间和 80% 接受率风险。随机拒绝
使用至少 1,000 次预先生成的随机排列给出区间。

## 7. H3：少量目标域校准

H3 不再被称为零样本 LODO。校准样本量网格在逐库可用电芯数审计后、任何目标标签读取
前冻结。每个样本量重复预定的物理电芯抽样，同时评价：

- interval coverage 偏差；
- 平均区间宽度；
- 80% selective coverage 的风险偏差；
- 拒绝阈值稳定性。

只有覆盖偏差改善且宽度没有超过预定容忍代价，才可称为“改善”；单纯无限加宽区间不算
H3 成功。普通 Conformal 的形式表述继续受交换性、固定预测器和目标校准/测试隔离约束。

## 8. 删失与报告边界

每个 campaign、每个 `p` 必须报告：原始电芯数、地标在险数、观察到 L80 数、右删失数、
删失比例、随访截止和排除原因。若删失比例或机制使完整案例比较不可解释，点预测论文线
暂停，另立生存分析协议；不得临时外推标签补齐样本。

## 9. 历史执行门与当前覆盖

截至 2026-08-22：

- 第一阶段结论为 `conditional_pass_revise_before_freeze`；
- 第 3–4 周数据资格审计可以继续；
- 公开元数据补充审计发现 UConn 64-cell LFP/Gr 活动，当前形成 MATR、HUST、UConn
  三个**条件** LFP source families；完全合格 campaign 与可锁定确认集仍均为 0；
- 模型训练、联合分数权重选择、正式 LODO、H1–H3 检验和 SNL 真值打开全部为
  `blocked`；
- 只有至少 3 个原始实验 campaign 通过许可、身份、前缀、地标和 L80/删失门，且来自
  3 个可视为相互独立的 source families，并有一个来源被锁定为过程封存留出用途后，
  才可形成
  训练授权记录。

截至 2026-08-23，上述历史门已由 A2–A5 后续记录覆盖：MATR、ISU-ILCC 与 Tongji
三个原始 campaign/family 已通过各自资格门；MATR/ISU 锁为 development，Tongji 锁为
`process-sealed_same_path`。这只满足协议冻结的数据前提，不自动生成训练授权，也不把
Tongji 变成独立外部确认。真实开发包仍未生成，逐电芯开发标签仍未释放。

数据/标签过程封存按四阶段执行：

1. `qualification_summary`：受限执行器在规则、snapshot、最小样本门冻结后运行，只写
   守恒汇总或 pass/fail，不打印逐电芯结局；
2. `authorized_development_release`：训练授权后，只对 development campaign 释放
   逐电芯前缀和训练标签；
3. `confirmation_prefix_release`：确认候选只释放 opaque ID、严格 1..p 前缀、允许
   元数据、schema 和哈希，不释放逐电芯结局；
4. `one_time_scoring`：预测、配置、代码、环境、评分脚本、eligible opaque-ID 清单、
   指标和种子全部冻结并保存不可变副本后，由自动封存评分器运行一次；只有可选外部确认
   才交给非队员外部保管方。

角色或 snapshot 发生变化时，资格与访问暴露审计重新开始，不能沿用旧留出资格。

当前 SNL 固定处理 snapshot 的文件名证据只能建立 18 个 LFP 条目，低于确认门的 25；
因此该 snapshot 已触发确认 No-Go。不得下调门槛。若原始 BatteryArchive 路径获准，
须作为新 snapshot 完整重启审计。

在任何逐电芯结局读取前，依据 2026-08-22 新核验的官方公开元数据作如下协议修订：
`UCONN_ISU_ILCC_LFP_2025` 先作为 LFP 过程盲确认候选接受文件 manifest、snapshot、
family crosswalk 与无标签 p=50/100 资格审计；`UCONN_MATHWORKS_LFP_SECOND_LIFE_2025`
仅是同 family 备用，不能增加独立证据数。若 UConn 和 SNL 新 raw 路径仍不能形成确认集，
再按 ISU-ILCC → Tongji → RWTH → Stanford formation 的既定顺序只做无标签多化学
资格审计；ISU-ILCC 与 UConn family 共同留出，且不能按预测结果选择候选。

## 10. 自动冻结与授权门

队员互审、口头考试和双签已按用户 2026-08-22 指令取消，不再构成待办或授权条件。V1
只有在下列机器可核验对象全部存在后才能冻结：

1. 协议正文、逐 campaign Q_ref/L80/排除规则和 source-family crosswalk 的 SHA-256；
2. 至少 3 个合格 campaign 的资格 summary 与 manifest；
3. 完整数据访问/暴露日志；
4. 分区、指标、seed、代码和环境锁；
5. schema、守恒、未来标签防火墙和禁止字段测试全部通过；
6. 机器可读 `PROTOCOL_FREEZE_RECORD` 明确 `independent_human_review=false`；协议冻结后，
   若用户另行决定开始真实实验，再签发内容与冻结记录 SHA-256 精确绑定的
   `TRAIN_AUTHORIZATION.json`。协议冻结不能自行生成或替代该授权。

LSTM、TCN 与 BatteryLife cycle-patching 槽的 V1 资格以无结果修订为准，不再阻塞 V1
冻结。若未来重新纳入，必须在查看 V1 真实结果之前新开协议版本并完成其修订中列出的
环境、输入字段、许可、标签隔离和代码哈希门。

自动检查不是独立同行评审。若只有同一路径评分，论文必须使用
`process-sealed retrospective holdout evaluation`；只有可选的非队员外部保管方实际执行
一次性评分时，才可使用 `custodian-scored external confirmation`。
