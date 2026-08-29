# A74R5 修改清单（审稿响应编辑版）

日期：2026-08-28。性质：**纯编辑修订**——不改变任何冻结实验数字、阈值、角色或结论；
所有新增数字均逐字取自 A74R4 已有正文或其补充材料（S1/S2.2/S9），全文 429 个数值
token 在 FULL_A74R5 与 SUBMISSION_A74R5 之间逐一核对一致。

## 生成文件

| 文件 | 说明 |
|---|---|
| `LIFETWIN_JES_FULL_MANUSCRIPT_A74R5_20260828.md` | 冻结源稿副本（保留 EVIDENCE:C01–C23 标记与内部状态节） |
| `LIFETWIN_JES_SUBMISSION_A74R5_20260828.md` | 提交稿（渲染 PDF 的源） |
| `LIFETWIN_JES_SUPPLEMENT_A74R5_20260828.md` / `LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R5_20260828.md` | 补充材料副本（仅更新伴侣文件名） |
| `LIFETWIN_JES_TITLE_PAGE_AND_DECLARATIONS_A74R5_20260828.md` | 标题页（通讯作者已指定） |
| `LIFETWIN_JES_COVER_LETTER_A74R5_20260828.md` | Cover letter（通讯作者 + 术语简化） |
| `LIFETWIN_JES_HIGHLIGHTS_A74R5_20260828.md` | Highlights 原样副本 |
| `output/pdf_a74r5/LIFETWIN_JES_A74R5_20260828.pdf` | 渲染 PDF（14 页，未触碰 `output/pdf` 下 A74R4 产物） |
| `tmp/a74r5_revision/apply_a74r5_edits.py` | 73 处替换的确定性编辑脚本（每处带唯一性断言） |
| `tmp/a74r5_revision/render_a74r5_pdf.py` | 复刻 A74R4 渲染管线（pandoc→tex 后处理→xelatex×2） |

## 已落地的审稿修改

**P0 形式项**
1. 通讯作者：指定 Yicheng Zhang（正文、标题页、cover letter；邮箱留待投稿系统填写）。
2. 引用格式：author-year 全部转为 JES 顺序编号 [1]–[15]，参考文献改手写 Elsevier 编号格式，YAML 移除 citeproc 依赖。
3. 数据集引用：MATR A123 → FastCharge 队列 [1,4]；Michigan → BatteryLife 基准 [4]（§2.2 与 Data availability）；其余各源按 S11 边界声明。
4. 阈值/入组规则：§2.3 增加结构性定义句（源冻结阈值 + 源声明参考容量 + 源自身坐标），数值仍指向冻结 endpoint 记录（数值未在可达冻结文件中找到，见遗留项）。
5. 机器码 `no_clear_general_holdout_value_add_over_direct_pos5`：摘要改为平实英文结论，正文只在 3.3 保留平实转述，机器码全文仅存结论一处。
6. 图注重复 "Figure 1: Figure 1." 全部修复（4 张图）。
7. 页眉：去掉内部版本号 A74R4，改为 Journal of Energy Storage + 短标题。
8. "D-drive usage boundary" → "Supplementary Section S11"。
9. 内部代号：§2.1 加图例句；Code availability 给 A64–A74 逐个角色（角色描述取自补充材料 S1）。

**P2 科学表达项**
10. 摘要合并为单段，补"四个开发族 + 两序列程序对照"上下文。
11. §2.5 "primary/pooled" 双名一物改为一句显式说明。
12. §2.7 增加"内部封存 ≠ 第三方盲测，前瞻需公开可验证承诺"的限定句。
13. §2.8 增加"不做参数显著性检验、按描述性解读 + 条件区间"的定位句。
14. §3.3 A74 结论改为平实英文（机器码移除）。
15. §3.5 Tongji 补充 unselective 指标（accuracy 0.2987 / AUC 0.1873，取自 S9）与 orientation audit 描述，说明失败非选择性评分所致。
16. §4.1 新增"通过的 holdout 对可识别性机制最不具信息量"的不对称性段（ISU 中位区间宽 118、181/189 延迟入组，Michigan 窄区间但在置信门失败——全部来自表 1/S2.2 既有数字）。
17. §4.3 新增 interval-censoring 定位段，新增参考文献 [13] Turnbull 1976、[14] Harrell et al. 1996、[15] Gönen & Heller 2005。
18. §4.5 Limitations 补"内部记录作证 + 仅两个 in-house 基线、无同 estimand 文献复跑"边界。
19. §5 结论后新增五步实验室 release protocol 清单（纯包装既有三道门，无新主张）。
20. 表 2 注补"差值由未舍入值计算"。
21. Cover letter 术语简化（"consumed failed process-sealed internal holdout" → "failed internal holdout that was permanently retired"）。

## 未动的内容（刻意保留）

