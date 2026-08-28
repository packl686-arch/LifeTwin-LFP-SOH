# LifeTwin 20 周科研项目结题与学习报告 V4R2｜验证记录

日期：2026-08-24  
源 Markdown：`research/early_cycle_shift/LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md`  
当前文字版 DOCX：`deliverables/research/LifeTwin_20周科研项目结题与学习报告_V4R2_20260824.docx`  
Word 渲染 PDF：`deliverables/research/LifeTwin_20周科研项目结题与学习报告_V4R2_20260824.pdf`

## 1. 版本边界

V4R2 是 **V1 历史阶段教材的边界安全文字版**。封面、首屏、逐页页眉与相关结果表均重复说明：

- A31 后校正的模型就绪开发来源为 0；
- 当前有效区间内部留出为 0；
- 尚无 V2 区间删失模型或强基线真实结果；
- JCR Q1 科学门未达到；
- Tongji 只有历史聚合资格暴露，个体模型输入、真值与评分关闭；它不是外部、盲法或独立外部验证。

因此，本文件可以作为历史学习与阶段结题材料交付，但不能作为 A31 当前性能结果或 JCR Q1
投稿就绪证明。V4R2 尚未嵌入六张核心图，图文整合版仍属于后续正式交付项。

## 2. 文件指纹

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| 源 Markdown | 103,342 | `1CD7BE5495ABE96BDFCADF34859FD9B0B49117562A4B840F16586707B56580B3` |
| DOCX V4R2 | 75,064 | `46A128C433E164DCF58689AC10CFED6E0B5BE6938D40121E9ABE66579E7E2902` |
| PDF V4R2 | 1,369,903 | `5357630D737C3E185C165D26B82A92D0616924484CB43BB710AC4F3CAF874136` |
| DOCX 生成器 `Program.cs` | 59,066 | `BF1DC91F69BFF41063CB64F501596A47AF8936B919F0197A0E590B70CB10E55D` |

源 Markdown 共 1,834 行、51,637 个 PowerShell 字符计数。字符数仅用于版本识别，不是论文
篇幅或科学证据。

## 3. 结构与内容验证

- `.NET 8` Release 生成成功；NuGet 漏洞索引不可达产生 `NU1900` warning，但本地锁定依赖可用；
- Microsoft OpenXML SDK（Office 2013 规则）验证：**0 errors**；
- docx-toolkit 业务验证：**PASSED**，0 errors、4 个已知 relationship 通用 warning；
- 结构分析：2 sections、190 headings、15 tables、1,521 paragraphs、1 header、1 footer、0 images；
- 历史边界回归测试：`tests/test_historical_learning_report_boundaries.py`，**4 passed**；
- PDF 首五页文本抽查命中“模型就绪来源 0”“留出 0”“无 V2 模型”“JCR Q1 未达到”与
  “Tongji 不是外部验证”等边界词。

四个 relationship warning 对应 styles、settings、fontTable 与 numbering 的包关系；这些部件由
OpenXML relationship type 连接，不要求在 `document.xml` 正文出现普通 `r:id` 引用。官方
OpenXML SDK 的 0-error 结果作为主结构门。

## 4. Word/PDF 页面级 QA

- 使用本机 Microsoft Word 后台会话将 DOCX 导出为 PDF；
- PDF：56 页、A4、PDF 1.7；
- 使用 `pdftoppm` 以 80 dpi 渲染全部 56 页，并检查 5 张全页联系表；
- QA 路径：`D:/LFPData/_lifetwin_docx_qa/LifeTwin_Report_V4R2_20260824/`；
- 未发现页面裁切、正文/表格重叠、表格越界、空白页、字体替换导致的乱码或页眉页脚缺失；
- V4 的第 47 页孤立续行与 V4R1 的结语前单句孤页均已通过前向排版修订消除；旧文件保留；
- 第 49 页为短小练习小节后的正常章节边界，属于有内容的稀疏页，不是空白页或丢失内容。

页面 QA 证明当前机器与 Word 渲染环境下可打印、可阅读，不证明其他 Office 版本绝不会发生
字体或分页差异。正式提交前仍应在最终提交机器上打开一次 PDF，而不是只依赖 DOCX 预览。

## 5. 判定

**V4R2 通过生成、OpenXML、业务结构、历史边界、Word 渲染与 56 页页面级 QA，可作为当前
边界安全的 20 周历史结题/学习报告文字版。**

该判定只证明文档有效、边界可见和页面可读；不提高模型精度、来源独立性、留出证据、
JCR Q1 就绪度或 Tongji 证据等级。六图嵌入和 A31 之后的新科学结果需在后续新版本完成，
不得倒写进 V4R2。
