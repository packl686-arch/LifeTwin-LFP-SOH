# A47R2 result boundary

`a47r2_interval_aft_baseline_comparison_20260826` completed a source-within-
family row-level OOF diagnostic on the three A35R1 development releases.  It
must be read as a post-result exploratory run, not as a pre-registered,
confirmatory or model-ready experiment: the effective A47R2 protocol still
declared `execution_authorized=false`, and the engineering receipt created
before execution did not cover the final runner bytes.

The run did not access Tongji or any holdout truth and did not change A44R2.
Its OOF rows are paired within each source and model, but source-family NLLs
must not be ranked across sources because A49 documents different measurement,
coordinate, inspection and delayed-entry constructs.  The available grouping
metadata remains cell-wise only; no campaign/protocol/batch generalisation is
established.

A47R3 is a new forward protocol.  It must implement fold-local missing-value
parameters and indicators, runtime protocol/code/environment/input hash checks,
paired failure propagation, explicit authorization, and the agreed
convergence/tie rules before any future execution can be considered stronger
than this exploratory result.
