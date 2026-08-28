# LifeTwin 20 周科研项目结题与学习报告 V5R1｜验证记录

日期：2026-08-24  
源 Markdown：`research/early_cycle_shift/LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md`  
DOCX：`deliverables/research/LifeTwin_20周科研项目结题与学习报告_V5R1_20260824.docx`  
Word 渲染 PDF：`deliverables/research/LifeTwin_20周科研项目结题与学习报告_V5R1_20260824.pdf`

## 1. 版本与证据边界

V5R1 是 **V1 历史阶段教材的 A33 边界、六图与公式排版版**。生成时的权威状态是：

- A30/A1 已原子完成，但 181/181 均终止于全序列语义 QC，前缀 0 行、来源增量 0；这是诊断性表示/QC 失败，不是 0 个事件、无退化或模型结果；
- A32/A1 在 `main()` 和归档访问前因入口导入失败，科学门未评价，同一 run ID 不重试；
- A33/A1 已通过新模块入口开始自然运行，报告生成时只有匿名序号进度，没有最终聚合或 `COMPLETE`；
- 校正后模型就绪开发来源为 0，区间内部留出为 0，尚无 V2 区间模型或当前强基线结果；
- JCR Q1 科学门未达到；Tongji 不是外部、盲法或独立外部验证。

正文和六图仍属于 `V1_HISTORICAL_EXPLORATORY`。本文件是学习、阶段结题与证据边界交付物，不是 A33 性能结果或投稿就绪证明。

## 2. 文件指纹

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| 源 Markdown | 103,722 | `af6e2f8b06b60755d9cb17d98f177d2c1b8d1003af568bf471db1c91d092545e` |
| DOCX V5R1 | 1,170,457 | `2fb572601a7585897b2e0d96245ec764d72c813aff030d31c0274a3a60947c37` |
| PDF V5R1 | 2,120,635 | `972abaae11ce39c2ee02c14e98ac9c6bb4339edd9115ff52f4f20f860eb00e4a` |
| DOCX 生成器 `Program.cs` | 72,096 | `e215c9eb20fd1c13a488d137186dc00c5165ac06b16f4c9baada66c962168a14` |

这些哈希只证明本地文件身份，不提高科学证据等级。

## 3. DOCX 结构与内容验证

- `.NET 8` Release 构建成功；NuGet 漏洞索引暂不可达产生 `NU1900` warning，但锁定的本地依赖可用；
- Microsoft OpenXML SDK（Office 2013 规则）：**0 errors**；
- docx-toolkit 业务验证：**PASSED**；
- 结构分析：2 sections、197 headings、15 tables、1,553 paragraphs、1 header、1 footer、6 images；
- OpenXML 包检查：6 个 PNG media part、6 个 `w:drawing`，图片纵横比锁定，替代文本存在；
- `V1_HISTORICAL_EXPLORATORY` 在 XML 中出现 17 次；六图逐页重复历史边界；
- “A31 后 / A31 当前”作为当前状态标签出现 **0 次**；A33 当前边界已写入封面、首屏、页眉和关键表；
- 原始 LaTeX 控制串 `\frac`、`\widehat`、`\sum`、`\ln`、`\operatorname` 在 DOCX XML 中均为 **0**；15 个块公式已转换为 Unicode 数学表达式；
- 6 张核心图均为 V1 历史探索角色，图注没有提升为 A33、留出或外部验证证据。

## 4. Word/PDF 页面级 QA

- 使用本机 Microsoft Word 后台会话导出 PDF；
- PDF：62 页、A4、PDF 1.7；
- PDF 文本复核：上述五类原始 LaTeX 控制串均为 0，“A31 当前”旧标签为 0，六个附图标题和历史边界可提取；
- 使用 Poppler/MiKTeX `pdftoppm` 以 80 dpi 渲染全部 62 页；
- QA 路径：`D:/LFPData/_lifetwin_docx_qa/LifeTwin_Report_V5R1_20260824/`；
- 生成并人工查看 6 张联系表，另以原尺寸抽查公式页、封面/状态页及第 57–62 页六图；
- 未发现裁切、正文/表格重叠、图片越界、空白页、乱码、页眉页脚缺失或未渲染公式命令；
- 第 49 页是练习小节后的有内容稀疏页，沿用前版已解释的章节分页，不是空白页或内容丢失；
- 六图在 A4 正文栏宽下可读，图 1–6 各自独占附录页并带数据源、证据等级和非当前性能限定。

页面 QA 只证明本机 Word/PDF 渲染环境下可打印、可阅读；正式提交前仍应在最终提交机器打开最终 PDF 复核。

## 5. 判定

**V5R1 通过生成、OpenXML、DOCX 业务结构、公式控制串、历史边界、六图嵌入、Word 渲染和 62 页页面级 QA。**

该判定仅证明文档结构有效、版式可读、证据边界可见；不提高模型精度、来源独立性、留出证据或 JCR Q1 就绪度。A33 完成后的科学状态必须另行前向更新，不能倒写本验证记录。
