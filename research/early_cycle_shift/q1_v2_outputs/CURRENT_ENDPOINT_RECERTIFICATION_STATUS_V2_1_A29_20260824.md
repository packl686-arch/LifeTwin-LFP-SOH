# Current endpoint recertification status — A29

Status time: 2026-08-24 12:46:30 CST.

The historical Michigan A5, MATR A6, and ISU A7 endpoint files remain unchanged
but are not current model-ready tables. A29 adds two requirements to A28's
left-truncation correction:

1. every source and endpoint variant must assign exactly one terminal reason in
   the frozen priority order;
2. both `total = exclusions + at_risk` and
   `at_risk = interval_event + right_censored` must hold, with non-increasing
   stage denominators.

Stanford A26/A1 has completed its 181-member static schema pass, but A29 has not
yet read any scalar value. Stanford position 100 is defined as processed
sequence position 100; `already_spent_cycles` cannot silently shift it.

Michigan, MATR, ISU-ILCC, and Stanford remain pending hash-bound all-variant
recertification. The current model-ready endpoint-family count is **0**.
Training and holdout scoring remain closed.
