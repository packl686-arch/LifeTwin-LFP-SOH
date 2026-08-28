# Tongji v2 原始 cycling 归档快照 V0

冻结时间：2026-08-23（Asia/Shanghai）  
状态：**三包完整校验；尚未打开中央目录或成员**

| 归档 | 字节数 | 官方 MD5 | 本地 SHA-256 |
|---|---:|---|---|
| `Dataset_1_NCA_battery.zip` | 579,629,324 | `cbd6d7eab2a296b52385e025e8d0f42a` | `0d58f6f09f4ada76c2c3ab038ce98926ebdba7d18aaa31a9d7bebdccc9a834ac` |
| `Dataset_2_NCM_battery.zip` | 737,047,539 | `a05c485df92f4af560d1d8d7f659ce1b` | `942e1dc6cdaf900be350dd36dcb2b310cc49872775f1650e7b3306667e439d0f` |
| `Dataset_3_NCM_NCA_battery.zip` | 356,066,478 | `d11e68e410a638058906af5e2f5f60f3` | `a82e33ada100f91ab6cf99a654bb9f0572ce48ee7edbc5dad9d0665e7eccfe3a` |

三包合计 1,672,743,341 bytes，运输后 D 盘仍有 38,771,212,288 bytes。没有残留 `.part`；
可选 impedance ZIP 未下载。

本快照形成时只做原始字节运输和哈希：ZIP 中央目录、CSV member、物理 ID、容量、L80
和随访均未打开。下一步必须先执行只读中央目录清单，并在任何 CSV 数值读取前冻结
Tongji 特定的 Q_ref、p50/p100、L80、删失和异常规则。快照不授权训练。

机器记录：[`TONGJI_RAW_ARCHIVE_SNAPSHOT_V0.json`](TONGJI_RAW_ARCHIVE_SNAPSHOT_V0.json)；
文件 SHA-256 为
`0cb2f49b522109fd1dd6d9be7c1f5d5054fab17142fb14b0ec0d0e62d2f581d8`，
规范内容 SHA-256 为
`f8bed1b2c42d72f38b75478038416103ed7bd036cca927237c0d3b845e9fd95a`。
