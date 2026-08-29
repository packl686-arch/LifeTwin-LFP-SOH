# LifeTwin JES 稿件修改日志与待办交接（给 Codex）

日期：2026-08-29
当前版本：**A74R7**（`research/early_cycle_shift/manuscript/LIFETWIN_JES_SUBMISSION_A74R7_20260828.md`，渲染 PDF：`output/pdf_a74r7/LIFETWIN_JES_A74R7_20260828.pdf`，14 页）
投稿目标：Journal of Energy Storage（Elsevier，编号制引用）
两轮独立新窗口审稿结果：Round 1 = Major revision → 修订后 Round 2 = **Minor revision**。
本文档汇总全部轮次修改日志 + 需要补齐的内容清单，供 Codex 接手。

---

## 0. 文件地图（接手前先读）

| 路径 | 内容 |
|---|---|
| `research/early_cycle_shift/manuscript/LIFETWIN_JES_FULL_MANUSCRIPT_A74R7_20260828.md` | 冻结源稿（含 `<!-- EVIDENCE:C01–C23 -->` 标记与内部状态节，**不要删标记**） |
| `research/early_cycle_shift/manuscript/LIFETWIN_JES_SUBMISSION_A74R7_20260828.md` | 提交稿 = PDF 渲染源（FULL 去内部内容后的版本） |
| `research/early_cycle_shift/manuscript/LIFETWIN_JES_SUPPLEMENT{,_SUBMISSION}_A74R7_20260828.md` | 补充材料（内部版/提交版），S1–S11 + Table S1(角色)/S2(margin)/S3(difficulty) |
| `research/early_cycle_shift/manuscript/LIFETWIN_JES_TITLE_PAGE_AND_DECLARATIONS_A74R7_20260828.md` 等 | 标题页 / cover letter / highlights（同名 R7） |
| `research/early_cycle_shift/manuscript/review_rounds/` | ROUND1_REPORT/RESPONSE、ROUND2_REPORT/RESPONSE（审稿循环档案） |
| `research/early_cycle_shift/manuscript/LIFETWIN_JES_A74R5_REVISION_CHANGELOG_20260828.md` | R4→R5 详细 changelog（含 AI 痕迹与查重记录） |
| `research/early_cycle_shift/manuscript/a74r2_assets/` | 图 1–4（png/pdf/svg）+ Table S2/S3 的 CSV |
| `research/early_cycle_shift/reproducibility/` | 冻结结果索引（**很多 A 系 run 的 JSON 不在仓库内，只有名字被引用**） |
| `tmp/a74r5_revision/` | 全部编辑/渲染/审计脚本（apply_*.py、render_*.py、anti_ai_audit.py、internal_overlap.py） |
| `output/pdf_a74r5|a74r6|a74r7/` | 各版 PDF（旧版不要动） |

渲染命令（改 STEM 后复用）：
`"C:/Users/76827/AppData/Local/Programs/Python/Python312/python.exe" tmp/a74r5_revision/render_a74r7_pdf.py`
（pandoc 3.10.2 → tex 后处理 → xelatex ×2；页眉在脚本内 HDR_TEXT。）

## 1. 铁律（Codex 必须遵守）

1. **冻结数字不可改**：论文中所有已发表数值（各表、margin 网格、bootstrap 区间、Tongji/RWTH 记录）来自 A 系冻结结果，只能原样引用，不得重算、不得"修正"。
2. **新增数字必须有出处**：或逐字取自冻结记录（在响应中注明文件路径），或是对已发表数字的算术（如 575=0.9536×603、coverage=issued/identifiable）。找不到冻结记录的数值宁可留待办，**不得编造**。
3. **不得编造引用**：数据集原始论文、DOI、邮箱等未知项一律标注"待作者确认"，不得凭印象补。
4. **不覆盖旧输出**：新版本用新文件名（下一个版本号 A74R8 + 当日日期）；渲染输出用新目录。
5. **不 commit/push**，除非用户明确要求。
6. FULL 与 SUBMISSION 两个文件的正文编辑必须**同步应用**（用带唯一性断言的替换脚本，参考 `tmp/a74r5_revision/apply_round1_fixes.py` 的写法）。
7. 编辑完成后：重渲染 PDF → 用 pdftotext + 脚本核验数字流（参考 changelog 中的验证做法）→ 更新 changelog。

