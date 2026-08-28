# A47R13 canonical diagnostic interpretation

This file is the canonical human-readable interpretation of the completed run
`A47R13_SOURCE_WITHIN_CENSOR_AWARE_DIAGNOSTIC_A1_20260826`. The raw payload
writer inherited the A47R9 schema/title; do not use that label to reclassify the
run.

| Source family | At risk | Interval events | Right-censored | Lognormal ΔNLL | Weibull ΔNLL |
|---|---:|---:|---:|---:|---:|
| MATR_A123_FASTCHARGE | 134 | 83 | 51 | -0.4732567987 | -0.5461335377 |
| UCONN_ISU_ILCC_AGING | 189 | 174 | 15 | -0.7904668291 | -0.7563992677 |
| MICHIGAN_BATTERY_LAB_NMC | 40 | 40 | 0 | +0.1731742522 | NA (no finite inner NLL) |

ΔNLL is paired OOF model NLL minus the same-distribution intercept-only NLL,
interpretable only within a source family and the same endpoint construction.
These are post-result, source-within, cell-wise exploratory diagnostics. They
are not LODO, external validation, model-ready evidence, or a source-gate
transition. Current A44R2 remains unchanged: current comparable=0,
model-ready=0, interval holdout=0.
