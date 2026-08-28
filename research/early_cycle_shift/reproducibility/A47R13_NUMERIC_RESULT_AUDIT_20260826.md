# A47R13 数值结果审计（追加解释层）

本文件是对已完成的 A47R13 source-within 诊断的只读审计，不覆盖原始
aggregate_source_within_censor_aware.json。审计脚本逐个检查关键 NLL、OOF
log-probability、配对 delta、内层惩罚选择和 source identity。

审计结果为 failed_contract：MATR 的 lognormal 模型共有 6 个 inner-fold
inner_nll_by_penalty 项为 JSON null（首个为 outer fold 2、penalty 1.0），
但同一 source×model 仍被顶层标为 status=complete。这些值没有 failure_stage、
metric_path 或 nonfinite_reason，不能视为有限的内层选择分数。

因此，A47R13 的原始 NLL 数字不作为干净性能证据；原始输出、A47R7–R12 失败链
保持不可变，本审计只新增一个更严格的解释边界。A47R13 仍是
post-result、development-only、source-within-family 探索性诊断，不增加来源、
可比、model-ready 或留出计数，也不改变 A44R2 current pointer。

机器证据：

- aggregate SHA-256：6cb2b16f0c350f33b13ca29096a54ae9ddb4a72fec54e12b52824213112604af
- validator：scripts/validate_a47r13_result.py
- targeted suite：6 passed；ruff 与 git diff --check 通过

后续若重新设计该路线，必须在每个 inner candidate、outer fold、model/baseline
aggregate 和 delta 产生处检查有限性；非有限值只能形成带具体路径和原因的
source×model NA，不能在最终 JSON 序列化阶段静默变成 null。
