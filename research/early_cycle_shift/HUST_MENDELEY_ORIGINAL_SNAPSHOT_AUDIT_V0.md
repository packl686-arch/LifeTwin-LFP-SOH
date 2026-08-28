# HUST Mendeley v2 官方原始快照审计 V0

日期：2026-08-23  
结论：**快照、身份与安全读取路径已冻结；本文件本身不授权训练。**

## 官方来源与快照

- 数据页：[Mendeley Data v2](https://data.mendeley.com/datasets/nsc7hnsg4s/2)，DOI
  `10.17632/nsc7hnsg4s.2`，页面标注 CC BY 4.0；
- 文件：`our_data.zip`，官方文件 UUID
  `5ca0ac3e-d598-4d07-8dcb-879aa047e98b`；
- 精确大小：`1,188,136,932` bytes；
- MD5：`96d8b45936ae29b6bb94b79dea987f36`；
- SHA-256：`071d24617153693b0d29059568525e620f6af6512acc9d00c98c7adcf15125db`；
- 冻结 snapshot ID：
  `MENDELEY_V2_HUST_SHA256_071D24617153693B0D29059568525E620F6AF6512ACC9D00C98C7ADCF15125DB`。

原始归档保存在 `D:\LFPData\HUST_Mendeley_v2_original\our_data.zip`，未复制进 Git。
ZIP 中有 1 个目录记录和 77 个 Pickle 文件，解压后成员总大小为
`4,245,730,747` bytes。下载后的全文件哈希和中央目录均重新验证；冻结阶段没有打开
Pickle 成员、没有读取曲线或结局。

## 安全读取门

在任何对象重建前，先以 `pickletools` 扫描全部 77 个成员：均为 protocol 4，共
`145,879,552` 个 opcode；全局引用严格收敛为 10 个 NumPy、Pandas 与 `slice` 构造，
且没有 persistent reference、extension、out-of-band buffer 或尾随对象。之后只允许
这 10 个全局引用进行受限重建，拒绝回退到普通 `pickle.load`。

受限 schema 探针确认：77/77 文件名与外层 ID 一致；内层仅含 `data`、`dq`、`rul`；
三者周期键完全对齐，从 1 开始、严格递增且连续；p=50 与 p=100 精确键前缀均为
77/77。原始表列固定为 `Status`、`Cycle number`、`Current (mA)`、`Voltage (V)`、
`Capacity (mAh)`、`Time (s)`。

完整对象重建会在内存中物化作者的 `rul` 字段，因此该路径永久不作为过程封存确认集；
探针与后续 guardian 均不检查或导出 `rul` 标量值。

## 机器证据

- [`HUST_MENDELEY_ORIGINAL_SNAPSHOT_AUDIT_V0.json`](HUST_MENDELEY_ORIGINAL_SNAPSHOT_AUDIT_V0.json)
  SHA-256 `6b1263e32566545a0b19431a044042a23f8a692f2f549efc9213f2476632c807`；
- [`HUST_MENDELEY_ORIGINAL_STATIC_PICKLE_PROBE_V0.json`](HUST_MENDELEY_ORIGINAL_STATIC_PICKLE_PROBE_V0.json)
  SHA-256 `7a9def934b4b2781e853d1c5f5ab48c4155d27d4767d9965d787ff9a8ad76f5b`；
- [`HUST_MENDELEY_ORIGINAL_OBJECT_SCHEMA_PROBE_V0.json`](HUST_MENDELEY_ORIGINAL_OBJECT_SCHEMA_PROBE_V0.json)
  SHA-256 `3dfd3ec6ecb7b9cc0d750d3e2b754c3de19dd8c06b7b9b9139512d3284f69e91`。

快照可用于受限资格判定和未来经授权的无标签/删失开发，但
`training_authorized=false`、`confirmation_eligible=false`。
