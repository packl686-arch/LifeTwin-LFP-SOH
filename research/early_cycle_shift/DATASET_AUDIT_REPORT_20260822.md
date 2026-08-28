# 第 3–4 周循环寿命数据资格审计｜首轮及公开源补充

审计日期：2026-08-22  
资格闭环更新：2026-08-23  
状态：**数据门未通过；模型训练、调参与正式实验 No-Go**  
机器可读登记：[`DATASET_ELIGIBILITY_REGISTRY_V0.csv`](DATASET_ELIGIBILITY_REGISTRY_V0.csv)

## 1. 判定

计划要求至少 3 个合格原始实验来源，其中 1 个可在开发前锁定为过程封存留出；非队员
外部保管确认是可选升级。补充官方公开源
审计后，MATR 已经通过许可、物理身份、固定前缀、地标后在险和真实观察 L80/删失的
单来源资格门；HUST 官方原始与处理快照都已按同一冻结观察事件门失败，当前没有可重开的
HUST 条件路径；SNL 本地原始表示也已按冻结规则完成并因观察事件不足而失败，固定处理
snapshot 又不能证明达到最低确认样本数；UConn 官方精确文件端点仍阻塞；ISU-ILCC v2
与 Tongji revision 2 均已在结果前冻结规则下完成 raw 快照、身份守恒和两次独立双地标
资格读取，单来源门通过。项目因此达到 3 个合格开发 families 的来源数量门，但仍没有
可锁定确认集，且只有 1 个 LFP family；当前转入多化学协议修订而不是训练：

| 原始来源 | 已通过 | 未通过/未完成 | 当前角色 |
|---|---|---|---|
| MATR fast-charge family | 140 文件双哈希、135 物理电芯、三批均归入 Severson、CC BY 4；p50/p100 各 134 在险，83 观察 L80、51 右删失、1 前缀不足，共同事件 83 | 论文 124 子集的 11 个排除条码未连接；项目仍缺另外两家合格独立 family 和过程封存留出 | 已通过单来源资格门；开发 LODO 候选，不能确认或单独授权训练 |
| HUST | 官方 Mendeley v2 原始和 Zenodo 处理快照都已完成完整哈希、77/77 ID、独立 p50/p100 包与固定 Q_ref/L80 汇总 | 两种表示的两地标观察 L80 都是 0，低于冻结 25 例门；不能使用作者 RUL 或 BatteryLife 外推标签补数 | 两个当前权威表示均 Fail；仅无标签/删失开发候选 |
| UConn LFP/Gr | 官方页记录 64 节商业 LithiumWerks APR18650M1B、11 条件、1 Hz、约每 100 循环 RPT、至 80% EOL、CC BY 4.0 | 文件端点 HTTP 403；物理 ID、snapshot/hash、与同 family 活动的重复、p=50/100、真实 L80 与删失尚未审计 | 预留的过程盲确认候选；尚未锁定或合格 |
| ISU-ILCC Figshare v2 | 两个官方 raw ZIP 完成大小、MD5、SHA-256 和 251-ID 精确配对；p50 为 251 在险、203 观察 L80、46 右删失、2 结局缺失；p100 有 247 在险、203 观察 L80、40 右删失、4 结局缺失，另有 4 个前缀不完整；共同观察事件 203；validator issues 为 0 | BatteryLife 240-wrapper 映射未闭合；NMC，不能增加合格 LFP family；与 UConn 共同留出；过程封存与确认路径未关闭 | 已通过单来源资格门；多化学开发 LODO 候选，不能确认或单独授权训练 |
| Tongji Zenodo revision 2 | 三个官方 cycling ZIP 完成大小、MD5、SHA-256 和 66/55/9 共 130-ID 清单；p50 为 118 完整、100 在险、85 观察 L80、15 右删失；p100 为 117 完整、78 在险、63 观察 L80、15 右删失；共同事件 63；validator issues 为 0 | NCA/NCM/NCM+NCA，不增加 LFP family；三个档案必须共同计一个 family；BatteryLife 108-wrapper 映射未闭合；不是确认集 | 已通过单来源资格门；第 3 个多化学开发 LODO family，不能单独授权训练 |
| SNL LFP subset | 本地 60 文件/30 对原始 CSV 已完整哈希、配对和运行 V1R1；p50/p100 各 28 在险，隔离前缀回执通过 | 两个地标都只有 7 个观察 L80、21 个右删失、2 个前缀不合格，低于冻结 25 事件门；处理 snapshot 又只能从文件名证明 18 个 LFP 条目；原始 CSV 只有出版归属政策而无标准 raw license | 原始开发资格与处理确认两条路径均 Fail；删失主导开发输入，不计合格 fold 或确认集 |

