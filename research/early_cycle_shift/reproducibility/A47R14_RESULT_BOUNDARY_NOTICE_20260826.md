# A47R14 result boundary notice (2026-08-26)

**Role:** post-result forward correction; source-within-family exploratory diagnostic only.

A47R14 was executed after the A47R13 metric-contract audit. It used the three existing
development input families (MATR, ISU and Michigan), cell-wise nested folds, and the
same interval-AFT adapter. It did not open Tongji, use an external holdout, train a
pooled model, or change the A44R2 current state.

The new finite-metric gate checks every selected penalty, inner candidate NLL,
initialization objective and gradient norm, OOF model and baseline log probability,
aggregate NLL and paired delta. Raw records must carry an exact source-family identity
before the legacy loader can normalize them. Any malformed or non-finite critical value
becomes a structured source-by-model `NA` with a failure stage and path.

The run completed with the following bounded statuses:

| source | lognormal | Weibull | boundary |
|---|---|---|---|
| MATR | NA (six inherited non-finite inner-NLL cells) | complete, ΔNLL −0.5461 | no clean lognormal result |
| ISU | complete, ΔNLL −0.7905 | complete, ΔNLL −0.7564 | source-within only |
| Michigan | complete, ΔNLL +0.1732 | NA (no finite inner NLL) | source-within only |

The finite deltas are not comparable across families because A44R2 has not established
common measurement, coordinate, inspection, or censoring constructs. This run therefore
adds zero source, comparable, model-ready, holdout, LODO, or external-validation
evidence. The reused legacy writer leaves an `a47r9` schema/title in raw sidecars; the
R14 protocol, receipt, canonical report and audit govern interpretation. Raw files are
immutable.
