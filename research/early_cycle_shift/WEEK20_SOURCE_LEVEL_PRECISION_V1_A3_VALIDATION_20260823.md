# Week 20 Source-Level Precision V1 A3 Validation

**Date:** 2026-08-23  
**Canonical directory:** `week20_outputs/source_level_precision_v1_a3/`  
**Analysis role:** prospective design sensitivity; not empirical battery evidence

## Checks

- 60 scenario rows = 3 true deltas × 4 between-family SD values × 5 holdout-family counts;
- 20,000 Monte Carlo replicates per scenario, master seed 20260823;
- two-sided source-level Student-t interval with `df = n_families - 1`;
- summary assertions: new source opened=false; Tongji input/truth/scored=false;
- PNG was opened at original resolution: labels and annotated cells were readable, with no clipping;
- independent rebuild: 6 files versus 6 files, differing path/hash records=0.

## Attempt lineage

- A1: failed when Tk GUI backend could not initialize in the headless runtime;
- A2: numerically complete, but SVG/PDF creation metadata prevented byte determinism;
- A3: fixed only vector-document metadata; scenario numbers and interpretation were unchanged.

## Boundary

The simulation assumes illustrative heterogeneity and within-family error rather than estimating them from
new data. It shows why two holdout families can be statistically weak; it is not a formal final sample-size
calculation and does not close any JCR Q1 scientific P0.
