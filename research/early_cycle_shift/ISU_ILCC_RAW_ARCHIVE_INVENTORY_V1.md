# ISU-ILCC v2 原始归档中央目录清单 V1

状态：**身份门通过；成员 payload 在本阶段保持关闭**

## 结果

- Cycling 与 RPT 各有 251 个 JSON 身份，两个规范化 basename 集合完全一致；
- 两个集合都与成员读取前冻结的官方 251-ID 承诺完全一致；
- 没有重复身份、重复路径、加密成员、符号链接或不安全扩展；
- Cycling 总解压字节为 66,334,788,215，最大成员为 1,125,136,975 bytes；
- RPT 总解压字节为 7,126,883,327，最大成员为 118,703,961 bytes；
- RPT 另含一个 238-byte `.m` 补充文件。V1 规则允许最多一个、至多 1 MiB 的 `.m`，
  但从不打开或执行它。

V0 清单把所有文件都错误地当成身份，因此在发现 `.m` 后按设计失败。该失败保留在
[`ISU_ILCC_RAW_ARCHIVE_INVENTORY_V0.json`](ISU_ILCC_RAW_ARCHIVE_INVENTORY_V0.json)。
在任何成员 payload 打开前，V1 只修订“JSON basename 才定义身份”的结构规则，未改
数据、资格门、Q_ref 或 L80 定义。修订记录见
[`ISU_ILCC_ARCHIVE_INVENTORY_RULE_V1.md`](ISU_ILCC_ARCHIVE_INVENTORY_RULE_V1.md)。

最终机器清单为
[`ISU_ILCC_RAW_ARCHIVE_INVENTORY_V1.json`](ISU_ILCC_RAW_ARCHIVE_INVENTORY_V1.json)：

- 文件 SHA-256：`7d4ad57923a5099ab5176f16d0c53df4a713bcf405f1764972630c0f8d84352c`
- 内容 SHA-256：`12af412e4597cffe541d1dba554b5e55ddffb04dfbf5877a271d1fe42d7a39c0`

本阶段只读取 ZIP 中央目录，不读取成员 payload、不导出成员名、不执行下载代码，也不
授权训练。

