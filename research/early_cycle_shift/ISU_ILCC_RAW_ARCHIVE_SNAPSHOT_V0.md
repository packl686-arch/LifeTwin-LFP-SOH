# ISU-ILCC v2 原始归档快照 V0

冻结时间：2026-08-23（Asia/Shanghai）  
角色：多化学开发候选；不是确认集；不授权训练

## 结果

从官方 Figshare v2 文件端点取得并完整校验了两个资格所需原始归档：

| 归档 | 字节数 | 官方 MD5 | 本地 SHA-256 |
|---|---:|---|---|
| `Cycling_json.zip` | 10,208,088,439 | `27ac156b31f7c35d4f27a78267c0dd56` | `eb58c27fa94bcc7d76a6b8eb8f3330a122bc44dc936fc61f0be5817047313fec` |
| `RPT_json.zip` | 929,406,930 | `36331bf80f21d00e19a9a45095f542e8` | `3d72b176789b07d9547ad6fda4c2531f276a6fd039a36ed407051c1cf9563072` |

机器记录为
[`ISU_ILCC_RAW_ARCHIVE_SNAPSHOT_V0.json`](ISU_ILCC_RAW_ARCHIVE_SNAPSHOT_V0.json)，
文件 SHA-256 为
`387931be96ac4835d12990284a507c57c5a501dd7539453101c137ec11b4b265`，
内容哈希为
`f45f17ae76833347cd3fba4c88268048aaa693914b1ea54b6a980f0f524030b2`。

## 冻结边界

快照形成时只校验文件字节、大小和哈希：没有打开 ZIP 中央目录或成员 payload，没有
解压文件，没有读取逐电芯容量或 L80，也没有训练模型。运输中的 `.part` 只有在精确
大小和官方 MD5 同时通过后才被提升为快照文件。

