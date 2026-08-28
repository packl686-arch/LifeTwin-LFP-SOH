# SDU primary-use interval qualification rule V2.1 A4

This rule was frozen after the exact archive, central directory, and one
nonnumeric header were known, but before any CSV data row, cycle value,
capacity, or individual L80 was read. SDU is development-only.

## Identity and order

The only admissible input is the exact first-party Primary-use ZIP with SHA-256
`1424a2e3ce551ad79a44679e827f99ef13fa5fdb5f6eec4c4b65d5d0caa56c20`.
It must contain exactly 86 CSVs named 1–88 except the published missing IDs 61
and 62. Every member is one physical cell, and all 86 remain one source family.
All 86 must parse under the same structural rule; a corrupt member is not
silently dropped to improve the gate.

Rows are never sorted. Raw `Test_Time(s)` and positive integral `Cycle_Index`
must be nondecreasing, each cycle must occupy one contiguous block, and gaps in
cycle number are preserved. Any failure closes the member rather than invoking
BatteryLife's sorting, renumbering, capacity-based deletion, or nearest-cycle
replacement.

## Capacity and measurement class

The primary raw cycle capacity is the maximum finite source-provided
`Discharge_Capacity(Ah)` in that raw cycle. Missing capacity cells are not
filled; the cycle needs at least one finite capacity value and one negative-
current row. Values must be above 0 and no greater than 3.6 Ah. Current
integration is allowed only as a QC sensitivity, never as a favorable fallback.

The published preprocessing code disclosed a diagnostic current near -0.48 A
before local numeric access. A cycle whose mean strictly negative current is
within 0.03 A of -0.48 A is therefore labelled diagnostic. Diagnostic cycles
are retained for a secondary measurement-class audit but are not mixed into
the primary routine-capacity endpoint and are never replaced. All other valid
cycles form the primary `routine_discharge_capacity` class on the unmodified
raw cycle coordinate.

## A4 endpoint

Reference capacity is the median of routine capacities at raw cycles 1–10 and
requires at least five observations. A cell is at risk only when an exact
routine observation exists at raw cycle 100 and is strictly above 80% of its
reference. At least one additional routine observation after p100 is required.

For an event, `L` is the last routine observation above threshold and `R` is
the first subsequent routine observation at or below threshold. A cell with no
event is right-censored at its last routine observation. No interpolation,
extrapolation, imported life label, or post-event repair is allowed. Later
capacity recovery is counted and disclosed but cannot move the first interval.

The scientific source gate remains at least 25 p100 at-risk cells and at least
25 interval events. Software completion and scientific support use separate
status fields. A failed source is retained and the frozen search advances; no
threshold is lowered.