- 所有表格数值、margin 网格、bootstrap 区间、Tongji/RWTH 记录：与 A74R4 完全一致。
- 图 1–4 的 PNG 资产本身（仅图注文字修改）；Fig 1/图 4 重设计见遗留项。
- Highlights、关键词、作者贡献、AI 声明、利益冲突、资助声明。

## 遗留事项（需要团队/数据侧完成）

1. **通讯作者邮箱**：正文/标题页/cover letter 均为占位句，投稿前必须填真实邮箱。
2. **各源阈值数值**：主文与补充材料都只有结构性描述；需从冻结 endpoint-qualification 记录把每个源的阈值与入组规则数值补进补充材料（我在可达文件中只找到 V1 契约的 `l80_threshold=0.8`，不能确认适用于当前 A 系各源，故未写入）。
3. **McNemar / DeLong 检验**：逐 pair 预测明细不在仓库（只有聚合 CSV），无法本地计算；若取回 sealed payload，可在 RWTH 603 对上补配对正确性 McNemar 与 DeLong AUC 检验，并可给 Table 2 各源补 cell-bootstrap 区间。
4. **同 estimand 文献基线**（审稿 Major M1）：至少把 Severson/Attia 式早期特征在相同 pair 协议下跑一个基线；这需要新实验，未实施。
5. **Michigan 全灭机理分析**（M7）：需要 |p−0.5| 分布图；需要逐 pair 数据。
6. **Tongji post-hoc 诊断图**（M4）：truth 已开，可做明确标注 post-hoc 的 score–真值散点/分层分析；需要逐 pair 数据。
7. **图 1/图 4 重设计**（信息密度低）：需要改生成脚本后用冻结数据重渲染。
8. **缩写展开**：BEEP、CU/CUv2、ISU 全称需作者确认后补入；OOF、AFT 已在文中以全称或上下文出现，建议复核。
9. 参考文献 [13][14]（Turnbull、Harrell）未附 DOI（老文献，纸质卷期页码为准）；如需 DOI 请人工核对后补。

## 复现渲染

```
"C:/Users/76827/AppData/Local/Programs/Python/Python312/python.exe" tmp/a74r5_revision/render_a74r5_pdf.py
```

依赖：pandoc 3.10.2、MiKTeX xelatex。产物写入 `output/pdf_a74r5/`（新目录，未覆盖 A74R4）。

---

# 追加记录（2026-08-29）

## AI 痕迹审查与去痕（claude-scholar/writing-anti-ai 方法）

- 审计（20 类模式表）：前测 em-dash 7（1.20/千词）、"—not" 2、ai_vocab 2（均为不可改的固定名）、filler/copula/-ing/hedging 全 0、burstiness 0.645。
- 改写：5 处编辑（FULL+SUBMISSION 同步），em-dash 7→0、"—not"→0。
- 后测五维评分（技能 50 分制）：Directness 9 / Rhythm 8 / Trust 9 / Authenticity 8 / Density 8 = **42/50**（"Good"档）。
- 声明：该技能是模式清单法，不是统计 AI 检测器；本环境 49 个技能中无任何真实 AI 检测率引擎。

## 重复率筛查

- 内部复用（8-gram containment）：vs 自身补充材料 0.4%；vs 上一版 A74R4 73.6%（同一论文相邻修订，正常）；vs A72R2/audit V0 ≤1.3%；vs V1/V2/V3 = 0。无跨稿件自我抄袭。
- 外部逐字（≥7 连续词，反向筛查法）：7 篇可访问文献全部 NO-OVERLAP（Severson、Attia、BatteryML、SelectiveNet、BatLiNet、Discovery Learning、Liu 2026）；8 篇因出版社反爬未抓取（MDPI/ACM 403、Elsevier×2、Springer、Wiley/OUP×3），但稿件无任何引自它们的文字。
- 声明：这是逐字重叠筛查，不是 iThenticate/Turnitin 全库相似度报告。

## 新窗口审稿循环（两轮）

- Round 1（全新上下文子代理，未接触我方历史意见）：**Major revision**，9 Major（2 个真 bug：M8 coverage 定义矛盾、M9 "603 accurately ordered" 错误陈述）+ 16 Minor。→ A74R6 修复（82 处编辑）。
- Round 2（另一个全新子代理）：**Minor revision**，4 Major（全部 [editorial]）+ 16 Minor（1 个真 bug：min5 "603 intervals" 应为 48）。→ A74R7 修复（20 处编辑）。
- 归档：`review_rounds/ROUND1_REPORT.md`、`ROUND1_RESPONSE.md`、`ROUND2_REPORT.md`、`ROUND2_RESPONSE.md`。
- 当前版本：**A74R7**（`output/pdf_a74r7/LIFETWIN_JES_A74R7_20260828.pdf`，14 页）。
- 循环按停止规则暂停：剩余项全部为作者事项（邮箱、数据集溯源、冻结参数抄录、公开存档、改图），无新实验。
