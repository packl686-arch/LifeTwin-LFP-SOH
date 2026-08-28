# XJTU information known before any local numeric outcome access

**Recorded:** 2026-08-23 (China Standard Time)  
**Source family:** `XJTU_NMC`  
**Evidence role:** prospective process-sealed holdout reserve  
**Numeric boundary at this record:** no MAT array, cycle-capacity value,
individual L80, imported cycle-life value, or individual follow-up was opened.

## Information already visible

The first-party Nature Communications article and its supplement report one
Xi'an Jiaotong University experimental activity containing 55 LISHEN
NMC523/graphite, 2 Ah cells. The six batches contain 8, 15, 8, 8, 8, and 8
cells and represent different operating protocols at room temperature. They
are nested campaigns within one source family, not six independent domains.

The supplement states that batches 3--6 use incomplete-discharge protocols.
Full discharge capacity was measured only after every few operating cycles and
the red degradation trajectories in the paper were obtained by interpolation.
This published interpolation practice is incompatible with the frozen LifeTwin
V2 rule: exact p100 and raw observed L80 are required, and missing capacities
cannot be interpolated or extrapolated.

The authors' official reader code was inspected without opening a data file.
It exposes a per-cycle `data` structure and a `summary` structure. The helper
`get_degradation_trajectory()` selects cycles whose description contains
`test capacity` and then interpolates/extrapolates over all cycles. The reader
also imports `summary.cycle_life`. LifeTwin must not call that helper and must
not use the imported cycle-life field.

The official Zenodo API reports one 2,438,769,934-byte archive named
`Battery Dataset.zip`, MD5 `a635cef9678e0de21f9d5c1f78a4342c`, under
CC BY 4.0. Download was still in progress when this note was recorded; no ZIP
member had been listed or opened. The official preprocessing-code repository
was pinned at commit `e986a74054fb64c0f5134f2cc97f4643cd7699d2`.

BatteryLife Processed v11 contains only 23 XJTU Pickle members. That wrapper is
structurally unable to meet a 25-observed-event gate and is therefore excluded
from primary qualification without reading any member. It cannot be combined
with the first-party 55-cell archive as if the two representations were
independent sources.

## Consequences fixed before qualification

- All 55 first-party cells and all six batches travel together as one family.
- XJTU remains a holdout reserve; it cannot be moved into development after
  outcomes are seen.
- The raw one-based cycle index is the only candidate operating coordinate.
- A capacity observation can come only from an actually observed full/test-
  capacity discharge cycle whose raw description and trace pass a separately
  frozen schema rule.
- Interpolation, extrapolation, smoothing, monotonic repair, imported
  `summary.cycle_life`, and author-generated degradation trajectories are
  forbidden.
- Exact cycle 100 must have a qualifying observed capacity. If the sparse
  diagnostic schedule does not observe p100, the cell is not at risk; a nearby
  RPT cannot be relabelled as p100.
- The unchanged family gate is at least 25 p100 at-risk cells and at least 25
  observed post-p100 L80 events. A failure will be preserved without lowering
  the threshold or switching to the 23-cell wrapper.
- Qualification may disclose only aggregate counts. Prefix input, individual
  truth, raw-to-opaque mapping, prediction commitment, and scoring must remain
  separate process-custody stages.

## Prior-exposure classification

The public paper shows aggregate degradation trajectories and describes all
cells as cycled to failure. Those facts are prior aggregate outcome exposure.
They do not reveal local individual V2 L80 labels, but they prevent any claim
that the source is externally blinded. If the source qualifies and is later
scored, it can support only a process-sealed, same-project holdout statement.