---

## 2. 修改日志（按轮次）

### 2.1 R4 → R5（2026-08-28，73 处编辑，审稿意见驱动的编辑修订）

形式项：
- 通讯作者指定为 Yicheng Zhang（邮箱为占位句，见待办 #1）。
- 引用从 author-year 全部转为 Elsevier 顺序编号 [1]–[15]；参考文献手写编号格式；YAML 移除 citeproc（bibliography/link-citations）。
- 数据集引用补入：MATR A123 → 公开 FastCharge 队列 [1,4]；Michigan → BatteryLife 基准 [4]（§2.2 与 Data availability）。
- 摘要：合并为单段、删机器码字符串 `no_clear_general_holdout_value_add_over_direct_pos5`（全文只保留结论一处）、免责链压缩。
- 图注重复 "Figure 1: Figure 1." ×4 修复；页眉去掉内部版本号 A74R4；"D-drive usage boundary" → Supplementary S11。
- 内部代号：§2.1 加图例句；Code availability 给 A64–A74 逐个角色（取自补充材料 S1）。

科学表达项：
- §2.3 补 endpoint 结构性定义句（源冻结阈值 + 源声明参考容量 + 源自身坐标；数值未写入，见待办 #2）。
- §2.5 "primary/pooled" 双名一物显式说明。
- §2.7 加"内部封存 ≠ 第三方盲测；前瞻使用需公开可验证承诺"限定句。
- §2.8 加"不做参数显著性检验、描述性解读 + 条件区间"定位句。
- §3.5 Tongji 补 unselective 指标（accuracy 0.2987 / AUC 0.1873，取自补充 S9）与 orientation audit 描述。
- §4.1 新增"通过的 holdout 对可识别性机制最退化"不对称性段（ISU 区间中位宽 118、181/189 延迟入组、Michigan 窄区间但在置信门失败——数字均来自表 1/S2.2）。
- §4.3 新增 interval-censoring 谱系定位段；新增文献 [13] Turnbull 1976、[14] Harrell et al. 1996、[15] Gönen & Heller 2005。
- §4.5 Limitations 补"内部记录作证 + 仅两个 in-house 基线、无同 estimand 文献复跑"边界。
- §5 结论后新增五步实验室 release protocol 清单。
- 表 2 注补"差值由未舍入值计算"。
- 配套 R5 副本：supplement（内部+提交版）、标题页、cover letter、highlights。

### 2.2 AI 痕迹审查与去痕（2026-08-29，claude-scholar/writing-anti-ai 方法）

- 审计（技能 20 类模式表，脚本 `tmp/a74r5_revision/anti_ai_audit.py`）：
  前测 em-dash 7（1.20/千词）、"—not" 2、ai_vocab 2（"Highlights" 栏目名与文献 [4] 原标题，不可改）、filler/copula-avoidance/-ing/hedging 全 0、burstiness 0.645。
- 改写 5 处（FULL+SUBMISSION 同步）：破折号 7→0、"—not"→0。保留 9 个 "rather than"（精确科学对比）。
- 后测五维评分（技能 50 分制）：**42/50**（Directness 9 / Rhythm 8 / Trust 9 / Authenticity 8 / Density 8）。
- 边界声明：writing-anti-ai 是模式清单法，不是统计 AI 检测器；本机 49 个技能无真实 AI 率引擎。

### 2.3 重复率筛查（2026-08-29）

- 内部复用（词 8-gram containment，`internal_overlap.py`）：vs 自身补充材料 0.4%；vs 上一版 A74R4 73.6%（同一论文相邻修订，正常）；vs A72R2 稿 1.0%、audit V0 1.3%；vs V1/V2/V3 = 0。无跨稿件自我抄袭。
- 外部逐字（≥7 连续词，反向筛查法）：可访问的 7 篇全部 NO-OVERLAP（Severson、Attia、BatteryML、SelectiveNet、BatLiNet、Discovery Learning、Liu 2026）；8 篇因出版社反爬未抓（MDPI/ACM 403、Elsevier×2、Springer、Wiley/OUP×3）——稿件无任何引自它们的文字。
- 边界声明：这是逐字重叠筛查，不是 iThenticate/Turnitin 全库相似度报告。

### 2.4 Round 1 审稿（全新上下文子代理）→ R5 → R6（82 处编辑）

