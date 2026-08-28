# LifeTwin 科研项目中期报告 R4R1｜验证记录

验证时间：2026-08-24 21:30（Asia/Shanghai）  
内容源：`research/early_cycle_shift/formal_reports/LIFETWIN_FORMAL_MIDTERM_REPORT_RETROSPECTIVE_RECONSTRUCTION_R4_20260824.md`  
DOCX：`deliverables/research/LifeTwin_科研项目中期报告_回顾性重建稿_R4R1_20260824.docx`  
PDF：`deliverables/research/LifeTwin_科研项目中期报告_回顾性重建稿_R4R1_20260824.pdf`

## 1. 文件属性与科学边界

本文件是 **RETROSPECTIVE RECONSTRUCTION / 回顾性重建、非同期提交件**，真实生成日期为
2026-08-24，不倒签，也不声称曾以本稿同期提交。R4R1 是 R4 内容的前向包装修订：移除了
Word 封面中的本机绝对用户路径，改为稳定的仓库标识，并同步更新可见版本号；R4 文件原样
保留为 superseded artifact。

报告中的 V1 数字只属于两来源、complete-case 的历史探索性开发审计。验证时 A34/A1 仍在
按锁定实现自然运行，最近公开匿名进度为 40/181，尚无最终聚合、`COMPLETE` 或科学门结论。
当前校正后模型就绪开发来源为 0、区间内部留出为 0，尚无 V2 删失感知模型、强基线或
一次性留出评分结果，JCR Q1 科学门未达到。文档验证不提高科学证据等级。

## 2. 文件指纹

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| R4 内容源 Markdown | 10,150 | `cc1a292bc16b0b856f2cb279620be1f3aa5cd439c8c07ec02097d74a7bef277b` |
| DOCX R4R1 | 38,282 | `fe85a87ada906fdf37aafea32190dddccc48fa66da3c112fcc2ea2ea41fba6ab` |
| PDF R4R1 | 497,418 | `b7b1a39a2431a9ef5093d97c4f6d08429a3ec5a86a28ba8b42976e977c9decec` |
| DOCX 主生成器 | 72,298 | `d6e05b693e9421b6866ad6be02aa0e139bf42f3a72433b2c9a190234cbf4d7c4` |
| 正式报告定制器 | 10,202 | `536ecf309883b2ddfd7871ca9bed5d60e80f20845dadc4b7fe8ebf6bb7d54fb0` |

这些哈希只证明本地文件身份。

## 3. DOCX 结构与内容验证

- Microsoft OpenXML SDK（Office 2013 规则）：**0 errors**；
- docx-toolkit 业务规则：**PASSED**，0 errors；工具报告 8 个 Word 标准关系未被正文直接引用的
  warning，未发现结构错误；
- 结构：2 sections、182 paragraphs、5 tables，表格尺寸依次为 `6×2`、`8×3`、
  `5×4`、`6×3`、`9×2`；
- 图片与嵌入对象：0，符合中期文字/表格报告设计；
- DOCX 全包扫描：本机绝对路径 `C:\Users`/`C:/Users` 为 0；
- 原始 LaTeX 控制串 `\frac`、`\widehat`、`\ln`、`\sum`、`\operatorname` 为 0；
- `R4R1` 标识已写入封面、正文标题/目录和页眉；未发现 `A33 正在运行`、
  `ready_not_started`、`A34 未开始/待执行` 等旧状态；
- V1 H1 不可估、H2 不支持、名义区间欠覆盖和伪稳定均原样保留；
- 正文含 5 项直接竞品比较和 8 条可解析参考文献；Severson、BatteryLife/CyclePatch、
  BatLiNet 均被纳入差异与公平比较计划，没有把工程门禁包装成科学创新。

## 4. Word/PDF 页面级 QA

- 使用本机 Microsoft Word 2021 更新目录字段并导出 PDF；
- PDF：7 页、A4、PDF 1.7、Tagged PDF；
- PDF 提取文本中本机绝对用户路径、上述原始 LaTeX 控制串和旧状态标签均为 0；
- 使用 Poppler 以 90 dpi 渲染全部 7 页；QA 目录：
  `D:/LFPData/_lifetwin_docqa/formal_reports_20260824/r4r1_qa/midterm/`；
- 已查看 7 页联系表并复核封面、目录、V1 负结果表、协议偏差表、竞品表、参考文献和证据路径；
- 未发现裁切、正文/表格重叠、断表、乱码、不可读字号、空白页或页眉页脚缺失。

## 5. 判定

**R4R1 通过 OpenXML、DOCX 业务结构、内容边界、Word 渲染和 7 页全页视觉 QA。**

它可作为当前正式中期交付底稿，但其时间属性始终是回顾性重建；V1 历史探索结果不能
替代 A34/V2 当前证据。A34 的终态须另行前向记录，不能倒写本验证快照。
