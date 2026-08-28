# A50 result boundary

This is a dated, post-result forward correction to the immutable A30 Stanford
numeric audit.  A50 treats non-finite optional temperature as covariate
missingness, retains invalid capacity records in an explicit ledger, and builds
the prefix from the first 100 valid discharge observations.  The coordinate is
an observation index, not physical cycle 100; the 186-to-181 selection boundary
remains unresolved.

A50 is development-only and source-specific.  It does not use BatteryLife
train/validation/test labels, does not train or select a model, does not access
Tongji or any holdout truth, and cannot increase the current comparable,
model-ready, or holdout counts.  Tests and hashes establish implementation
traceability only; they are not battery-science evidence.

The A30 output remains immutable and is not rewritten as an A50 result.  A50
must be interpreted only through its own terminal `COMPLETE.json` or
`FAILED.json` and manifest.
