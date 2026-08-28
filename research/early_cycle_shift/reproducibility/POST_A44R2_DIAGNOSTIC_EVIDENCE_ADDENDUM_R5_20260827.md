# Post-A44R2 diagnostic evidence addendum R5 (2026-08-27)

This append-only addendum retains the A47R14 source-within interpretation from
R4 and adds A54/A55R2 observation-process mechanism evidence. A44R2 remains the
current scientific state. Comparable, model-ready, interval-holdout and
scientific-evidence increments remain zero; Tongji was not accessed.

## What A54 established synthetically

Under one fixed true exponential survival model, the step-100 inspection grid
had a lower raw interval NLL than the step-1 grid because a wider event interval
contains more probability mass. Coarsening dense labels to the same grid exactly
reproduced the direct sparse-grid labels. This is mechanism evidence, not battery
model performance.

## What A55R2 found on released development endpoints

| Source | Raw event-width median | Step-100 coarsened median | Additional boundary |
|---|---:|---:|---|
| MATR | 1 | 100 | all 134 at-risk rows remained coarsening-evaluable |
| ISU | 118 | 200 | 1/189 had no target-grid visit after entry; 4 events became `L<E<R` |
| Michigan | 1 | 100 | all 40 at-risk rows remained coarsening-evaluable |

A55 first failed on the ISU delayed-entry censor boundary; A55R1 then failed
before `RUN_STARTED` on a direct-CLI import issue; A55R2 completed without
changing the frozen step-100 sensitivity or selecting a more favorable grid.

The grid is applied separately to each source's numeric remaining coordinate.
It is not a common physical schedule, and this result does not establish CAR,
measurement comparability, cross-source NLL comparability, model performance,
LODO or external validation.

## Next-model boundary

No pooled or cross-source model ranking is authorized by these diagnostics. Any
next development fit remains source-specific, uses the A45R4R1 delayed-entry
interval kernel, and reports cross-source aggregation as `NA` until a physically
defensible measurement/schedule bridge is frozen.
