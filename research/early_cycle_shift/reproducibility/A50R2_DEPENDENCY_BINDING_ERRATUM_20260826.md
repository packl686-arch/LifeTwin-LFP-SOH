# A50R2 dependency-binding erratum

The A50R2 run is retained as completed, but its original manifest binds the
runner and A50R2 data module without enumerating every transitive implementation
dependency used by the restricted reader and endpoint helpers.  This is an
engineering reproducibility limitation, not a scientific result.

The current canonical interpretation therefore treats A50R2 as a
post-result development sensitivity and does not promote it to a model-ready
or comparable source.  A future A50R3 (if needed) must bind the A50R1 reader,
`stanford_numeric_interval_a30.py` and
`interval_endpoint_left_truncation_a30.py` before payload access, and must fail
closed on any byte drift.  A50R2 itself is not rewritten.
