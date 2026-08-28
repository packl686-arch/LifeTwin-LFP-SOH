# Post-A44R2 diagnostic evidence addendum R4 (2026-08-26)

This append-only addendum supersedes R3 for current interpretation. It records A47R14
after the A47R13 finite-metric audit and does not change the A44R2 current state, source
gate, endpoint recertification, or training authorization.

## A47R14 finite-metric correction

A47R14 is a post-result, source-within-family exploratory run on MATR, ISU and Michigan.
The result was checked by a separate read-only automated validator in the same repository;
this is not an external or third-party independent review. Runtime binding includes the
protocol, runner, test, environment, direct/transitive dependencies and exact
prefix/endpoint input hashes. Raw source records were required to carry the exact bound
`source_family_id`. Every critical metric path is finite in a `complete` unit;
malformed/non-finite paths are a structured `NA`.

| Source | lognormal | Weibull |
|---|---|---|
| MATR | NA: six inherited inner-NLL paths | ΔNLL −0.5461 |
| ISU | ΔNLL −0.7905 | ΔNLL −0.7564 |
| Michigan | ΔNLL +0.1732 | NA: no finite inner NLL |

These are same-source paired OOF diagnostics. A44R2 still finds no common measurement,
coordinate or inspection estimand, so values are not cross-source rankings. Scientific,
comparable, model-ready and holdout increments remain zero. Tongji was not accessed.

The A47R13 raw output remains immutable and its metric contract failed. R4 is the
canonical finite-metric interpretation layer for this appended diagnostic only; it is not
a LODO, external-validation or efficacy result.
