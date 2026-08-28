# Protocol V2.1 amendment A4: interval-censored L80 and closed source search

## Why this amendment exists

The prior V2 wording treated the first recorded capacity at or below 80% as if
the physical threshold crossing occurred exactly at that record. That is not
defensible across sources with routine-cycle measurements, sparse RPT checks,
and published processed coordinates. The true crossing is only known to lie
between the last observation above 80% and the first observation at or below
80%.

This amendment is prospective for the revised endpoint and the remaining
source registry, but it is not a full preregistration. It was written after the
V1 failures, NASA's 7/3 gate failure, Michigan's 40/40 legacy qualification,
and Stanford-41's representation failure. It was written before opening any
XJTU or SDU numeric member and before any V2 model prediction.

## Primary target

For an at-risk p100 cell, let `L` be the coordinate of the last qualifying
capacity observation above 80% and `R` the coordinate of the first qualifying
observation at or below 80%. An observed threshold crossing contributes

`-log[S(L) - S(R)]`.

A cell still above 80% at its last valid observation is right-censored and
contributes `-log[S(L)]`. The old right-endpoint event time `R` is retained only
as an explicitly inspection-schedule-dependent operational sensitivity.

The primary claim is about latent crossing on a predeclared source coordinate,
not a universal physical cycle unit. Every row therefore carries measurement,
coordinate, and inspection-schedule classes. Results are stratified by those
classes, and a leave-one-measurement-class analysis is mandatory.

## Observation-process checks

Before model fitting, each source must report inspection-interval and event-
interval median, 90th percentile, and maximum, plus its right-censor fraction.
Denser development trajectories are deterministically thinned to each sparser
predeclared schedule, intervals are reconstructed, and the complete nested
analysis is repeated. A within-coordinate-class common-grid sensitivity is
also required. If direction changes, the conclusion is downgraded to a
measurement-class-specific descriptive result.

## IPCW under source shift

The existing development-only reverse Kaplan--Meier censoring curve remains
the primary IPCW implementation. After predictions are irrevocably committed,
three evaluation-only sensitivities are computed: evaluation-family `G`,
measurement-class-specific development `G`, and common-support truncation at
`G>=0.10`. These scoring objects may not flow back into prediction or model
selection. Estimates, effective sample size, maximum weight, support failures,
and direction consistency are reported together. Disagreement lowers the
claim; it is not resolved by choosing the favorable curve.

## Source-search cutoff

The registry and remaining qualification order are frozen in
`SOURCE_SEARCH_CUTOFF_V2_1_A4_20260823.csv`. At most eight prospective family
attempts from the base freeze are allowed. Failures stay visible, the 25/25
gate is never lowered, and a source discovered after the cutoff is exploratory
until a new dated protocol. Formal model work still requires four interval-
recertified development families and two interval-recertified process-sealed
internal holdouts. Final registry confirmation waits until eight eligible
families are reached or the frozen list is exhausted.

## Legacy status

The previous 3-development/1-holdout count is a valid record of the old
first-recorded qualification rule, but it does not automatically satisfy A4.
MATR, ISU, Michigan, and the aggregate-qualified Tongji package must be
recertified against the interval schema without leaking Tongji individual
labels into the modeling path.

Tongji's only permitted name is **process-sealed internal holdout with aggregate
qualification exposure**. It is neither external nor blinded nor untouched in
the absolute sense.

## Execution boundary

This amendment does not authorize training or holdout scoring. The former exact
event implementation lock remains immutable historical evidence and becomes
the operational first-recorded sensitivity implementation. A new interval-
likelihood implementation receipt is required before the 4+2 gate can open.