所以当前资格计数为：

- `fully_qualified_original_campaigns = 3`（MATR Severson、ISU-ILCC、Tongji）
- `qualified_development_source_families = 3`（MATR、UConn/ISU/ILCC、Tongji）
- `qualified_lfp_source_families = 1`（MATR；ISU 与 Tongji 均非 LFP）
- `conditional_lfp_candidate_families = 1`（UConn 64/108-cell，均与已资格 ISU 共同 family）
- `blocked_lfp_source_families = 2`（HUST、SNL；SNL 原始与处理表示均已关闭当前路径）
- `locked_confirmation_ready = 0`
- `source_count_gate_passed = true`
- `multi_chemistry_protocol_revision_frozen = false`
- `process_sealed_holdout_ready = false`
- `development_label_release_ready = false`
- `algorithm_training_authorized = false`

这不是训练授权。来源数量条件已经关闭，但计划中的多化学协议、family-LODO、过程封存、
development-label release 与独立 `TRAIN_AUTHORIZATION` 尚未关闭。允许继续这些结果前
设计和 prefix-only 适配器；不允许训练、调参或查看正式 LODO/确认结果。

## 2. 已核验的一手事实

### MATR Severson fast-charge

[官方 data.matr 项目页](https://data.matr.io/1/projects/5c48dd2bc625d700019f3204)
把 2017-05-12、2017-06-30 和 2018-04-12 三批数据列在同一个 Severson 寿命预测项目下，
给出论文分析队列总数 124，并声明全部项目数据按 CC BY 4 发布。官方复现仓库的三份
Batch 构建 notebook 与这三个日期一致；`Load Data.ipynb` 记录 Batch1 排除 5 个、
Batch3 排除 6 个。

本地身份白名单执行器随后复核了 140 个 JSON：135 个唯一 barcode、5 个追加 segment、
批次物理电芯 45/43/47。135 个 barcode 全部冻结为
`MATR_SEVERSON_FASTCHARGE_2019`，`MATR_ATTIA_CLO_FASTCHARGE_2020` 本地成员为 0。
逐电芯归属表 SHA-256 为
`1ed7e4f245c0cb3b5a719f9d6e5d309f1d7a97afd572ea74b8e20abbfbbeb458`。本轮
`summary` parser、容量/曲线和逐电芯 cycle-life/L80 物化次数均为 0。

“135 个本地原始候选”与“124 个论文分析电芯”不是两个 campaign。11 个排除对象的
notebook 序号尚未与 barcode 一对一冻结，所以没有猜测其身份；这一步只影响严格复现
论文 124 子集，不把 11 个电芯改写成 Attia/CLO。详见
[`MATR_CAMPAIGN_ASSIGNMENT_V0.md`](MATR_CAMPAIGN_ASSIGNMENT_V0.md)。

在容量访问前又冻结了 1.1 Ah Q_ref、segment 拼接、一基循环序号和首次实测
`capacity<=0.88 Ah` 的 L80 规则。p50/p100 两次独立 guardian 运行均得到：135 个候选、
134 个完整且在险、83 个观察 L80、51 个右删失、1 个前缀不足；共同观察事件为 83。
两个隔离前缀包的完整网格与哈希回执通过，聚合 validator 状态为
`declared_qualified_pending_train_policy_gate`，但所有训练/正式 LODO/确认评分授权字段仍为
`false`。见 [`MATR_QUALIFICATION_RESULT_V0.md`](MATR_QUALIFICATION_RESULT_V0.md)。

### UConn LFP/Gr

[UConn 官方条目](https://digitalcommons.lib.uconn.edu/reil_datasets/1/)记录 64 节商业
LithiumWerks APR18650M1B LFP/石墨电芯、11 种条件、1 Hz 数据、约每 100 循环 RPT、
38 周采集，并说明老化至 80% 剩余容量 EOL；许可证为 CC BY 4.0。这里只读取了公开
页面级元数据，逐电芯文件、曲线和结局读取次数为 0。官方页面列出的文件名和标注大小已
记录为非 snapshot 清单；小文件下载端点返回 HTTP 403，因此 README/参数表内容、精确
字节数、内容哈希和可冻结 manifest 尚未取得。

2026-08-22 22:29（Asia/Shanghai）再次核对两项官方页面，并分别尝试 64-cell 活动的
README、参数、引用、许可及 108-cell 活动的 RPT note、许可共 6 个小文件端点；全部仍
返回 HTTP 403。未请求多 GB 归档、未保留响应文件，也未读取任何个体曲线或结局，故
UConn 仍是 `official_page_listing_only`，不能升级为 snapshot。

同一 UConn REIL 集合中的 108-cell second-life 活动也为商业 LithiumWerks 18650
LFP/石墨，但一生/二生轨迹必须隔离，且与 64-cell 活动的物理电芯、设备和项目血缘未
冻结。两者暂共同归入 `UCONN_ISU_ILCC_AGING`，不能计为两个独立 source families。
完整一手来源核验见
[`PUBLIC_DATA_SOURCE_AUDIT_20260822.md`](PUBLIC_DATA_SOURCE_AUDIT_20260822.md)。

### ISU-ILCC Figshare v2

官方 Figshare v2 API、README、静态处理脚本和单字段身份表已经冻结为小文档快照。7 个官方
文件合计 11,186,085,527 bytes；README v2 与身份表支持 251 个唯一 release ID，API 描述中
“238 个训练 + 12 个测试”的旧句子保留为元数据矛盾，不能据此删除或补造身份。

读取 raw 成员前已冻结 [`ISU_ILCC_QUALIFICATION_RULE_V0.md`](ISU_ILCC_QUALIFICATION_RULE_V0.md)：
p50/p100 使用 Cycling 原始列表的一基位置，缺失不重编号；Q_ref 固定为 0.25 Ah；L80 只认
raw RPT 的 C/5 放电容量首次 `<=0.20 Ah`；RPT 按时间映射到已经完成的最大 Cycling 周期；
禁止插值、外推、单调修复及使用派生 `capacity_fade`/`Q_interpolated` 代替观察 L80。冻结
规则 JSON 的 SHA-256 为
`7810cb6377f5f3970bc69ab74d3d4c89d0dac237502d978a9a8984d6e0b127a8`。

RPT raw ZIP 已按官方 929,406,930-byte 大小和 MD5
`36331bf80f21d00e19a9a45095f542e8` 校验，本地 SHA-256 为
`3d72b176789b07d9547ad6fda4c2531f276a6fd039a36ed407051c1cf9563072`；Cycling raw ZIP
随后也按官方 10,208,088,439-byte 大小和 MD5
`27ac156b31f7c35d4f27a78267c0dd56` 校验，本地 SHA-256 为
`eb58c27fa94bcc7d76a6b8eb8f3330a122bc44dc936fc61f0be5817047313fec`。两包中央目录各有
251 个 JSON 身份，彼此及官方身份承诺完全一致。初始 V0 清单因把一个 238-byte `.m`
补充文件误作身份而失败；在任何 payload 打开前冻结的 V1 仅把身份限定为 JSON basename，
`.m` 从未打开或执行。

在 64 MiB 有界流式探针通过后，p50 与 p100 按冻结计划分别执行独立全量归档读取，每次
打开并读完 251 对成员。p50 得到 251 个完整在险、203 个观察 L80、46 个右删失和 2 个
结局缺失；p100 得到 247 个完整在险、203 个观察 L80、40 个右删失、4 个结局缺失，另有
4 个前缀不完整；
共同观察事件 203。validator 返回 `declared_qualified_pending_train_policy_gate` 且
`issues=[]`。没有导出逐电芯身份、L80、总长度或随访，也没有物化 QV/数值时序、打开
派生标签或训练模型。详见
[`ISU_ILCC_QUALIFICATION_RESULT_V0.md`](ISU_ILCC_QUALIFICATION_RESULT_V0.md)。

### Tongji Zenodo revision 2

三个官方 cycling ZIP 合计 1,672,743,341 bytes，官方 MD5 与本地 SHA-256 均通过；中央
目录按“档案分层 + NFC/casefold basename”固定为 66/55/9 共 130 个复合身份。跨分层有
50 个同名 basename，但结果前规则已规定分层是身份组成部分，三个档案仍共同计为一个
campaign/family，不能拆成三折。

首次数值行访问前冻结的规则以论文名义容量 3.5/3.5/2.5 Ah 为 Q_ref，只解析正整数原始
cycle 与正有限 `Q discharge/mA.h`，同周期取最大值；禁止重编号、补点、插值、外推、单调
修复和 wrapper 标签。p50 与 p100 各自先复核完整快照，再独立读完 130 个 CSV 至 EOF。
p50 得到 118 前缀完整、100 在险、85 观察 L80、15 右删失；p100 得到 117 前缀完整、
78 在险、63 观察 L80、15 右删失；共同观察事件 63。validator 为
`declared_qualified_pending_train_policy_gate`、`issues=[]`，逐电芯身份、容量、L80、随访和
排名均未导出。详见 [`TONGJI_QUALIFICATION_RESULT_V0.md`](TONGJI_QUALIFICATION_RESULT_V0.md)。

### HUST

Mendeley Data v2（DOI `10.17632/nsc7hnsg4s.2`）明确记录 77 个 LFP/graphite、1.1 Ah、
30 °C 电芯，使用不同多阶段放电协议，存档数据集许可证为 CC BY 4.0。该页面足以通过
来源、化学和原始存档使用权初门，但不能替代文件级身份、结构和标签审计。

对 Zenodo 处理快照的 `HUST.zip` 先做远程中央目录审计，随后完成续传与受限 schema
探针：

- 记录文件大小 1,393,245,274 bytes，MD5
  `de6b6d1b0b20616fbb96c72f3231c082`；
- 完整 1,393,245,274-byte 文件已取得，MD5 与 Zenodo 一致，本地 SHA-256 为
  `d6e0be705b3d74bbac2034feb267a0e50ef28c7ae08392ef4c1d847bd633a73c`；
- EOCD 显示 78 个条目，其中 1 个目录、77 个 pkl，77 个唯一 basename；
- 中央目录总长 6,782 bytes；文件名未出现 `life/eol/l80`；
- 快照冻结阶段 pkl 读取为 0；随后 primitive-only 受限探针顺序物化 77 个完整对象，禁止
  global/class/function 与 persistent reference；
- 77/77 内部 ID 匹配、77/77 有 p50/p100 序列位置、所有对象共享一个 schema；
- 探针不检查容量数组元素，不导出逐电芯曲线、循环数、L80 或标签。

容量访问前已冻结 1.1 Ah Q_ref、每周期最大放电容量和第一次实际 `SOH<=0.8` 规则；随后
分别从源快照生成 p=50/p=100 包。两者均有 77 个完整在险前缀，但观察 L80 都是 0，
77 个均按最终记录右删失。因此当前处理快照按预先冻结的 25 观察事件门失败，且不能用
BatteryLife 的外推 life label 补数。完整 Pickle 仍不是确认通道；派生前缀包只能作为未来
获授权后的无标签/删失开发输入。详细机器记录见 `HUST_SNAPSHOT_AUDIT_V0.json`、
`HUST_RESTRICTED_SCHEMA_PROBE_V0.json` 和 `HUST_QUALIFICATION_RESULT_V0.md`。

2026-08-23 又从 Mendeley 官方文件端点取得原始 `our_data.zip`：精确大小
1,188,136,932 bytes，MD5 `96d8b45936ae29b6bb94b79dea987f36`，SHA-256
`071d24617153693b0d29059568525e620f6af6512acc9d00c98c7adcf15125db`。中央目录仍是 77 个
物理 ID。全部 Pickle 先经静态 opcode 扫描，再只用 10 个精确白名单 NumPy/Pandas 全局
重建；77/77 文件名与外层 ID 一致，`dq/rul/data` 周期键对齐且从 1 连续，p50/p100 精确
键均为 77/77。

在读取真实 `dq` 数值前冻结同一 1.1 Ah、首次实测 `SOH<=0.8`、无插值/外推和 25 事件
规则。两次独立源读取仍分别得到 p50/p100 各 77 个在险、0 个观察 L80、77 个右删失；
聚合 validator 为 `blocked_as_designed`、结构问题为 0。这证明失败不是 Zenodo 处理表示
导致的偶然缺失，但不证明电芯没有寿命，只说明在本项目严格的观察 L80 定义下不可评分。
详见 `HUST_MENDELEY_ORIGINAL_SNAPSHOT_AUDIT_V0.md` 与
`HUST_MENDELEY_ORIGINAL_QUALIFICATION_RESULT_V0.md`。

### BatteryLife 处理快照

Zenodo 记录 `10.5281/zenodo.19688272` 的元数据核验结果：

- 记录日期：2026-04-22；
- 许可证：CC BY 4.0；
- 20 个文件，总计 30,871,539,631 bytes；
- `READMEs.zip`：17,166 bytes，MD5
  `f1b28ff26d2cbb1e81455518be9b0e23`；
- 该记录日期早于官方仓库 2026-07 的 v12 公告，文件列表也没有 Farasis，因此不得在
  没有进一步版本证据时把该快照叫作 v12。

BatteryLife 是标准化运输层，不是新的独立实验。其单一许可证和统一格式也不能把同一
原始电芯复制成多个 LODO 数据集。

### SNL 的只读中央目录审计

只下载了处理后的 `SNL.zip`，没有解压或反序列化任何 pkl：

- 压缩包：115,187,861 bytes；
- MD5：`900a5bb283ffb0b3255da618118510b7`，与 Zenodo 元数据一致；
- ZIP 中 61 个非目录 pkl 条目；
- 仅按文件名匹配到 18 个 LFP 条目；
- pkl 内容、容量曲线、循环数、寿命和标签读取次数均为 0。

该 Zenodo SNL.zip（MD5 `900a5bb283ffb0b3255da618118510b7`）曾被固定为唯一
confirmation 候选 snapshot。冻结的确认门要求至少 25 个可评分案例，而当前不读取内容时
只能从文件名确认 18 个 LFP 条目，因此该 snapshot **不能升级为确认集**。这不证明实际
内容一定只有 18 个合格 LFP 电芯，而是说明当前证据不能建立至少 25 个资格。

现有证据还有三个不同计数：BatteryLife v7 表格的 SNL 50、电池包 README 的 52、旧本地
原始资产的 30 个 LFP 文件对；另有公开基准只使用 8 个 SNL LFP。它们可能分别代表论文
筛选后总数、不同处理版本、原始 LFP 子集和可用标签子集。完成权威版本/排除映射前，
不得任选一个数字写成“可用于确认的电芯数”。

本地 BatteryArchive 原始 CSV 随后已按新角色重启为**开发资格**而非确认：冻结 60 文件
SHA-256、30 个物理 ID、统一 header 和只含 `Cycle_Index` 的结构映射后，V0 因要求全程
连续编号永久失败。V1 保留原始循环号、允许缺号但不插补，只合并四个资格字段完全相同
的重复记录；Q_ref、全窗口、L80 和 25 例门均在新的结果访问前冻结。

V1R1 两次独立读取结果均为 30 总数、28 前缀完整且在险、7 个地标后观察 L80、21 个
右删失、2 个因非正全窗口容量而前缀不合格，共同事件 7。直接前缀包为 1,400/2,800 行
完整网格；聚合 validator 返回 `blocked_as_designed`、`issues=[]`。没有读取 timeseries 的
容量/电压/电流/时间，没有插补缺号，也没有导出逐电芯结局。详见
[`SNL_LFP_LOCAL_QUALIFICATION_RESULT_V1.md`](SNL_LFP_LOCAL_QUALIFICATION_RESULT_V1.md)。
因此原始与处理表示同属一个失败的 SNL family；任何新 raw/version 仍须全量重审，不能
沿用现有计数、降低门槛或改回确认角色。

## 3. LODO 血缘规则

以下名称不能作为独立折：BatteryLife、BatteryML、BatLiNet、MIX-100、MIX-20、CellJAR。
它们是聚合、适配或处理入口。LODO 必须追溯到生成轨迹的原始实验活动，并用
`campaign_id`、原始物理 cell ID 和 `source_family_id` 共同去重。

MATR、MIT、TRI、FastCharge、Severson、Attia/CLO 之间存在同源平台和研究家族关系。
本地三批 135 个物理电芯现已全部归入 Severson 活动，而不是三项独立实验；Attia/CLO
是另一项已发表活动，但当前本地 snapshot 没有其成员。登记表仍给两个 campaign 共同
`source_family_id=MATR_A123_FASTCHARGE`，若以后取得 Attia 数据必须共同留出；不能把
family ID、transport batch 或平台 alias 假装成独立 LODO 折。

UConn 64-cell、UConn 108-cell second-life 与 ISU-ILCC 当前也保守使用共同
`source_family_id=UCONN_ISU_ILCC_AGING`。这不是断言三者必然共享物理电芯，而是在
官方文件级 crosswalk 尚未闭合时防止把同一机构/研究计划相关活动过早计成独立外部证据。

## 4. 标签资格门

受限资格执行器需要在不向建模过程输出逐电芯结果的前提下，针对每个 campaign 和
`p ∈ {50,100}` 只写出以下汇总：

- 原始物理电芯数；
- 有完整前缀数；
- `SOH(p)>80%` 的地标在险数；
- 真实观察到 `L80>p` 的完整标签数；
- 右删失数与随访截止；
- 异常恢复、缺失和排除数；
- 使用的 Q_ref 与阈值确认规则版本。

不得读取 BatteryLife 的预计算寿命后把其中 2.5% 窗内外推值直接当作本项目真实 L80。

在上述逐电芯资格结局计数返回前，协议已冻结最低主分析门：每个 campaign、每个 p 至少 25 个
地标在险且至少 25 个真实观察 L80 完整案例；p=50/100 主比较至少 25 个共同合格案例；
确认集每个主前缀至少 25 个可评分案例。该门槛保证 80% 接受率下至少 20 个 accepted
predictions；它不是充分功效证明。冻结前团队已经知道公开/文件名层面的 30/18/8 粗计数，
因此这不是“对所有计数完全盲”的门；但当时没有读取逐电芯 L80 或真正资格数。门槛依据
80% 接受率的最小指标分辨率确定，此后不得为保留 SNL 而下调。

汇总 schema 已由 `scripts/validate_early_cycle_qualification.py` 实现 fail-closed 校验，覆盖
三条计数守恒式、p=50/100、共同队列、manifest 一致性和冻结的 25 例门。空模板当前返回
`blocked_no_rows`，所有训练/LODO/评分授权字段均为 `false`。确认前缀的字段、循环上限、
完整网格、文件库存和 SHA-256 另由
`scripts/validate_confirmation_prefix_package.py` 校验；机器通过也只到
`valid_pending_release_policy_gate`。

## 5. 多化学体系备用路线

MATR 是唯一合格 LFP family，HUST 与 SNL 当前路径失败，UConn 精确文件端点阻塞。按总任务
板预先规定的分支，ISU-ILCC 与 Tongji 完成逐源资格后，项目已达到 3 个独立开发 families，
因此选择 `multi-chem revise`，而不是继续声称 LFP 专用路线。正式训练前仍必须：

- 化学体系成为显式域变量；
- 按化学体系报告；
- 增加 leave-one-chemistry-out 压力测试；
- 论文题目和结论不得再写 LFP 专用。

ISU-ILCC 与 Tongji 都已通过逐文件单来源资格门；它们仍不能用“BatteryLife 已处理”代替
原始证据。ISU v2 已关闭 251 个唯一身份、raw 快照、结果前规则和 203 个共同观察 L80；
Tongji 已关闭 130 个分层复合身份、raw 快照、结果前规则和 63 个共同观察 L80。ISU 是
NMC 且与 UConn 共同 family；Tongji 的 NCA/NCM/blend 三档案共同计一个 family。两者均不
增加 LFP 数，也不是确认集。

未启用的备用项保持元数据层：RWTH 是 48 节同批 NMC/carbon 电芯，老化循环只覆盖约
20%–80% SOC，L80 必须来自定期 2 A RPT，而官方 5.07 GB raw 直链当前返回 248-byte HTML；
Stanford formation 是一个约 186-cell NMC532/石墨活动，官方 current/original 包均未下载，
且 CC BY-NC 4.0 权利边界必须保留。当前已满足三-family 数量门，不为凑数继续下载二者；
它们也不增加 LFP family 数。

## 6. 解锁顺序

1. 固定 BatteryLife 处理快照版本及其与原始来源的别名/排除映射。
2. HUST 官方 Mendeley v2 原始与 Zenodo 处理快照的隔离 p50/p100 包和 SOH/L80/删失汇总
   都已完成且观察事件均为 0；不再重复运行、降低门槛或把两种表示计为两个来源。
3. MATR 原始项目 CC BY 4、135 个本地 barcode 的活动归属、分段拼接、Q_ref、异常、观察
   L80 和 p50/p100 direct-prefix reader 均已冻结并通过单来源资格门。
4. UConn 64-cell 活动保留为可选过程封存候选；官方端点恢复后才做 manifest、snapshot、
   family crosswalk 和无标签 p=50/100 资格。108-cell second-life 只作同 family 备用。
5. SNL 处理 snapshot 的确认门与本地原始表示的开发观察事件门均已失败；不再换 wrapper、
   采用缺号插补、导入预计算寿命或把两种表示重复计数。任何新 raw/version 必须重新冻结
   snapshot、role、规则与 prior-exposure。
6. 多化学候选顺序中的 ISU-ILCC 与 Tongji 已完成并通过，3-family 来源数量门关闭；RWTH
   与 Stanford 暂停在元数据层。CALCE 13 和 XJTU 23 的公开总数低于 25，不进入主确认。
7. 冻结多化学协议修订、source-family LODO、过程封存留出与 development-label release；
   Tongji 三个 chemistry 档案和所有 wrapper 不得拆成独立折。
8. 只有上述机器门与环境/泄漏检查通过后，才另行形成 `TRAIN_AUTHORIZATION`；本次来源
   数量门通过不自动授权训练。

## 7. 当前禁止动作

- 不训练任何寿命或拒绝模型；
- 不用目标域标签选择数据版本、EOL 规则、阈值、近邻数或模型；
- 不打开 SNL pkl、Life labels 压缩包或本地 holdout 曲线；
- 不把处理包、子批次或平台副本重复计数；
- 不提交、推送或再分发下载的数据。
