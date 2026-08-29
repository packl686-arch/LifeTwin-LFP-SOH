# Response to Round 2 Review — LIFETWIN_JES_A74R6 → A74R7

日期：2026-08-29。审稿人报告见 `ROUND2_REPORT.md`。修订稿：`output/pdf_a74r7/LIFETWIN_JES_A74R7_20260828.pdf`（14 页）。
本轮可执行的 editorial 修复全部落地；其余为作者事项/需冻结记录或改图脚本，逐条列明。

## Major comments

| # | 意见 | 处置 |
|---|---|---|
| M1 | direct 基线精确定义 + MATR 低于随机未解释 | **部分采纳**：§2.5 新增边界句——scale 的拟合形式与方向约定属于冻结 comparator 规范、随模型载荷保留、未在稿中复现（与全文参数披露策略一致）。精确数学定义与 per-source 方向敏感性需 A67/A65 冻结 payload（不在仓库），**遗留待作者**。MATR 反向成因讨论：需 margin 分布数据支撑，**遗留**。 |
| M2 | 冻结参数披露 + 公开存档 | **记录（作者事项）**：与 Round 1 M1/M3/M6 同源——endpoint 阈值、entry 规则、support 上限、gate 判据需从冻结 protocol 抄录；Zenodo/OSF 存档与 DOI 需作者建立。§2.7 已自我声明"publicly verifiable commitment"为前瞻要求。 |
| M3 | OOF 划分设计未描述 | **采纳**：§3.2 provenance 句扩写为 "the A65 four-source leave-one-development-out (LODO) diagnostic, in which each family's rows are scored out-of-fold"（依据：冻结 run 名 `A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_A1` 及补充材料 S1 "rejected all four held-out families"）。更细的折内构造（分层、group 处理）需 A65 记录，**遗留**。 |
| M4 | 4 个数据族无引用；135 vs 124 | **部分采纳**：S11 已新增公开获取路线段（MATR→[1]，Michigan→[4]）。Farasis/ISU/RWTH/Tongji 的原始出处需作者确认后补引（避免编造引用），135 vs 124 的增删规则需作者说明——**遗留（作者事项）**。 |

## Minor comments（本轮已修复）

- min3（后半）：§5 机器串改为 "The frozen conclusion label remains `…`, the study's machine-readable summary of the result above."
- min4：§1 贡献段改为 "the LifeTwin engineering evaluation framework"，框架名首次出现前移至引言。
- min5（真 bug）：§3.4 "All 603 RWTH event intervals" 改为 "All 48 RWTH event intervals had width one, so every scored pair was built from width-1 intervals…"。
- min7：§3.4 补齐 [0.20,0.30)=91、[0.30,0.50]=373，并说明五层完整划分 749。
- min15：删去含义不明的 "approved"（→"fixed in the study's manuscript skeleton"）。
- min16：Table 2 注明 coverage 以小数表示。

## 遗留（作者事项 / 需冻结记录或改图）

1. 通讯作者邮箱 + ORCID（min1）；2. 冻结参数抄录：endpoint 阈值/entry/gate 判据/support 上限（R2-M2，同 R1-M1/M2/M3）；3. 公开存档 + DOI：代码、committed predictions、逐对得分 CSV（R2-M2）；4. direct comparator 数学定义 + MATR 方向敏感性（R2-M1）；5. Farasis/ISU/RWTH/Tongji 数据集引用 + 135 vs 124 说明（R2-M4）；6. Michigan |p−0.5| 分布量化（min9，需 pair payload）；7. 公式编号（min2，排版阶段）；8. 表格排版/图片重绘（min6/11）；9. 冗余特征（x₅−x₁ 与斜率共线、常数特征）保留理由说明（min10，需查冻结 spec 后补一句）；10. [9] DOI 年段核对、[13][14][16] 补 DOI（min12）；11. 补充材料转 PDF + 解析引用（min13，投稿时处理）；12. 术语表 + at-risk 定义（min14）；13. tie 规则说明（R1-min10）；14. BEEP/CU/CUv2/MATR 全称（R1-min11）。

## 循环状态

Round 1：Major revision → 9 Major 中 6 条闭环/部分闭环（A74R6）。
Round 2：**Minor revision** → 4 Major 均为 editorial，本轮修复 2.5 条，其余为作者事项。
剩余项无一是"新实验"；全部是"把冻结记录中的参数抄出来、把存档建起来、把图重画"。
**按预设停止规则（推荐意见达 minor 且剩余项需作者拍板）暂停循环**，待作者提供上述输入后可再开第 3 轮。