审稿人推荐 **Major revision**；报告见 `review_rounds/ROUND1_REPORT.md`，逐条回应见 `ROUND1_RESPONSE.md`。修复要点：

- **M8（真 bug）coverage 定义矛盾**：§2.8 定义改为 "issued pairs whose later bounds identify an order, divided by all truth-identifiable committed pairs"；表 2 首列改名 "Issued and identifiable / identifiable" 并新增 Coverage 列（0.726/0.767/0.000/0.432/0.805，由表内已有计数算得）；补充 Table S2a 列名同步 + 表注。
- **M9（真 bug）"603 accurately ordered pairs"**：§4.4 改 "…603 issued, truth-identifiable pairs, of which 95.36% were correctly ordered"；§5 改 "575 of its 603 … (95.36%)"。
- **M4**：§3.2 新增 provenance（Table 2 dev 结果计算自 A65 immutable out-of-fold rows；A66 issued 三族、rejected Michigan；C=0.001 压缩概率解释 Michigan 零签发）——出处：冻结的 A72R2 阶段稿（仓库内）文字。
- **M2**：§2.6 显式两条件（margin + "frozen source-expert support distance"，措辞取自 A72R2 阶段稿）+ support 数值未复现声明。
- **M3**：§2.3 修正"补充材料已 enumerate 数值"的过度声明 → "records retained with the evidence payloads; supplement summarizes outcomes"。
- **M1+M3**：§4.5 Limitations 加"数值阈值/entry rules/gate 判据保留在冻结 protocols，未在稿中复现"。
- **M5**：§4.1 表面化 A65 定性结论（"leave-one-development-out diagnostic … issuance rejected for every held-out family in turn"）。
- **M6**：Data availability 改如实描述；Code availability 加"无公共仓库/DOI，payloads 应编辑要求提供"；S11 加公开获取路线段。
- Minor：摘要 coverage 范围改为 36.3% at 0.40；摘要 primary/pooled 首句点明同一数值；补充材料表重编号（roles=Table S1、margin=Table S2、difficulty=Table S3，正文引用同步）；S8 表拆"原样本估计/bootstrap 中位数"两列（原样本值取自 Table 3）；AI 声明标题改 Elsevier 措辞（正文+标题页）；表 1 两处措辞；OOF/XJTU/CyclePatch 展开；新增 [16] Kalbfleisch & Prentice 2002。

### 2.5 Round 2 审稿（另一个全新子代理）→ R6 → R7（20 处编辑）

审稿人推荐 **Minor revision**；报告见 `ROUND2_REPORT.md`，回应见 `ROUND2_RESPONSE.md`。修复要点：

- **min5（真 bug）**：§3.4 "All 603 RWTH event intervals" → "All 48 … every scored pair was built from width-1 intervals…"。
- **R2-M3**：§3.2 provenance 扩写为 "leave-one-development-out (LODO) diagnostic, in which each family's rows are scored out-of-fold"（依据：冻结 run 名 `A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_A1` + S1 "rejected all four held-out families"）。
- min3：结论机器串加框定语（"the study's machine-readable summary of the result above"）。
- min4：框架名 LifeTwin 前移至 §1 首次贡献段。
- min7：§3.4 补齐置信层 91/373 计数并说明五层划分 749。
- min15：删含义不明的 "approved"；min16：coverage 小数注明。
- R2-M1 部分：§2.5 direct comparator 加"scale 拟合形式与方向约定属冻结规范、未复现"边界句。

---

## 3. 需要补齐的内容（按优先级；Codex 的主要工作清单）

### A. 从冻结记录提取后写入稿件（优先；每项都要先找到记录、注明来源文件路径）

