# Protocol V2.1/A29 — mutually exclusive flow and processed-sequence coordinate erratum

Frozen at `2026-08-24T12:40:55+08:00`.

## Timing and evidence boundary

A26/A1 had atomically completed its static, non-numeric audit for all 181
members. The result, manifest and completion hashes were verified. One pure
endpoint source file had already been created at 12:38:32, but there was no
implementation lock, engineering test receipt, numeric run, Stanford value,
endpoint count, or model result. A29 therefore is a forward, pre-numeric
erratum. It does not rewrite A28 or pretend that implementation had not begun.

The A26 pass establishes only a static edge/path schema result. It does not
establish capacity semantics, endpoint support, measurement comparability,
model performance, or holdout validation.

## One mutually exclusive flow per endpoint variant

A28 named flow fields that could overlap. In particular, a cell at or below a
threshold at position 100 can also have an event at or before that landmark.
A29 replaces that ambiguous list with one fixed priority and exactly one
terminal reason per physical cell, separately for every source and variant:

1. semantic QC failure;
2. incomplete positions 1–10 reference;
3. missing exact position 100;
4. variant event strictly before position 100;
5. variant event exactly at position 100;
6. position 100 not above threshold without an already confirmed variant event;
7. no qualified post-position-100 follow-up;
8. at risk.

The sixth category is needed for variants such as persistence confirmation: an
observation may be low at position 100 without yet satisfying the frozen
persistence event definition.

For each variant, both equations must hold exactly:

`total = all seven exclusion categories + at_risk`

`at_risk = interval_event + right_censored`

The corresponding stage denominators must be non-increasing. Dictionary order
or multi-label counting may not decide the flow.

## `already_spent_cycles` does not silently change the landmark

The static A26 inventory found `already_spent_cycles` in all 181 members, but no
value had been viewed when A29 was frozen. Each value must be a finite,
non-boolean, non-negative integer. Missing or invalid values block the semantic
QC gate. Only anonymous aggregate distribution summaries may be exported.

The frozen primary coordinate remains the one-based position in the processed
`cycle_data` list. The landmark is therefore **processed sequence position
100**, and the reference window is positions 1–10. `already_spent_cycles` is
not added to that coordinate, and stored `cycle_number` is not used to reorder
or shift it.

If `already_spent_cycles` is non-zero or heterogeneous, Stanford can still be
audited for support under this processed-sequence estimand, but measurement
comparability remains blocked. Position 100 must not be called physical cycle
100. Any future total-cycle sensitivity requires primary processing-semantics
evidence and a new pre-model protocol.

## Authorization boundary

A28's support/comparability separation, 10/10 reference, numeric QC, prefix
firewall and all holdout restrictions remain in force. A28's run ID is retired
without execution. A29 requires a new implementation/test lock and run ID
before numeric access. Training, LODO, RWTH numeric qualification, Tongji truth
access, prediction commitment and holdout scoring remain unauthorized by this
protocol. Passing tests and hashes is not scientific support.
