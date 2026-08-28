# Development p100 left-truncation recertification input plan

**Evidence role:** read-only planning inventory, generated 2026-08-24 22:54 CST.  
**Not an effective protocol; no recertification was implemented or run.**  
**Current corrected endpoint model-ready development families: 0; interval holdouts: 0.**

This inventory answers one narrow question: for Michigan, MATR, and ISU-ILCC,
can the generic p100 left-truncation defect be corrected from already released
development rows, or must the previously opened development source be read
again? It does not open Tongji, RWTH, any other holdout, or any raw archive, and
it does not touch A34 or a current-state pointer.

## Bottom line

| Source | Existing cell-level endpoint rows | Plain IDs? | Full visit sequence already released? | Formal all-variant correction without raw reread? |
|---|---:|---:|---:|---:|
| Michigan | 40 | yes | yes, 19,895 rows (19,881 eligible) | **yes** |
| MATR | 135 | yes | only positions 1–100 for 134 cells | **no** |
| ISU-ILCC | 251 | yes | no compatible sparse-RPT visit release | **no** |

All three existing endpoint tables are historical, post-result development
artifacts and are not current model inputs. None is anonymous: their local,
nonpublic rows contain `cell_id` or `physical_cell_id`. A future release should
replace that identity in endpoint rows with a protocol-salted anonymous key.

## Why the old endpoint rows are insufficient

The defect is about **who belongs in the p100 risk set**. For each endpoint
variant, a cell must be excluded if its first observation-defined event begins
before p100, even if capacity later rises above the threshold. A derived A5–A7
endpoint row generally records the chosen event/censor interval, not the full
ordered observations needed to prove that no earlier event occurred.

The future flow must assign every physical cell to exactly one terminal reason:

`semantic QC fail → prefix incomplete → reference incomplete → landmark unavailable/ambiguous → crossing before p100 → crossing at p100 → p100 not above without a confirmed event → no post-p100 follow-up → at risk`

For every source and every variant:

1. total cells must equal the sum of mutually exclusive terminal reasons;
2. `at risk = interval event + right censored`;
3. stage denominators must never increase;
4. historical files stay unchanged and the new run uses a new path and run ID.

## Michigan: forward conversion from released development rows

The complete visit table already exists at
`michigan_formation_qualification_v2_a1/capacity_observations_development_only.csv`
(SHA-256 `016c2f81…946bebe`). Its columns are cell ID, stored cycle number,
eligibility/reason, published capacity and sample count. A structural-only audit
found 40 unique cells; all 40 have unique eligible coordinates, exact positions
1–100, exact p100, and post-p100 follow-up. The smallest post-p100 observation
count is 325.

Therefore all four variants—first crossing at 80%, persistence-confirmed 80%,
79%, and 81%—can be mechanically recomputed without reopening the Michigan
Pickle archive. The main reference remains the median of exact eligible
positions 1–10, now requiring 10/10 observations. A nominal 2.36 Ah reference
sensitivity is also mechanically possible because that nominal value was
locked in the pre-existing source provenance before this inventory.

The future result must still say **post-result mechanical development
correction**, not prospective confirmation.

## MATR: prefix rows help diagnose, but cannot close the formal run

The historical endpoint table has 135 physical cells (SHA-256
`824ab5fd…b77ded0`) but contains no visit sequence. A separate p100 prefix
release (SHA-256 `b6356105…c59ec`) contains a complete 1–100 grid for 134 cells.
That table can diagnose pre-p100 primary/79%/81% crossings and persistence
events fully confirmed by position 100. It is **not** sufficient for a formal
all-variant correction because:

- the 135th ITT cell is absent;
- post-p100 visit-level capacities are absent;
- a persistence event starting at p100 may need the next observation for
  confirmation;
- the complete event interval and right-censor bound cannot be regenerated.

The formal correction must therefore reread all 140 hash-locked BEEP summary
segments using the existing 135-cell assignment and snapshot manifest. It must
retain the fixed nominal 1.1 Ah reference, all 135 cells, and the dense exact
p100 coordinate; it must not parse `cycles_interpolated` or introduce repair,
interpolation, or extrapolation. No separate alternative reference sensitivity
is currently frozen, so one must not be invented during execution.

## ISU-ILCC: paired raw development archives must be streamed again

The A7 table has 251 physical cells (SHA-256 `c61d88aa…70021c`) and preserves
A6/A7 derived variants, but not the ordered mapped RPT observations or the
variant-event coordinate for every excluded cell. The existing p100 feature
release is not a substitute: it contains raw-cycling features, while the current
endpoint is defined on sparse C/5 RPT capacity mapped to cycling position.

A formal correction must therefore stream the already verified Cycling and RPT
development archives again, conserve all 251 identities, and use the sparse
landmark rule: exact p100 above threshold, or a genuine pre/post pair above the
threshold. It must not manufacture p100, interpolate a crossing, or use imported
life labels. The rated 0.25 Ah reference remains the source rule; no alternative
reference sensitivity is currently frozen. Inspection-gap distributions must
remain visible because ISU intervals are much wider than dense-source intervals.

## Source × variant execution matrix

| Source | Primary 80 | Persistence 80 | 79 | 81 | Reference sensitivity |
|---|---|---|---|---|---|
| Michigan | released rows | released rows | released rows | released rows | nominal 2.36 Ah possible |
| MATR | raw BEEP reread | raw BEEP reread | raw BEEP reread | raw BEEP reread | not frozen; do not invent |
| ISU-ILCC | raw Cycling+RPT reread | raw Cycling+RPT reread | raw Cycling+RPT reread | raw Cycling+RPT reread | not frozen; do not invent |

“Released rows” means a future hash-locked transform of already published local
development rows. “Raw reread” means rereading only previously opened
development data after a new protocol and implementation lock—not accessing a
holdout.

## Recommended fixed order

1. Michigan: cheapest and fully row-convertible.
2. MATR: dense contract, but requires the verified 140-segment reread.
3. ISU-ILCC: paired large-archive streaming under the sparse-RPT contract.

Results from an earlier source must not change later thresholds, variants,
reference rules, or failure handling. A support-count pass will still not prove
measurement comparability. The model-ready count remains **0** until these new
source runs close and a separate, pre-model measurement-construct gate makes an
explicit decision.

The machine-readable companion is
`DEVELOPMENT_P100_LEFT_TRUNCATION_RECERTIFICATION_INPUT_PLAN_20260824.json`.
