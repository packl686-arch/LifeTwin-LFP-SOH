# ISU-ILCC 官方身份集合承诺 V0

日期：2026-08-23（中国标准时间）  
状态：**已在任何 raw ZIP 成员读取前冻结；不导出个体 ID。**

## 目的

仅证明两个 raw ZIP 的成员身份集合与官方 `Valid_cells.csv` 精确一致，避免只凭“各有
251 个文件”和“RPT/Cycling 两包互相同名”错误放行一个数量相同但身份被替换的集合。

## 冻结结果

- 官方文档快照先重新通过字节校验；
- 单字段身份数：251，大小写不敏感重复数：0；
- 规范化：去除字段首尾空白、Unicode `casefold`、唯一集合排序，再对紧凑 UTF-8 JSON
  数组计算 SHA-256；
- 身份集合承诺：
  `dc7281cb27d25cd4f2268687a1a6faa685e5b9fcdbd607f4fbd798a8673336fe`；
- 承诺内容哈希：
  `c4e64f6d1ad5b4a46053658c630caa15102534353b692329f386f8d0fb4db17d`；
- 机器文件 SHA-256：
  `2ca249b7c106eace402350d7c732cdbc9879ec22bf74d9edf14181164a7346c9`。

机器记录：[`ISU_ILCC_IDENTITY_COMMITMENT_V0.json`](ISU_ILCC_IDENTITY_COMMITMENT_V0.json)。

## 后续硬门

中央目录审计必须同时证明：RPT 与 Cycling 的规范化 basename 集合完全相同、两包分别
精确匹配上述官方集合承诺、无重复/加密/符号链接/不安全路径且成员均为 JSON。任一项
失败都不得打开成员 payload。该承诺不建立数据资格，也不授权训练。
