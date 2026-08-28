# V2.0 amendment A1: NASA prior-exposure correction

**Amendment ID:** `LIFETWIN_Q1_V2_0_A1_20260823`  
**Issued:** 2026-08-23T22:22:24+08:00  
**Base protocol bundle:**
`14ebc607c588bf18839ae0289d47db329eb8c9ffe2697a4cb27bde240a725b57`  
**Timing:** after the V2.0 hash receipt, before any numeric value was read from
the newly inventoried 34-identity NASA ageing MAT set or 28-cell NASA random-walk
MAT set.

## Correction

The V2.0 source-role CSV marked NASA numeric outcomes as unseen before freeze.
That statement was too broad. Repository evidence predating V2.0 shows that four
NASA cells (`B0005`, `B0006`, `B0007`, and `B0018`) had previously been converted
through third-party CSVs and used in retrospective V1--V3 trajectory experiments,
including post-outcome diagnostics.

The larger extracted MAT inventory is a different representation and had been
accessed only through file metadata, 128-byte headers, and `whosmat` before this
amendment. Nevertheless, the NASA source family as a whole is **prior-exposed
development evidence**, not outcome-naive evidence.

## Consequences

- NASA remains a prospective *qualification* candidate and a development family.
- NASA can never be a V2 holdout or confirmation source.
- New labels derived from the 34+28 local MAT cells may expand development
  evidence after qualification, but they cannot restore blinding.
- No source-count, endpoint, metric, success, or Tongji rule changes.
- The original V2.0 files and receipt are preserved unchanged. This amendment is
  a forward correction, not a rewritten freeze.

Evidence paths known at correction:

- `reports/nasa_evidence_weighted_moe_v3_development_2026-08-03.md`
- `src/lifetwin/experiments/nasa_evidence_weighted_moe_v3.py`
- `src/lifetwin/experiments/nasa_v3_post_outcome_audit.py`
- `LATEST_RESEARCH_UPDATE_CN.md`

