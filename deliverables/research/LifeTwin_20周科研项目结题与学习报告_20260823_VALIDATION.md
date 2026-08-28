# LifeTwin 20 周科研项目结题与学习报告｜DOCX 验证记录

日期：2026-08-23  
源 Markdown：`research/early_cycle_shift/LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md`  
交付 DOCX：`deliverables/research/LifeTwin_20周科研项目结题与学习报告_20260823.docx`

## 1. 文件指纹

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| 结题学习报告 Markdown | 92,119 | `25B2F058F4334470430F4EE02D216E70EBD1D967253866CF70EA09A6833DC8AC` |
| 正式 DOCX | 68,523 | `1AF4F8EC8EA58AF5B19964C4D6448A58BB09B4B3265AB2FE21AD6DFE38BCC762` |
| DOCX 生成器 `Program.cs` | 58,890 | `FA091311FBA3B0DED83DD1EA4B15A5BDF4DF52F7350ADA781C1EBA7C67CCCFFC` |
| 直接竞品矩阵 | 12,654 | `6B64F7DE47D04B5E7119A39DE72BEC22BE2045A15E251EF0E9B5EE1E74B077B1` |
| Q1 就绪度报告 | 17,596 | `A35F61D5EF4117BEEE35A7CD7D186FFEF7D42F2D9BFD26914C178A41734BF316` |

## 2. 生成与 OpenXML 结构门

- `.NET 8` Release 构建：成功，0 compile errors；NuGet 在线漏洞源在受限网络下不可用，
  产生 `NU1900` 警告，不影响已锁定包的本地编译；
- 生成模式：`--final`，使用结题版封面、元数据、页眉和页脚；
- Microsoft OpenXML SDK Office 2013 验证：**0 errors**；
- 正文最后使用节属性，含封面节和正文节；
- DOCX 包可读取，主文档、样式、编号、字体、页眉和页脚部件均存在。

## 3. docx-toolkit 业务与结构分析

业务规则验证：`isValid=true`，0 errors，4 warnings。

4 条 warning 对应 `styles.xml`、`settings.xml`、`fontTable.xml` 和 `numbering.xml`。这些部件
按 OpenXML 规范通过 relationship type 连接，不要求在 `document.xml` 中出现 `r:id`；
工具的通用“孤立关系”检查把它们标成 warning。页眉和页脚的 `r:id` 均已在正文节属性中
引用，因此不是缺失部件或损坏文档。OpenXML SDK 的 0-error 结果作为主结构门。

结构摘要：

- sections = 2；
- headings = 179；
- tables = 12；
- paragraphs = 1,414；
- headers = 1；
- footers = 1；
- images = 0；
- runs = 1,700，merge-runs 试探后仍为 1,700，没有可机械合并的相邻同格式 run。

## 4. 内容门

DOCX 主文档中已核对存在：

- `20 周科研项目结题与学习总报告`；
- `第 1–20 周`；
- `阶段研究结题`；
- `尚未达到低风险 JCR Q1`；
- `Tongji 未打开`；
- 直接竞品矩阵文件名和 Q1 就绪度报告的引用。

源 Markdown 共 1,103 行、约 4,999 个空格分词单元、44,531 个字符（PowerShell 文本统计
口径）；含完整第 1–20 周说明、方法词典、代码地图、练习、自测和参考答案。

## 5. XSD 工具边界

docx-toolkit 自带的 `wml-subset.xsd` 在验证含正常 `r:id` 的 Word 主文档时抛出：

```text
The ... relationships:id attribute is not declared.
```

这是该 subset schema 没有声明 Office relationship 属性的工具资产边界，不是本 DOCX 的
OpenXML 错误。为避免把验证器缺口误写成文档失败，本文件记录原错误，并以官方 OpenXML
SDK 0-error 和 docx-toolkit 业务规则 `isValid=true` 为结构结论。

## 6. 视觉 QA 边界

- Microsoft Word COM 在当前非交互登录会话返回 `0x80070520`，无法导出 PDF；
- Computer Use 安全规则不允许在同一轮次与直接 PowerShell/COM UI 自动化混用，因此没有
  继续以另一套 Windows UI 自动化打开 Word；
- 本轮未形成逐页截图式视觉 QA，不能声称已经人工检查每一页的字体替换、分页和孤行；
- 生成器采用固定 A4 页边距、标题样式、三线/横线表格宽度、keep-next 和页眉页脚，结构
  与上一阶段报告相同；机器结构与关键内容门均通过。

正式投稿或打印前，作者仍应在自己的 Word 桌面会话打开一次，更新目录域并快速检查分页。
这项 GUI 抽检不改变任何科学结果或 DOCX 结构有效性。

## 7. 最终判定

**通过可自动执行的生成、OpenXML、业务结构、关键内容和指纹门，可作为第 20 周正式结题/
学习报告交付。**

该判定只证明文档文件有效、内容可追踪；不提高模型精度、来源独立性、JCR Q1 就绪度或
Tongji 证据等级。
