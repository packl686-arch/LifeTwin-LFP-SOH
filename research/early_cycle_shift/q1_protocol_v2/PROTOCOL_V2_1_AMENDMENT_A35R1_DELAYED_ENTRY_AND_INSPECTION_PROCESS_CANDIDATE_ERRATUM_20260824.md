# LifeTwin V2.1/A35R1 candidate erratum: delayed entry and inspection process

**Candidate created:** 2026-08-24 23:10:16 CST, while A34 was still
running. **No A34 result, manifest, or payload had been seen.**  
**Status:** candidate only; no receipt, effective manifest, implementation lock,
execution, or pointer change. It is not effective until A34 closes atomically
and a new forward receipt validates the complete A35 + A35R1 candidate chain.

This is a forward correction to the preserved A35 candidate. The A35 candidate
is not overwritten and must never become effective by itself. All
nonconflicting A35 rules—Michigan → MATR → ISU order, four variants, ITT,
anonymous identity, mutually exclusive flow, support/comparability separation,
and training No-Go—remain frozen.

The pure-kernel hash recorded in A35 remains historical candidate evidence only;
it is not a final delayed-entry implementation lock. Corrected endpoint,
time-origin, AFT, discrete-time, and row-scoring hashes remain
`pending_not_locked` until forward code corrections and synthetic tests are
complete and A34 has atomically closed.

## The delayed-entry defect

For a dense source with a genuine above-threshold observation at p100, the cell
is known to be at risk at p100. Its remaining-time entry is therefore `E = 0`.

For sparse ISU RPT observations without an exact p100 visit, two above-threshold
visits on opposite sides of p100 can confirm risk only when the right-side visit
is observed. If its coordinate is 120, the cell enters the observable risk set
at absolute coordinate 120, or remaining coordinate `E = 20`—not at p100.
Treating it as unconditionally at risk from p100 would use information from a
period in which its risk status was not established.

Every future endpoint, time-origin conversion, training row, and scoring row
must therefore carry:

- `entry_mode`;
- `entry_absolute_coordinate`;
- `entry_remaining_coordinate`;
- `left_risk_confirmation_anchor_coordinate`;
- `right_risk_confirmation_anchor_coordinate`.

For exact p100 entry, both anchors and absolute entry are 100, and remaining
entry is 0. For sparse two-sided entry, the left anchor is below 100, the right
anchor is above 100, absolute entry equals the right anchor, and remaining entry
equals `right anchor − 100`. Both anchors must be above the variant threshold.
These post-p100 risk-confirmation fields can define the endpoint but can never
become p100 prediction features.

## Conditional likelihood

On one explicitly declared time basis, let `E` be entry, `(L, R]` an interval
event, and `C` a right-censor bound. The frozen ordering is `E ≤ L < R` for an
event and `E ≤ C` for right censoring. The contribution is conditional on
survival to entry:

- event probability: `(S(L) − S(R)) / S(E)`;
- right-censor probability: `S(C) / S(E)`.

The corresponding losses are the negative logs of those probabilities. AFT,
discrete-time, and per-row scoring implementations must all accept row-specific
entry and use the same survival function and time basis in numerator and
denominator. In the primary remaining-from-p100 basis, exact p100 entry has
`S(0) = 1`, so it reduces to the ordinary conditional p100 likelihood. Sparse
delayed entry must not silently use that shortcut.

Before any source execution, synthetic tests must prove exact and sparse entry,
absolute/remaining round trips, both likelihood ratios, ordering failures, and
that changing `E` changes the loss while fixed `L/R/C` stay unchanged. The
implementation must also prove that entry and inspection-gap fields cannot
enter prefix features.

## Inspection-process assumption and audit

Interval censoring also depends on when capacity is inspected. The primary
working assumption is **coarsening at random conditional on frozen source and
pre-landmark covariates**: after conditioning on those variables, the realized
post-p100 inspection process is assumed independent of the latent crossing time
inside an observed interval. A35R1 does not prove this assumption.

Before interpreting model results, each source must have a planned-versus-
realized schedule audit. It reports documented cadence and provenance, realized
visit counts, pre-p100 gaps, delayed-entry distribution, post-entry gaps, event
interval widths, identifiable missed/delayed visits, and right-censor follow-up.
Aggregates are stratified by source, variant, and entry mode, without exporting
individual identity or outcome rows. Realized post-p100 schedule and interval
width are never prediction features.

A common-inspection-schedule coarsening sensitivity must be frozen before model
results. If the coarsening-at-random assumption is implausible or sensitivity
changes the result direction, pooled comparability is blocked and the claim is
limited to a measurement-process-specific description.

## Evidence boundary

A35R1 reads no source data and creates no endpoint, model, or score. It does not
change A34 or a current pointer. Corrected model-ready development families
remain **0**, interval holdouts remain **0**, and training, prediction
commitment, and holdout scoring remain No-Go. Validator success would be
engineering consistency only, not battery science or JCR Q1 readiness.

The machine-readable companion is
`PROTOCOL_V2_1_AMENDMENT_A35R1_DELAYED_ENTRY_AND_INSPECTION_PROCESS_CANDIDATE_ERRATUM_20260824.json`.
