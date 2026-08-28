# 本地外部 LFP 数据资产审计｜2026-08-22

结论：用户声明的数据根目录可访问，但它位于项目工作区之外，项目内没有它的副本或
目录链接。本轮把它作为只读外部数据源；没有复制原始数据、没有写回源目录、没有训练。

## 初始资产截面与后续变化

2026-08-22 初始外部根目录共有 373 个文件、33,169,497,983 bytes；其中 3 个为已有锁文件，370 个
为有效文件。机器可复核的相对路径、字节数和修改时间指纹为
`118444fd303d41ae7aa90558cdb0573cb5d0cc1c34d650c3d061c685bd2cd070`。

2026-08-23 按数据资格计划新增 HUST Mendeley v2 官方原始归档及可续传分片后，根目录为
382 个文件、34,624,145,326 bytes。新增 9 个运输文件共 1,454,647,343 bytes：其中唯一
有效冻结快照是 `HUST_Mendeley_v2_original/our_data.zip`；4 个分片与 4 个响应头文件只作
可恢复运输记录，不是额外数据集或快照。初始 373 文件指纹继续作为历史截面保留，不能
冒充 2026-08-23 的整库指纹。

ISU-ILCC 两个 raw ZIP、四个官方小文档以及 Tongji 的一个官方 API 元数据文件加入后，
当时根目录为 389 个文件、45,762,307,704 bytes；相对上一截面增加 7 个文件和
11,138,162,378 bytes。其中 ISU 六个文件合计 11,138,155,477 bytes，Tongji 元数据为
6,901 bytes。只按“排序后的相对路径、字节数、UTC 修改时间 ticks”生成的 UTF-8 元数据
指纹为 `86ff3eebabfb39c2536dd9573d85595cceea3abbcd13f9a1c21ca1343f680afe`。
这不是全盘内容哈希；前两个截面继续作为历史记录保留。

Tongji 三个官方 cycling ZIP 完成精确运输后，最新根目录为 392 个文件、
47,435,051,045 bytes；相对上一截面增加 3 个文件和 1,672,743,341 bytes。显式固定的
PowerShell/.NET ticks 元数据算法得到指纹
`8859a1b4b28ae543f8bf960dc9684ba8f96298965d1b8a2f079ea8a536015324`；观测时 D 盘可用
38,768,115,712 bytes。该值仍只是路径、大小和修改时间指纹，不是 47 GB 内容哈希，且不
改写先前 373、382、389 文件的历史截面。

与 2026-08-06 的 261 文件冻结清单相比，2026-08-22 初始截面多 112 个文件和
131,025,346 bytes。严格
V1 审计器因此按设计拒绝。差异与 NASA 的表示转换一致：原清单中的 6 个常规电池 ZIP
和 7 个 randomized ZIP 当前不在，而目录中已有 48 个常规解压文件和 77 个 randomized
解压文件。历史 V1 冻结不能冒充当前整库快照；这不等于 LFP 资产已经损坏。

## MATR FastCharge

- 140 个 `*_structure.json`，合计 27,946,112,408 bytes；
- identity-only reader 只读取 `summary` 之前的身份头和尾部版本字段；
- 135 个唯一物理 barcode、5 个额外 segment、0 个身份冲突、0 个解析失败；
- 三个 transport batch 的物理电芯数为 45、43、47，共 70 个规范化 protocol；
- 初始身份/字节冻结阶段 `summary` parser 调用 0 次，结局值物化 0 个。

140 个文件已经逐文件做 SHA-256，只对原始字节流哈希，不做 JSON 语义解析。机器清单为
[`MATR_FASTCHARGE_SNAPSHOT_MANIFEST_V0.json`](MATR_FASTCHARGE_SNAPSHOT_MANIFEST_V0.json)，
其内容哈希为
`7f4c9bd6c65c344aa73b97cd305ac3e24893195adc75e061d84ba0f315f47416`。
上游字节清单保留其冻结时的 unresolved 标记；后续身份归属表已用官方项目页和复现
notebook 关闭该问题：三个 transport batch 均属于 Severson 活动，本地 135 个 barcode
中没有 Attia/CLO 电芯。见
[`MATR_CAMPAIGN_ASSIGNMENT_V0.md`](MATR_CAMPAIGN_ASSIGNMENT_V0.md)。

逐电芯归属表的文件 SHA-256 为
`1ed7e4f245c0cb3b5a719f9d6e5d309f1d7a97afd572ea74b8e20abbfbbeb458`；三批
45/43/47 个物理电芯与 140 个分段文件均守恒。官方项目页同时给出 CC BY 4 数据许可。
论文使用的 124 个分析电芯是 135 个本地候选中排除 11 个后的子集；由于 notebook
序号到 barcode 的连接尚未冻结，本轮没有猜测这 11 个具体条码。

2026-08-23 的后续 guardian 在规则冻结后又执行一次完整字节复核和两次 summary-only
资格读取。p50/p100 均得到 134 个完整且在险、83 个观察 L80、51 个右删失和 1 个前缀
不足；共同观察事件 83，单来源 count gate 通过。`cycles_interpolated` 曲线 JSON 没有
解析或物化，逐电芯 L80/随访没有导出。见
[`MATR_QUALIFICATION_RESULT_V0.md`](MATR_QUALIFICATION_RESULT_V0.md)。

根目录的 5 个 MATR MAT 表示合计 2,124,561,666 bytes，只按数据集级替代表示登记，新增
物理电芯数仍为 0；不得把 140 JSON 与 5 MAT 相加为 145 个电芯。

## SNL LFP

