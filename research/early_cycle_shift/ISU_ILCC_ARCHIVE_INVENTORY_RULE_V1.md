# ISU-ILCC 归档身份与补充文件规则 V1

日期：2026-08-23（中国标准时间）  
状态：**V0 结构门失败后、任何成员 payload 读取前冻结。**

## V0 为什么失败

[`ISU_ILCC_RAW_ARCHIVE_INVENTORY_V0.json`](ISU_ILCC_RAW_ARCHIVE_INVENTORY_V0.json)
只读中央目录后发现：Cycling 包是 251 个 JSON；RPT 包是 251 个 JSON 加 1 个 `.m`
文件。V0 把所有非目录成员都计入身份集合，因此按设计返回 Fail。V0 文件 SHA-256 为
`0836bbb5d1d45486dadc761630ad4d75d7388dbf8430b456478f025a3771ade7`，保留且不覆盖。

## V1 冻结规则

- 只有 `.json` basename 才定义物理电芯身份；每包必须恰好 251 个；
- 两包 JSON 身份集合必须完全相同，并分别精确匹配官方 `Valid_cells.csv` 承诺；
- 允许最多 1 个 `.m` 补充成员，单个及总未压缩大小都不得超过 1 MiB；
- 补充成员不贡献物理身份，名称不导出，payload 不打开、不解压、不执行；
- 其他扩展、重复身份/路径、加密、符号链接或不安全路径均 Fail；
- 第3–4周最低 25 事件门、ISU p50/p100、Q_ref 与 L80 规则均未改变。

机器规则：[`ISU_ILCC_ARCHIVE_INVENTORY_RULE_V1.json`](ISU_ILCC_ARCHIVE_INVENTORY_RULE_V1.json)，
文件 SHA-256 为
`dbdd932798f4febce54a12560454ce16c2ef3db193d35b923c07728f3e3bb95b`。

该修订只处理中央目录中的“数据成员与补充代码”分类，不使用容量、L80 或随访结果，
也不建立资格或训练授权。
