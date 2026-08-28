# 已授权开发发布记录（2026-08-23）

MATR 与 ISU-ILCC 两个真实开发包均已按精确 `TRAIN_AUTHORIZATION.json` 生成，并在生成
后通过独立包校验器复核。模型训练在发布阶段仍为 `false`，Tongji 输入、真值与评分均未
开启。

| 开发 family | p50 样本 | p100 样本 | p50/p100 共同观测 L80 | 包校验 |
|---|---:|---:|---:|---|
| MATR_A123_FASTCHARGE | 134 | 134 | 83 | valid，0 issues |
| UCONN_ISU_ILCC_AGING | 249 | 243 | 203 | valid，0 issues |

机器记录：[`AUTHORIZED_DEVELOPMENT_RELEASE_RECORD_20260823.json`](AUTHORIZED_DEVELOPMENT_RELEASE_RECORD_20260823.json)。
后续正式训练只允许读取记录绑定的发布包，不再直接读取 `D:/LFPData` 原始源。

