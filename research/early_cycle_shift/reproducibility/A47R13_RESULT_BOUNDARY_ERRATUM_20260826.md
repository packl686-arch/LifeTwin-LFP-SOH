# A47R13 结果边界勘误

本勘误不改写 A47R13 原始 aggregate、COMPLETE、manifest 或失败链；它只修正
这些文件在指标解释上的权威入口。

独立只读审计发现 MATR/lognormal 有 6 个 inner-fold
inner_nll_by_penalty 项为 JSON null，而父 source×model 仍标为 complete。这些
项缺少 failure stage、metric path 和 nonfinite reason。因此原始 source-within
NLL 不再作为干净的有限性能证据；A47R13 仍只能作为 post-result、
development-only、source-within-family 探索性诊断，科学增量为 0。

当前摘要应同时引用本勘误和
A47R13_NUMERIC_RESULT_AUDIT_20260826.json。原始 A47R13 结果仍可追溯，但直接
裸读其 raw metric 不足以支持模型排名、LODO、外部验证或算法优越性。
