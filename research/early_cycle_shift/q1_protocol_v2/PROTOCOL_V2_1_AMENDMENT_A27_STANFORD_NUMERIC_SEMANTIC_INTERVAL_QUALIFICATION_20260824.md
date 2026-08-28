# Protocol V2.1/A27 — Stanford numeric semantics and interval qualification

Frozen at **2026-08-24 11:58:00 CST**, while A26/A1 had completed 20 of
181 members and before its final aggregate or completion marker existed. At
freeze, no Stanford numeric value, endpoint/support count, model result, or
holdout result had been opened.

## Why this lock is needed

A21–A26 progressively prove only byte identity, static container structure,
field placement, aliases, and reconstruction-call provenance. They do not prove
that arrays are aligned, that capacity has a valid physical scale, that cycle
coordinates are usable, or that the processed cohort supports a p100
interval-censored task. A27 fixes those meanings before the first numeric read.

A separate generic defect was also identified before A27: the historical helper
used for some development recertifications checks whether the exact p100
capacity is above the threshold, but does not always prove that the same
first-crossing event has not already occurred at or before p100. A cell that
crossed early and later recovered cannot satisfy the conditional statement
`T > 100`. A27 therefore freezes an explicit left-truncation audit for every
development source before any model lock. A read-only Michigan check found 0 of
40 primary events before p100; MATR and ISU had not yet been audited at freeze.
Frozen historical outputs remain immutable.

## Safe numeric and coordinate contract

A27 can start only after A26 closes atomically and passes both the exact
edge-path alias gate and the per-callsite dependency gate. Numeric extraction
uses a streaming, nonexecuting Pickle-opcode interpreter. It may not call
`pickle.load`, execute object reconstruction, use a network, or export member
paths and original identity tokens. All 181 regular processed members are the
intention-to-qualify cohort; any member-level semantic failure fails the run
rather than permitting outcome-dependent removal.

The canonical coordinate is the one-based position in the stored `cycle_data`
sequence. Stored `cycle_number` is diagnostic only: no sorting, filling,
renumbering, interpolation, extrapolation, smoothing, or monotonic repair is
allowed. Each cycle needs aligned finite arrays for current, voltage, charge and
discharge capacity, and time. Per-cycle capacity is the largest finite,
nonnegative `discharge_capacity_in_Ah` value in that record. Stored nominal
capacity must be 0.24 Ah within an absolute tolerance of 1e-12.

This defines an observation class, not an unqualified physical lifetime:
`BatteryLife_v11 processed standardized aging discharge capacity per recorded
cycle` on the `BatteryLife_v11 processed one-based cycle_data sequence`. The
181-of-186 selection mechanism remains unresolved, so Stanford can contribute
only to a processed-selected development-cohort estimand and not to an
unconditional Stanford-population claim.

## Frozen p100 interval endpoint

The primary reference is the median capacity over stored sequence positions
1–10, with at least five valid observations. Primary L80 is the first observed
capacity at or below 80% of that reference. A cell is in the p100 risk set only
when all of the following hold:

1. an exact stored sequence position 100 exists;
2. no primary first crossing occurred at or before position 100;
3. the position-100 capacity is above the same threshold; and
4. at least one later observation exists.

The first post-p100 crossing is recorded as an interval between the last prior
above-threshold observation and the first at-or-below observation; otherwise the
last above-threshold observation is a right-censoring bound. Frozen sensitivity
variants are persistence-confirmed 80%, 79%, 81%, and a 0.24-Ah nominal
reference. Every variant has its own consistent pre-p100 exclusion rule. No
cross-landmark interval is allowed in the standard p100 risk set.

## Outputs, gate, and evidence boundary

Prefix and endpoint outputs are physically separate. The model-facing prefix
contains anonymous hashes and data from positions 1–100 only; it cannot contain
follow-up length, event bounds, censoring, or future summaries. The endpoint
table is development-evaluation only. The frozen support gate is at least 25
p100 at-risk cells and at least 25 primary interval events. It may not be
lowered after seeing results.

Passing support can add at most one development family and one
analysis-eligible family, limited to the processed-selected-cohort estimand and
subject to leave-Stanford-out and selection-boundary sensitivity. It is not
measurement robustness, prediction accuracy, source-population replication, or
external validation. A27 does not authorize training, model selection, RWTH
qualification, Tongji truth access, a holdout prediction commitment, or holdout
scoring. If Stanford passes, the next step is a separate pre-holdout lock for
features, models and strong baselines, interval scoring, calibration,
multiplicity, and selective-risk decisions.
