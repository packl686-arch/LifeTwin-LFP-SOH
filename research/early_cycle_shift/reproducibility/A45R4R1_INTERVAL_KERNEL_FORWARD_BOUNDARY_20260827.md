# A45R4R1 interval-kernel forward boundary — 2026-08-27

This is an append-only engineering boundary note.  `A45R4R1` is a
post-result, non-current candidate and has not read project data, trained a
model, generated predictions, or opened Tongji.  The current scientific state
remains **A44R2** with current comparable families = 0, model-ready families =
0, and interval holdout families = 0.

The candidate fixes two mathematical contracts before any future source run:

1. finite grid rates cover `[edge_i, edge_{i+1})`, while a separate overflow
   rate starts at exactly the final edge; and
2. delayed-entry events permit `L < E < R` and use
   `[S(max(L,E)) - S(R)] / S(E)`.  Events with `E >= R` and right-censor rows
   with `C < E` fail closed.

The implementation and synthetic tests are bound by
`PROTOCOL_V2_1_AMENDMENT_A45R4R1_INTERVAL_KERNEL_FORWARD_FIX_20260827.json`.
The engineering receipt records 16 focused tests and a clean Ruff check.  A
test pass is not a source qualification, endpoint result, model result, LODO
score, holdout result, or Q1 claim.

The preceding A45R3/A45R4 candidate files remain immutable historical
artifacts; this note does not advance any current pointer or training status.
