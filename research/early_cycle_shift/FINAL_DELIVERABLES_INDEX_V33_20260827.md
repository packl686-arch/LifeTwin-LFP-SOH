# LifeTwin current deliverables index V33 — 2026-08-27

## Governing scientific state

A44R2 remains current: current comparable development families = 0,
model-ready development families = 0, interval holdout families = 0. No current
V2 pooled/LODO or Tongji truth score exists.

## New observation-process diagnostics

- A54 synthetic mechanism index:
  `reproducibility/A54_SYNTHETIC_INSPECTION_SCHEDULE_RESULT_INDEX_20260827.json`
- A55R2 source-specific endpoint-coarsening index:
  `reproducibility/A55R2_SOURCE_SPECIFIC_COARSENING_RESULT_INDEX_20260827.json`
- Current post-A44R2 interpretation:
  `reproducibility/POST_A44R2_DIAGNOSTIC_EVIDENCE_ADDENDUM_R5_20260827.md`
- Updated audit manuscript receipt:
  `reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R13_20260827.json`

A54 shows synthetically that raw interval NLL changes with inspection width.
A55R2 shows within each exposed development source that a fixed numeric
coarsening changes interval widths and delayed-entry geometry. Neither establishes
a common physical schedule, model performance, LODO, or external validation.

## Failure lineage retained

- A55 failed closed when a coarse right-censor visit fell before delayed entry.
- A55R1 failed before `RUN_STARTED` on a direct-CLI import error and read no
  endpoint semantics.
- A55R2 completed under an append-only runner correction and unchanged
  scientific boundary.

## Release boundary

The intended local successor is manifest R32 with deterministic archive R25. It
may claim `release_closure=closed_archived_release` only after the archive contains
the updated manuscript and A54/A55R2 evidence and the independent path/hash/member
validator passes. The candidate remains unpublished, has no citable DOI, and the
clean-clone replay remains not run.
