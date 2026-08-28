# LifeTwin 20 周阶段学习报告｜生成与校验记录

校验日期：2026-08-23  
目标文件：`LifeTwin_20周科研项目阶段学习报告_20260823.docx`

## 1. 文件指纹

| 对象 | 字节数/行数 | SHA-256 |
|---|---:|---|
| 最终 DOCX | 64,171 bytes | `1BD72CF468F9386C7A2CF87F5DE269C1AD4B9ACEFBEB70D008E2372447BF08A7` |
| Markdown 正文 | 84,518 bytes / 1,495 lines | `897FF7B94C46433B3B186A5FC1E011598916051D8DD7D66F3BE2FF5497DE8120` |
| OpenXML 生成器 `Program.cs` | — | `7F8551853CEC275FEBD1E1647A0A990BA461391A9B0D2E8D3939125EF6611554` |

## 2. 结构校验

- Microsoft OpenXML SDK 校验：**0 errors**。
- docx-toolkit business validation：`isValid=true`、0 errors、4 warnings。
- 4 个 warning 分别指向标准的 `styles`、`settings`、`fontTable` 和 `numbering` 文档关系。它们的目标部件均存在；工具把这类由包级机制消费、正文中不以 `r:id` 直接引用的关系误报为 orphan。对应 `header` 与 `footer` 关系被正常识别。
- 文档含 2 个 sections、1 个 header、1 个 footer。
- 171 个标题：Heading1 8 个、Heading2 53 个、Heading3 110 个。
- 12 张表；全部为 fixed layout，表格网格总宽均为 8,958 DXA。
- 正文最后一个 OpenXML 子元素为 `sectPr`，符合 Word 文档节属性顺序。
- 正文 XML 中未残留 Markdown 粗体标记 `**`。

## 3. 关键内容门

最终 DOCX 已检出以下关键内容：

- 报告版本 `V1.3`；
- V6 的 `post-result amendment` 定性；
- V7/V8 的 `mechanical pre-metric fixes` 定性；
- `risk_score_tie_count=82`；
- `right_censored_rows_point_scored=false`；
- 第 16 周决策稳定性补充分析的 700/700 个比较单元均为单一联合风险值、700/700 个风险排序相关均不可估计，以及“接受集不变不等于方法可靠”的解释；
- 第 14–15 周旧配置停在 Tongji 输入门前，以及第 16–20 周继续自主推进；
- Journal of Energy Storage 首选、Energy and AI 备选；
- 新协议至少 5 个 source families、p100 主要/p50 次要、可识别性门和删失感知评价。

## 4. 构建与工具说明

- `.NET 8 / OpenXML SDK 3.5.1` 构建成功，0 compile errors。
- 构建时出现 `NU1900`：当前网络无法访问 NuGet 漏洞索引；这不影响已还原依赖下的本地编译和文档生成，但不等于完成了在线依赖漏洞审计。
- docx-toolkit 自带 XSD 的 `wml-subset.xsd` 存在无 `schemaLocation` 的 relationship namespace import，直接 XSD gate 会在工具资产层失败；因此结构有效性采用官方 OpenXML SDK 结果作为主门。

## 5. 视觉校验边界

- `docx_preview.sh` 在本机缺少 Pandoc 时退回原始 XML 预览；已核对文档开头、目录结构和结尾内容存在。
- Microsoft Word COM 自动化在当前桌面会话中返回 `0x80070520`，Computer Use 也未获准控制 Word，因此本轮没有形成逐页截图或人工页面级视觉 QA。
- 结构校验、固定表格宽度和内容校验均通过，但正式提交前仍建议用户在 Word 中打开一次，更新目录域并快速检查分页、孤行和字体替换。

## 6. 结论

该 DOCX 已通过可自动执行的生成、OpenXML、业务结构和关键内容门，可作为当前正式阶段学习报告交付。唯一未完成的是 Word GUI 中的逐页视觉复核，不影响文件结构有效性，但属于提交前建议动作。
