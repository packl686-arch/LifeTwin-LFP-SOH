# Tongji v2 原始 cycling 归档运输计划 V0

冻结时间：2026-08-23（Asia/Shanghai）  
角色：第 3 个开发 family 候选；不是确认集；不授权训练

只运输官方 Zenodo revision 2 的三个 cycling ZIP：

| 归档 | 字节数 | 官方 MD5 |
|---|---:|---|
| `Dataset_1_NCA_battery.zip` | 579,629,324 | `cbd6d7eab2a296b52385e025e8d0f42a` |
| `Dataset_2_NCM_battery.zip` | 737,047,539 | `a05c485df92f4af560d1d8d7f659ce1b` |
| `Dataset_3_NCM_NCA_battery.zip` | 356,066,478 | `d11e68e410a638058906af5e2f5f60f3` |

合计 1,672,743,341 bytes。运输前 D 盘可用 40,444,030,976 bytes，完成后预计仍有
38,771,287,635 bytes，高于冻结的 25 GB 余量门。1,349,129-byte impedance ZIP 不进入
本次 p50/p100 与观察 L80 资格路径。

运输使用 `.part` 可续传文件；只有精确字节数和官方 MD5 同时通过后才提升为最终文件名，
并补算 SHA-256。完整哈希前不打开 ZIP；哈希后先只读中央目录，验证 CSV 扩展、路径安全、
跨三个 ZIP 的物理身份唯一性和论文 130-cell 总数关系。

三个 chemistry ZIP 共同属于一个 Tongji 实验活动和一个 source family，不能拆成三家。
CSV 数值访问前还必须冻结各电芯型号的 Q_ref、p50/p100、L80、删失、异常与最低 25 例门。
运输或中央目录通过都不会自动授权训练、正式 LODO 或确认评分。

