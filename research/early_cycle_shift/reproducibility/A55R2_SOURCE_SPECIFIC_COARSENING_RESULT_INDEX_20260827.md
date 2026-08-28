# A55R2 source-specific endpoint coarsening — canonical index

Canonical run: `A55R2_SOURCE_SPECIFIC_ENDPOINT_COARSENING_A1`.

This is a completed, post-result, development-endpoint-only diagnostic. A44R2
remains the current scientific state; comparable, model-ready, interval-holdout,
and scientific-evidence increments are all zero.

## Append-only lineage

- A55: failed closed because the step-100 censor floor could precede delayed
  entry. It is not a scientific negative result.
- A55R1: failed before `RUN_STARTED` because direct CLI execution could not
  import the `scripts` namespace. No endpoint semantic read occurred.
- A55R2: completed with a self-contained runner and the unchanged A55R1
  scientific contract.

## Aggregate result

| Source | Raw at risk / event / censor | Raw event-width median | Coarsened median | No post-entry grid visit | Coarsened `L<E<R` |
|---|---:|---:|---:|---:|---:|
| MATR | 134 / 83 / 51 | 1 | 100 | 0 | 0 |
| ISU | 189 / 174 / 15 | 118 | 200 | 1 | 4 |
| Michigan | 40 / 40 / 0 | 1 | 100 | 0 | 0 |

The step-100 grid is applied separately to each source's numeric remaining
coordinate. It is not a common physical schedule. The result establishes only
that coarsening changes label precision and can change delayed-entry geometry;
it does not establish CAR, measurement comparability, cross-source NLL
comparability, prediction performance, LODO, or external validation.

The separate read-only validator in the same repository passed its hash,
flow-conservation, scientific-boundary, and three negative-tamper checks. It is
not an external independent review.
