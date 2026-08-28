# Protocol V2.1/A28 — support/comparability separation and numeric QC erratum

Frozen at **2026-08-24 12:08:30 CST**, while A26/A1 had completed 70 of
181 members, before its final aggregate, before any A27 implementation lock,
and before any Stanford numeric value or endpoint count was opened.

## Why A28 supersedes part of A27

A27 correctly fixed the p100 left-truncation rule, but its machine contract
contained a scientific contradiction: it said that a 25/25 support pass does
not prove measurement comparability while also allowing the same pass to add
one analysis-eligible comparable family. A28 removes that shortcut. A Stanford
support pass can add only one **provisional support-qualified development
family**. The comparable-family increment under A28 is zero.

A later pre-model harmonization gate must compare capacity measurement and
inspection cadence, coordinate, reference and threshold construction,
chemistry, format, temperature, rates, DoD/SOC window, throughput, censoring,
follow-up and interval widths. It must either establish a defensible common
observation-defined estimand, freeze an explicit source-specific observation
model and hierarchical estimand, or mark the family non-comparable. Only a new
protocol may then change the comparable count.

## Current endpoint tables are pending recertification

The p100-helper defect affects the definition of the conditional risk set, not
merely a future implementation detail. Historical A5–A7 files remain immutable,
but they are no longer current model-ready endpoint tables. Michigan, MATR,
ISU-ILCC and Stanford each require a hashed, per-variant flow from all physical
cells through complete reference, exact p100, pre-p100 event exclusion, p100
threshold, follow-up, at-risk, interval-event and right-censor states. The
read-only Michigan 0/40 finding must be reproduced under a hash-locked audit.
Until these flows exist, the current A28-corrected model-ready endpoint-family
count is zero and no model manifest may reference the historical uncorrected
tables.

## Frozen numeric QC

The pinned BatteryLife documentation at commit
`3b17bb53202e10711deae0448c91f84144bb3dd9` defines the arrays and units and
describes Stanford as Format 2: capacity columns start at zero and increase to
positive values. It also warns that task-specific capacity preprocessing may be
needed. It does not supply a Stanford-specific hard physical upper bound, so
A28 does not invent one after seeing the data.

Each required array must be an exact list with at least two aligned, finite,
non-Boolean numeric samples. Time must be non-decreasing with a positive span.
Every charge and discharge capacity value must be nonnegative; the per-cycle
maximum is computed only after the entire discharge array passes, so a negative
or nonfinite value cannot be silently ignored. The maximum must be positive.
The stored nominal capacity must be 0.24 Ah.

Before data access, capacity/nominal ratio bins are fixed at `[0,0.5)`,
`[0.5,1.25]`, `(1.25,2]` and `(2,inf)`. Any value above twice nominal triggers
a unit-scale alarm that blocks the measurement-semantic gate without deleting
the affected cell or choosing a new threshold from the same result. Values in
the third band are aggregate flags for the later construct audit. This is a
unit-consistency screen, not a claim that 2x nominal is a physically validated
degradation boundary.

Stored `cycle_number` must be a non-Boolean integer. Duplicate, decreasing and
gap counts are reported but never used to sort, fill, renumber or interpolate.
A duplicate/decrease blocks coordinate comparability; support counts may remain
diagnostic only. The primary reference now requires all ten positions 1–10.
Five to nine valid positions form a predeclared incomplete-reference
sensitivity that cannot enter the support count or model selection.

## Tests and evidence boundary

Before real numeric access, table-driven tests must cover early crossing and
recovery, crossing at p100/p101, wide intervals, right censoring, persistence,
independent 79/80/81 risk sets and nominal-reference sensitivity. QC attack
tests include length one, time reversal/zero span, a bad capacity hidden below
a valid maximum, Boolean/nonfinite values, unit amplification, cycle-number
errors and a 5/10 reference. Prefix tests must prove that follow-up, endpoint and
censor fields cannot leak and that prefix/endpoint tables join only by a salted
anonymous key.

A27 itself is not executed; A28 uses a new run ID after A26 atomically passes
and after a separate implementation/test lock. Training, pooled/LODO modeling,
RWTH qualification, Tongji truth access, prediction commitment and holdout
scoring remain unauthorized. Passing tests is engineering evidence only.
