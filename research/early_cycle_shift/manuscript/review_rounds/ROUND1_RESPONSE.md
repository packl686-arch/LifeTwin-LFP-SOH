# Response to Round 1 Review — LIFETWIN_JES_A74R5 → A74R6

日期：2026-08-29。审稿人报告见 `ROUND1_REPORT.md`。修订稿：`LIFETWIN_JES_SUBMISSION_A74R6_20260828.pdf`（14 页）。
所有新增数字要么逐字取自冻结记录（A72R2 阶段稿的 OOF 记载），要么是对已发表数字的算术
（coverage 列、575=0.9536×603、S8 原样本列），未改动任何冻结结果。

## Major comments

| # | 意见 | 处置 | 说明 |
|---|---|---|---|
| M1 | task gate 判据未定义 | **部分采纳（收窄表述）** | gate 判据的冻结记录不在本仓库可达范围内，无法引用原文数值。已做三件事：§2.3 修正"补充材料已列出规则"的过度声明（M3 同源）；§4.5 Limitations 新增"数值 endpoint 阈值、entry rules、holdout gate 判据保留在冻结 run protocols/payloads 中、未在稿件中复现"的透明性声明；§2.7 已有的"internal procedural sealing, not third-party blinding"继续有效。**待作者**：从冻结 protocol 提取 gate 判据原文补入补充材料。 |
| M2 | source-level issuance 规则未定义 | **部分采纳** | §2.6 改写为两条件显式表述：margin 条件 + "pair lies within the frozen source-expert support distance"（措辞取自冻结的 A72R2 阶段稿 §2.3），并注明 support limit 的数值形式保留在 selector 记录中、未在稿中复现。**待作者**：补 selector 记录数值。 |
| M3 | endpoint 阈值数值缺失 | **采纳（修正过度声明+Limitations）** | 同 M1。正文不再声称补充材料"enumerate"了数值。 |
| M4 | Table 2 provenance + Michigan 机制 | **采纳（provenance）/部分（Michigan）** | 在冻结的 A72R2 阶段稿中有明确记载："A66 applied a fixed confidence selector to immutable A65 OOF rows. It issued three families and rejected Michigan"。§3.2 已新增：Table 2 development 结果计算自 A65 的 immutable out-of-fold rows；Michigan 零签发的机制描述为强正则化（C=0.001）压缩概率所致 + selector 未保留任何 Michigan pair。margin 分布图需 pair-level payload，**遗留（needs-data）**。 |
| M5 | 标题 "transferable" 证据不可见 | **部分采纳** | §4.1 新增 A65 定性结果句："A four-source leave-one-development-out diagnostic … under the conservative source gate, issuance was rejected for every held-out family in turn (Supplementary Section S1), so that diagnostic likewise found no positive cross-family transfer."（与补充材料 S1 冻结文字一致）。A65 的逐族数字不在可达记录中，无法制表。标题保留：in-family reversal + Michigan 零签发 + LODO 全拒绝共同构成 transfer 证据；若编辑部认为仍不匹配，作者可接受降级标题（备选："Source-dependent reversals limit early-life battery ranking: …"）。**待作者定夺**。 |
| M6 | data/code 存档与 S11 兑现 | **部分采纳** | 正文 Data availability 改为如实描述（licence/redistribution 边界见 S11；MATR/Michigan 有公开来源；其余家族由本地 custody 记录管理、reasonable request）；Code availability 新增"无公共仓库/DOI，payloads 可应编辑要求提供"。S11 新增公开获取路线段。**待作者**：投稿前建立 Zenodo/figshare 存档 + 补 4 个数据集的正式引用（需确认 Farasis/ISU/RWTH/Tongji 的原始出处，避免编造引用）。 |
| M7 | development UQ + C 敏感性 | **记录（needs-data）** | 需对冻结 payload 重算 cell bootstrap 与替代 C 值的 margin 曲线，pair-level 数据不在仓库。§2.8 已有的"无参数检验、描述性解读"声明与 Fig. 3 注释部分缓解；已在 Limitations 覆盖。 |
| M8 | coverage 定义矛盾 | **采纳（修正定义）** | §2.8 定义改为 "issued pairs whose later bounds identify an order, divided by all truth-identifiable committed pairs"；Table 2 首列改名 "Issued and identifiable / identifiable" 并新增 Coverage 列（0.726/0.767/0.000/0.432/0.805，均由表中已有计数算得）；补充材料 Table S2a 列名同步 + 表注说明；Table 2 注明 Michigan coverage 是真零。 |
| M9 | "603 accurately ordered pairs" 错误 | **采纳（修正）** | §4.4 改为 "…on the 603 issued, truth-identifiable RWTH pairs, of which 95.36% were correctly ordered"；§5 改为 "575 of its 603 issued, truth-identifiable pairs (95.36%) were correctly ordered"。 |

## Minor comments（摘要）

- min1（email）：保留占位，投稿前必填（作者事项）。
- min2：coverage 范围改为 "100% at margin 0.00 to 36.3% at 0.40"；免责声明链压缩。
- min3：补充材料表重编号（roles=Table S1，margin grid=Table S2，difficulty=Table S3），正文三处引用同步；CSV 文件名不变（body 有说明）。
- min4：摘要首句点明 primary/pooled 同一数值。
- min5（Fig 4 时间轴）：**遗留**，需改图脚本重渲染。
- min6（版面留白/字号）：**遗留**，排版阶段处理。
- min7（run 编号密度）：维持现状（§2.1 有图例 + Code availability 有角色表）；如审稿人坚持可在校样再减。
- min8（family-equal weights 公式、direct scale 定义）：**待作者**——需从 A67 冻结 spec 确认精确公式后补入 S3，避免凭猜测写错。
- min9（S8 点估计/中位数混列）：已拆分为两列，原样本值取自 Table 3。
- min10（tie 规则）：**遗留**，需查 A67 评分器实现后补一句。
- min11：OOF、XJTU、CyclePatch 已展开；BEEP/CU/CUv2/MATR 全称需作者确认（**遗留**）。
- min12：新增 [16] Kalbfleisch & Prentice (2002)；[3] 保留 ICLR+arXiv 双标识；其余引用扩充待数据集引用确认后一并处理。
- min13：AI 声明标题改为 Elsevier 规定措辞（正文+标题页）。
- min14：Table 1 两处措辞已改。
- min15：Table 2 新增 Coverage 列（同 M8）。
- min16（running head）：投稿后由排版处理。

## 遗留汇总（needs-data / 作者事项）

1. 通讯作者邮箱；2. endpoint 阈值/entry rule/gate 判据数值（M1/M3）；3. selector support limit 数值（M2）；4. Michigan margin 分布图（M4）；5. A65 逐族数字制表（M5 备选）；6. Zenodo/figshare 存档 + 4 个数据集引用（M6）；7. development cell bootstrap + C 敏感性（M7）；8. Fig 4 时间轴重绘、版面优化（min5/6）；9. family-equal weights 公式与 tie 规则（min8/10）；10. BEEP/CU/CUv2/MATR 全称（min11）。