1. **各源 endpoint 阈值数值 + entry 规则**（Round1 M1/M3、M6）→ 目标位置：补充材料新增"逐源参数表"+ 正文 §2.3 指向更新。搜索起点：`research/early_cycle_shift/reproducibility/`（A55/A59/A61/A72 系列 endpoint 文件）、`STUDY_PROTOCOL_V1_DRAFT.md`、`WEEK5_6_CANONICAL_DATA_CONTRACT_V0.md`（V1 契约有 `l80_threshold=0.8`，**必须确认**是否适用于当前 A 系各源，不得直接照抄）。
2. **Holdout gate 判据**（Tongji A63/A64 与 RWTH A71R3/A72R2 的"task gate"精确定义：指标、阈值、冻结时间）（R1-M1）→ 找 A64_TONGJI_*、A72R2_* 记录；找不到则维持现稿的收窄表述，不得编。
3. **Source-expert support distance 数值形式**（A66 selector 记录）（R1-M2）→ 找 `A66_POOLED_CONFIDENCE_SELECTOR_A1_20260828` 相关文件。
4. **family-equal pair weights 精确公式**（如每族权重 = 1/(4×族内 pair 数)？）（R2-min8）→ 找 A67 冻结 spec；确认后补入补充 S3。
5. **AUC/accuracy tie 处理规则**（R2-min10）→ 找 A67/A72R2 评分实现说明。
6. **direct comparator 的 scale 拟合形式与方向约定**（R2-M1）→ 找 A67 spec；这是解释 MATR direct accuracy 0.1973 远低于随机的关键。
7. **A65 LODO 逐族数字**（committed/issued/identifiable 计数与指标，哪怕全拒绝）（R1-M5）→ 找 `A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_A1_20260828` 结果文件；找到后在正文或补充制表（逐字复制，注明出处）。
8. **Michigan |p−0.5| 分布**（分位数或直方图数据）（R2-min9）→ 需要 A65/A72R2 pair-level payload；若不在仓库，在 response/limitation 里维持"需要 pair payload"。
9. **A65 折内构造细节**（折数、分层、group 处理）（R2-M3 后半）。
10. **RWTH "128 later records invalid" 的定义与粒度**（R2-min8）。

### B. 作者确认类（Codex 可以起草问题清单催作者，但不得代答）

11. 通讯作者邮箱 + ORCID（正文/标题页/cover letter 三处占位）。
12. Farasis、ISU（ILCC）、RWTH、Tongji 四个数据族的原始论文/来源引用（**严禁编造 DOI**；确认前在 S11 只写 custody boundary）。
13. MATR 135 颗 vs Severson 队列 124 颗的差异说明（哪些电芯增删、是否 BatteryLife 处理表示）。
14. BEEP、CU/CUv2、MATR 的全称展开（OOF/XJTU/CyclePatch 已展开）。
15. 公开存档：Zenodo/OSF 存代码、frozen protocols、committed predictions、逐对得分 CSV（table_s1/s2 CSV 已在 a74r2_assets）、validators，取得 DOI 后更新 Code availability 与 §2.7。

### C. 图与排版（需要改图脚本，脚本未在仓库中找到；先定位生成器）

16. Fig 4：节点标 UTC 时间戳（2026-08-28T02:39:36Z / 02:53:17Z）与 Tongji 序列日期（2026-08-27，见 S1）。
17. Fig 1 重设计（并入三道门逻辑或 worked example）；Fig 2 数值标签放大；Fig 3 下方空白压缩。
18. 排版：Table 1 列宽（避免大量连字符断行）、Table 2 避免跨页断行、三个展示公式编号、coverage 百分数/小数统一、结论机器串格式。
19. 投稿包：补充材料 .md → PDF（解析引用键、渲染 LaTeX）、CSV 随稿上传。

### D. 小项

20. 补充材料加术语表（process-sealed、consumed、at-risk 正式定义、issuance、evidence run）。
21. 参考文献：[3] 补 ICLR 正式出处标识；[9] 的 DOI 年段（s41586-025-09951-7）与引用年份 2026 核对；[13][14][16] 补 DOI（需逐条核实，不得猜）。
22. x₅−x₁ 与斜率特征共线、第 9 特征恒为 5 的保留理由说明（查冻结 spec 后在 S3 加一句）。

---

## 4. 接手后的标准流程

1. 读 §0 文件地图与 §1 铁律。
2. 按 §3 优先级逐项执行；A 类先在 reproducibility 目录与全仓库搜冻结记录（grep run ID），**找到才写，找不到记录在 changelog 标 pending**。
3. 每完成一批：版本号 +1（A74R8_YYYYMMDD）→ FULL/SUBMISSION 同步编辑（带断言脚本）→ 渲染新 PDF 到新目录 → 数字流核验（除文档化新增外必须与上一版逐 token 一致）→ 更新 changelog。
4. 可选：再开一轮独立新窗口审稿（提示词模板见 `review_rounds/` 内两轮报告的产出结构），对比推荐意见变化。
