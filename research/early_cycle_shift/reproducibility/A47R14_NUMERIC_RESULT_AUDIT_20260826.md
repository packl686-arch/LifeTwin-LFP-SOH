# A47R14 numeric result audit (2026-08-26)

The completed A47R14 aggregate was checked with the existing read-only finite-metric
validator, invoked against the R14 aggregate path. The validator returned `audit_status:
passed`: every complete source-by-model unit has finite critical metrics and paired OOF
rows; the two NA units have structured reasons. This is an engineering contract result,
not a scientific validity or Q1 result.

Validation command:

```text
.\\.venv\\Scripts\\python.exe -c "from pathlib import Path; from scripts.validate_a47r13_result import audit_aggregate; print(audit_aggregate(Path('research/early_cycle_shift/q1_v2_outputs/a47r14_source_within_finite_metric_diagnostic_a1/aggregate_source_within_censor_aware.json')))"
```

The raw aggregate and complete marker remain immutable. Its sidecar schema name says
A47R9 because the writer is reused; this is documented in the boundary notice and does
not change the R14 run identity.
