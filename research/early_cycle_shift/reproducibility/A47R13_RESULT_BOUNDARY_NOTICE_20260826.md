# A47R13 结果边界说明（非当前主证据）

## 角色

A47R13 是在 A47R7–A47R12 连续工程失败之后的 post-result forward-correction、development-only、source-within-family 诊断。它使用三类 development 输入，cell-wise 5×5 嵌套折分、fold-local median imputation、delayed-entry interval-AFT likelihood，并将 source×model 数值不可估计写为 NA。它不是预注册确认性实验，也不是 LODO、未见来源、Tongji 评分或 model-ready 计数。

输出写入器沿用了 A47R9 的 payload schema 名称；这是实现复用的命名事实，不改变实际 `protocol_id`/`run_id`。本边界说明和 `COMPLETE.json`/manifest 的哈希共同作为 R13 的规范解释入口，不能把裸 schema 名称解读为 R9 结果。

当前科学指针仍保持 A44R2：current comparable=0、model-ready=0、interval holdout=0，A47R13 的所有增量字段均为 0。

## 结果（只允许同来源内解释）

| source family | at risk | interval events | right-censored | lognormal ΔNLL | Weibull ΔNLL | 解释 |
|---|---:|---:|---:|---:|---:|---|
| MATR_A123_FASTCHARGE | 134 | 83 | 51 | −0.4733 | −0.5461 | 同来源探索性；不与其他 source 排名 |
| UCONN_ISU_ILCC_AGING | 189 | 174 | 15 | −0.7905 | −0.7564 | 同来源探索性；稀疏巡检/延迟入组限制可比性 |
| MICHIGAN_BATTERY_LAB_NMC | 40 | 40 | 0 | +0.1732 | NA | lognormal 在该来源内未优于截距基线；Weibull 内层 NLL 不可估 |

ΔNLL 定义为模型 OOF NLL − 同分布截距基线 OOF NLL；仅允许在同一 source、同一 endpoint 构造和同一折分内配对解释。A44R2 已证明三来源的容量测量类别、时间坐标和检查过程不可直接互换，因此不能据此声明跨来源平均收益、泛化或算法优越性。

## 版本链与失败保留

R7、R8、R9、R10、R11、R12 的 FAILED 产物均保留。R13 不得被描述为“修复后确认性成功”，也不得在多个版本中择优；完整修订链是结果后开发自由度的一部分，正文若引用必须带 `exploratory_source_within` 和 `post_result_forward_correction` 限定。

## 机器证据

- Aggregate：`q1_v2_outputs/a47r13_source_within_censor_aware_diagnostic_a1/aggregate_source_within_censor_aware.json`，SHA-256 `6cb2b16f0c350f33b13ca29096a54ae9ddb4a72fec54e12b52824213112604af`。
- Completion：`q1_v2_outputs/a47r13_source_within_censor_aware_diagnostic_a1/COMPLETE.json`，SHA-256 `2e23f0d30792eea4aae532d42b39c24d73862aec95ecdd64ac035296e893511c`。
- Payload manifest：`q1_v2_outputs/a47r13_source_within_censor_aware_diagnostic_a1/PAYLOAD_MANIFEST.json`，SHA-256 `33c119a74d2dbce960053bc3e963fd92a6ebbb37be90ccd46d67c1e19d12f607`。
- Canonical human-readable interpretation：`A47R13_CANONICAL_DIAGNOSTIC_REPORT_20260826.md`，SHA-256 `1df7a1d0b99cd82edfd78db427e09492b357177844bdf6156804a0d359a9f9a0`。
- Protocol：`q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A47R13_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_20260826.json`，SHA-256 `6f93a5536470c4fc664de794189c348c092036742ed927613e17f144c7ebac24`。
- Implementation receipt：`reproducibility/A47R13_IMPLEMENTATION_LOCK_RECEIPT_20260826.json`，SHA-256 `0f845e148850b89c7898f2f562dc65bb03037a45247f57cbb68db90fa3b5c240`。

Tests and hashes document engineering reproducibility only; they do not raise the scientific evidence grade.
