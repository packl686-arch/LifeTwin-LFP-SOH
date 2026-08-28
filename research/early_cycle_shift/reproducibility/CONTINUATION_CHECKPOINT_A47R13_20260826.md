# LifeTwin continuation checkpoint — 2026-08-26

## Current scientific state (authoritative)

- Effective main protocol: A44R2 source-comparability audit state.
- Current analysis-eligible comparable development families: 0.
- Current model-ready development families: 0.
- Interval internal holdout families: 0.
- Latest current-pointer execution: A44R1 source-comparability audit.
- A47R13 is non-current, post-result, source-within exploratory diagnosis only.

## Newly completed diagnostic

A47R13 used the already audited MATR, ISU and Michigan development releases with
delayed-entry interval-AFT scoring and paired cell-wise 5×5 OOF. It produced:

| Family | At risk | Events | Censored | Lognormal ΔNLL | Weibull ΔNLL |
|---|---:|---:|---:|---:|---:|
| MATR | 134 | 83 | 51 | -0.4733 | -0.5461 |
| ISU | 189 | 174 | 15 | -0.7905 | -0.7564 |
| Michigan | 40 | 40 | 0 | +0.1732 | NA |

The values are paired within-family diagnostics only. They cannot be ranked
across families because A44R2/A49 found non-interchangeable measurement,
coordinate, inspection frequency and delayed-entry processes. The Michigan
Weibull cell is NA because no finite inner NLL candidate passed; it is not a
zero effect or a successful baseline.

## Preserved failures and D:\\LFPData boundary

A47R7–A47R12 failed artifacts remain immutable and are listed in the A47R13
boundary notice. D:\\LFPData has been used for outcome-free inventory/identity/
structure audits and the Stanford processed-181 sensitivity (A50R2); no D:
data have entered current model training, LODO, Tongji scoring or a holdout
claim. A50R2 remains a zero scientific-increment processing-rule sensitivity.

## Next scientific work

Before any manuscript upgrade, the project still needs a pre-result A47-style
lock with strict source identity, finite-metric gates, high-level group splits,
common observation/measurement estimands, survival baselines that correctly
handle interval censoring, and at least one genuinely untouched holdout. Until
those are complete, the paper should present A47R13 only as a reproducible
failure-mode/feasibility diagnostic and retain the JCR-Q1 status as not ready.
