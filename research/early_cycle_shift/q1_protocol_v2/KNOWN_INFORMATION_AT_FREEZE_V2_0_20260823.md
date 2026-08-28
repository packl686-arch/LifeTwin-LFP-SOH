# Known information at the V2.0 freeze

**Freeze time:** 2026-08-23T22:17:26+08:00  
**Status:** prospective for all newly qualified numeric outcomes; post-result with
respect to V1.

## Results already seen

- V1 used two development families: MATR and ISU-ILCC.
- The V1 joint risk score was constant in 20/20 primary cells of the analysis
  grid, so H1 was not estimable.
- V1 H2 was not supported; at p100 the joint score was worse than
  uncertainty-only on the frozen development analysis.
- Nominal 90% development intervals were substantially under-covered.
- V1 point-risk/AURC excluded right-censored rows.
- Aggregate qualification counts and gate outcomes were already known for MATR,
  ISU-ILCC, HUST, SNL, and Tongji. These facts cannot be made blind again.
- SNL and HUST failed the earlier 25-event primary scoring gate. This protocol
  does not lower that gate to admit them.

## Data documentation seen, but numeric cell outcomes not opened in this V2 branch

- File and README metadata for the NASA Ames ageing and random-walk collections
  under `D:\LFPData`.
- File and README metadata for Oxford Battery Degradation Dataset 1.
- File names for the local CALCE A123 OCV/dynamic-profile data. These are not a
  lifetime cohort and are excluded from the lifetime benchmark.
- Official metadata for prospective RWTH, Stanford, CALCE lifetime, and XJTU
  candidates.

## Holdout boundary at freeze

- Tongji outcome-free model input: not opened.
- Tongji individual truth: not opened.
- Tongji scoring: not run.
- RWTH numeric raw files: not locally present and not opened.
- No holdout may be called externally blinded. Tongji is a same-project,
  process-sealed internal holdout.

## Why this disclosure matters

V2 is a result-driven scientific redesign motivated by the V1 failure modes. It
is prospective only for data and outcomes not yet opened under V2. MATR and ISU
remain development evidence and can never become V2 confirmation sources.

