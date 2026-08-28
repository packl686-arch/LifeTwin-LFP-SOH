# NASA Ames ageing qualification rule V2.0

**Rule ID:** `LIFETWIN_Q1_V2_NASA_AMES_AGING_QUALIFICATION_20260823`  
**Frozen:** 2026-08-23 22:33:10 +08:00  
**Role:** prior-exposed development only; never a holdout

## Why this rule exists

The ordinary NASA ageing collection contains 38 MAT files but 34 physical
cells. `B0025`--`B0028` each occur twice as byte-identical copies. The source
README files document different temperatures, loads, and terminal voltages.
Using each file's full-discharge capacity would therefore mix endpoint voltage
with degradation. This rule fixes one common observable endpoint before the 34
MAT value arrays are opened.

## Frozen capacity observation

Discharge operations retain their raw order and receive the one-based index
among all discharge operations. A rejected trace still consumes its original
index; rows are never shifted to improve eligibility.

For each discharge, take `Time`, `Current_measured`, and `Voltage_measured` from
the raw trace. Stop at the first **observed** voltage sample at or below 2.7 V,
include that sample, and integrate `abs(current)` against time by the trapezoid
rule. Divide ampere-seconds by 3600 to obtain Ah. There is no interpolation at
2.7 V and no fallback to the source `Capacity` field. That field is retained
only for an audit comparison.

A capacity observation qualifies only when the three arrays have equal length,
contain finite values, have at least two samples through the crossing, use
nondecreasing time with positive elapsed duration, begin above 2.7 V, cross 2.7
V, and yield a capacity in `(0, 3.5]` Ah. Low capacities are not removed merely
for looking anomalous, and no monotonic capacity curve is imposed.

## Frozen L80 endpoint

- Reference capacity: median of qualifying cycles 1--10; at least one is
  required. A separate sensitivity flag records whether at least five qualify.
- p100 at risk: the reference exists, a qualifying capacity exists at raw cycle
  100, and no qualifying cycle 11--100 is at or below 80% of the reference.
- Event: first qualifying capacity after cycle 100 at or below 80%.
- Censoring: last qualifying capacity after cycle 100 when no event is observed.
- p50 uses the same rule with landmark 50 and is secondary.

NASA passes the primary family gate only with at least 25 p100 at-risk cells and
25 observed post-p100 events. The nine NASA campaigns remain one source family;
they are not nine independent domains.

## Information boundary at freeze

Before this rule, README/catalog metadata, file names, byte sizes, SHA-256,
MATLAB headers, and top-level `whosmat` schemas were known. Four third-party CSV
conversions had prior outcome exposure and are covered by amendment A1. The 34
ordinary-ageing MAT numeric arrays had not been loaded. Random-Walk MAT arrays
had been deserialized after A1 for step/comment structure auditing, but no
Random-Walk capacity endpoint was calculated or reported.

The Random-Walk cohort is excluded from this rule. Its reference checks begin at
cycle zero, so calling that value "cycle 1" would violate the base protocol's
no-renumbering rule. Any later use needs a separate forward rule.

## Rights boundary

The official federal catalog labels access as public and describes prognostic
algorithm development as an intended use. It does not name a dataset-specific
license. Derived scientific analysis may proceed with attribution, but the raw
MAT files will not be redistributed, and a final institutional rights check is
required before public release.