60 个 CSV 文件仍形成 30 对 `cycle_data` / `timeseries` 文件，合计 1,157,422,326 bytes。
初始审计只使用相对文件名、大小和时间戳；当时内容打开 0 次、内容哈希 0 次。元数据清单指纹为
`2fc32f55fae306ec14e5dc9d43d9fb40c6f06ec26f9a7d824f30228009431a61`。

后续资格路径另行冻结了 60 文件精确字节，manifest 内容 SHA-256 为
`bdaefc02f6abbfdfb67889a8649410944efcb70d145d4fe9b7db89608000cdc6`。V0 结构失败保留；
V1 保留原始 `Cycle_Index`、不插补缺号，只合并资格字段完全相同的重复记录。p50/p100
各得到 28 个完整在险、7 个观察 L80、21 个右删失和 2 个前缀不合格，共同事件 7，
低于冻结 25 事件门。V1R1 汇总 SHA-256 为
`ec449b6e8d6bbe5746763974a4750f9a01632f8de2585b22d7cd9f98d0b5236e`；validator 为
`blocked_as_designed` 且 issues 为 0。SNL 因此从 `metadata_only` 更新为
`development_censoring_dominant_not_scoreable`，仍不能训练、调参或评分。

## HUST Mendeley v2 官方原始归档

- `our_data.zip`：1,188,136,932 bytes；MD5
  `96d8b45936ae29b6bb94b79dea987f36`；SHA-256
  `071d24617153693b0d29059568525e620f6af6512acc9d00c98c7adcf15125db`；
- 中央目录：77 个 Pickle 电芯成员；77/77 文件名到外层 ID 匹配；
- p50/p100：各 77 个完整在险、0 个观察 L80、77 个右删失；
- 结果：冻结事件门 Fail，只能保留为无标签/删失开发候选，不能确认或授权训练。

原始归档与 Zenodo 处理包属于同一 HUST campaign，不能增加 source-family 数。详细证据见
[`HUST_MENDELEY_ORIGINAL_SNAPSHOT_AUDIT_V0.md`](HUST_MENDELEY_ORIGINAL_SNAPSHOT_AUDIT_V0.md)
与 [`HUST_MENDELEY_ORIGINAL_QUALIFICATION_RESULT_V0.md`](HUST_MENDELEY_ORIGINAL_QUALIFICATION_RESULT_V0.md)。

## ISU-ILCC Figshare v2（多化学资产）

ISU-ILCC 不是 LFP，而是 NMC/石墨，因此在本文件中单列为多化学备用资产：

- 四个官方小文档合计 660,108 bytes；两个 raw ZIP 合计 11,137,495,369 bytes；
- 两个 ZIP 的官方大小/MD5和本地 SHA-256 均通过，中央目录各有 251 个 JSON 身份；
- Cycling、RPT 和官方 Valid_cells 身份承诺三者完全一致；
- p50 为 251 个完整在险、203 个观察 L80、46 个右删失、2 个结局缺失；
- p100 为 247 个完整在险、203 个观察 L80、40 个右删失、4 个前缀不完整，并有 4 个
  在险对象结局缺失；共同观察 L80 为 203；
- 两次地标均独立重读全快照，个体身份、L80 和随访未导出，训练授权保持 `false`。

该 campaign 通过单来源门，但继续与 UConn 候选共同归入
`UCONN_ISU_ILCC_AGING`，不能增加合格 LFP family 或拆成两家。详见
[`ISU_ILCC_QUALIFICATION_RESULT_V0.md`](ISU_ILCC_QUALIFICATION_RESULT_V0.md)。

## Tongji Zenodo revision 2（多化学资产）

- 三个官方 cycling ZIP 合计 1,672,743,341 bytes，大小、官方 MD5 与本地 SHA-256 均
  通过；
- 中央目录给出 66/55/9 个 CSV 复合身份，合计 130；三个化学分层共同计为一个 campaign
  和一个 `TONGJI_COMMERCIAL_18650` family；
- p50：118 前缀完整、12 前缀不足、100 在险、18 不在险、85 观察 L80、15 右删失；
- p100：117 前缀完整、13 前缀不足、78 在险、39 不在险、63 观察 L80、15 右删失；
- 共同观察 L80 为 63，冻结单来源计数门通过；两个地标均各自复核快照并把 130 个成员
  读至 EOF，只导出汇总。

Tongji 是 NCA/NCM/NCM+NCA，不是 LFP 或确认集；BatteryLife 的 108 个包装器成员不能
另计。详见 [`TONGJI_QUALIFICATION_RESULT_V0.md`](TONGJI_QUALIFICATION_RESULT_V0.md)。

## 当前门状态

本轮关闭的是“外部根目录是否存在”“MATR 家族字节能否冻结”“MATR 身份是否一致”、
“135 个本地电芯属于哪个原始活动”“MATR 原始项目许可”“MATR p50/p100 与观察
L80/删失资格”“SNL 30 对原始文件的字节、身份、结构和双地标资格”，以及 ISU 的
raw 快照、身份、流式读取和双地标资格，以及 Tongji 的三档案快照、130-ID 与流式
双地标资格。
尚未关闭：

1. 可选的论文 124 电芯队列序号到 barcode 连接；
2. 结果前多化学协议修订与 source-family LODO 分区冻结；
3. 过程封存留出与后续 development-label release；
4. UConn 或其他替代确认路径的资格与过程封存；SNL 两条当前路径已经失败；
5. 自动泄漏/环境门与独立的 `TRAIN_AUTHORIZATION`。

因此状态为
`three_development_families_qualified_multi_chemistry_protocol_holdout_and_release_pending`。
MATR、ISU、Tongji 分别构成 3 个合格开发 families，来源数量门已通过；但合格 LFP
family 仍只有 MATR，确认集为 0，多化学协议、过程封存与标签发布尚未冻结，项目训练
授权仍为 `false`。
