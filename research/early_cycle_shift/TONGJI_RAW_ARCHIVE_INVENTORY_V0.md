# Tongji v2 原始 cycling ZIP 中央目录清单 V0

状态：**身份/结构门通过；CSV payload 尚未打开**

| 归档分层 | CSV 身份数 | 目录数 | 总解压字节 | 最大 CSV 字节 |
|---|---:|---:|---:|---:|
| Dataset 1 / NCA / LG 35E | 66 | 1 | 1,923,069,298 | 77,438,138 |
| Dataset 2 / NCM / Samsung MJ1 | 55 | 1 | 2,405,394,399 | 111,472,053 |
| Dataset 3 / NCM+NCA / Samsung 25R | 9 | 1 | 1,280,816,591 | 155,706,621 |

三包共有 130 个 CSV 身份，与论文总数严格一致；每包 basename 唯一，没有非 CSV、重复
路径、加密成员、符号链接或 archive comment。三个分层间有 50 个重复 basename，这符合
规则中“数据集分层 + basename”的复合身份定义，不表示同一物理电芯重复。三个 ZIP 仍
只计一个 campaign 和一个 source family。

本轮先重新校验三个完整 ZIP 的大小、MD5 和 SHA-256，再只读中央目录；没有打开/解压
任何 CSV，没有导出成员名，没有访问容量、L80、寿命或随访。规范复合身份集合承诺为
`8c9f8785c3da65f918763fabe2e00251272b012d2e91e48681ec22dd0f773e8f`。

机器记录：
[`TONGJI_RAW_ARCHIVE_INVENTORY_V0.json`](TONGJI_RAW_ARCHIVE_INVENTORY_V0.json)，
文件 SHA-256
`ef3ea0212ee0fb3ac73aac6e859aec4b153765111b432741b7cdd480959ebe0d`，
规范内容 SHA-256
`48d4cb0a0b1275fd445162fffbb5a920ef1fe2a407121dc44c463c47e377d652`。

身份门通过不等于地标资格通过。下一步只能在先冻结最小 schema 探针规则后读取受限
header；任何容量数值访问前还须冻结 Q_ref、p50/p100、L80、删失与异常规则。训练仍
No-Go。

