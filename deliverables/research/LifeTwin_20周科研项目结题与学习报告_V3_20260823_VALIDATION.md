# LifeTwin 20 周科研项目结题与学习报告 V3｜DOCX 验证记录

日期：2026-08-23  
源 Markdown：`research/early_cycle_shift/LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md`  
交付 DOCX：`deliverables/research/LifeTwin_20周科研项目结题与学习报告_V3_20260823.docx`

## 1. 文件指纹

| 文件 | 字节 | SHA-256 |
|---|---:|---|
| 结题学习报告 Markdown V3 | 98,777 | `3F56F775BE495D7EB6EDBB6D6593E11C59BA0A59BAF7749982E7F5C63D0C51A5` |
| 正式 DOCX V3 | 72,954 | `7A193989C9C936D1753D8FFBAD2FD98A9C8F24DB1B5AD42F2AB6FBF98364E9C4` |
| DOCX 生成器 `Program.cs` | 58,894 | `F76E172539F32F80EF8A73C431E9A1E4E5B85116158294DDD2EA42572EFFD2B9` |
| 英文全文 V3 | 63,719 | `3D1C6DCE319766E9242DF031B3FDB9F035B356C68F7CBF06755BA414D6CA750D` |
| 直接竞品矩阵 | 12,693 | `03511CA6427BA6742D328965F582ADD3AC7A6BF36C9621DD7D3E226FA99C12C7` |
| Q1 就绪度报告 | 18,923 | `84E998C2C2BD8E1241952D67980E546F6EA8101EE223B0A092693F061E7FC04A` |

## 2. 生成与 OpenXML 结构门

- `.NET 8` Release 构建：成功，0 compile errors；
- NuGet 漏洞索引网络请求产生 2 条 `NU1900` warning，不影响已存在依赖的本地编译；
- 生成模式：`--final`，封面版本为 V3.0；旧 DOCX 未覆盖；
- Microsoft OpenXML SDK Office 2013 验证：**0 errors**；
- DOCX 包可读取，主文档、样式、编号、字体、页眉和页脚部件存在。

## 3. docx-toolkit 业务与结构分析

业务规则验证：`isValid=true`、0 errors、4 warnings。四条 warning 仍是 styles、settings、
fontTable 和 numbering 关系没有在 `document.xml` 里以 `r:id` 显式引用的通用检查误报；
OpenXML SDK 0-error 作为主结构门。

结构摘要：

- sections = 2；
- headings = 189；
- tables = 14；
- paragraphs = 1,495；
- headers = 1；
- footers = 1；
- images = 0；
- runs = 1,791。

`merge-runs --dry-run` 报告 1,791→1,791、reduction 0.0%，随后工具在删除自己占用的临时
文件时抛出 `IOException`。文档未被修改；该异常是工具清理边界，不是 DOCX 结构失败。

## 4. 内容门

DOCX 主文档文字节点中已核对存在：

- `20 周科研项目结题与学习总报告`；
- `第 1–20 周`；
- `JCR Q1`、`Tongji` 和 `未打开` 边界词；
- `来源级精度模拟`；
- `阶段产物完成`；
- `H1不可估` 和 `H2不支持`。

源 Markdown 共 1,786 行、49,204 个字符、约 5,315 个空白分词单元。新增第八部分用新手
语言解释“阶段完成≠科学通过”、六图/图注、成员锁定发布合同、来源级 estimand、Student-t
区间和 A1/A2/A3 失败血缘。

## 5. 视觉 QA 边界

- 本轮没有通过 Microsoft Word 桌面会话逐页浏览或导出 PDF；
- 因此不能声称人工检查了每一页的字体替换、分页、孤行和表格跨页；
- 生成器使用固定 A4 页边距、标题样式、表格宽度、keep-next 和页眉页脚；
- 正式打印或提交前，作者仍应在自己的 Word 会话打开文档、更新目录域并快速检查分页。

## 6. 最终判定

**V3 通过可自动执行的生成、OpenXML、业务结构、关键内容和指纹门，可作为第 20 周正式
结题与学习报告交付。**

该判定只证明文档文件有效、内容可追踪；不提高模型精度、来源独立性、JCR Q1 就绪度或
Tongji 证据等级。
