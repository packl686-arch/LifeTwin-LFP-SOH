# SDU A8 raw-order Cycle_Index interval qualification

This is a post-A6-failure forward coordinate correction, not a reset first attempt.
- Execution: `completed`
- Scientific gate: `passed_support_gate`
- Physical cells: 86
- Test_Time resets: 29 members / 59 boundaries (audit-reconciled)
- Test_Time is stage-reset audit only; raw row order and nondecreasing Cycle_Index define the representation.
- Sixteen protocols remain one SDU development family.

| endpoint | at risk | interval events | right censored | support |
|---|---:|---:|---:|---|
| primary_80 | 66 | 66 | 0 | sufficient_25_25 |
| persistence_80 | 66 | 66 | 0 | sufficient_25_25 |
| threshold_79 | 67 | 67 | 0 | sufficient_25_25 |
| threshold_81 | 65 | 65 | 0 | sufficient_25_25 |

A1 and A6 remain failed and immutable. Support is not model performance, endpoint
robustness, independent confirmation, or external validation. Training and holdout
scoring remain closed until the complete source gate passes.
