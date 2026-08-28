# A50R1 result erratum

A50R1 completed the restricted numeric read of the pinned 181-member archive.
Its 181/181 at-risk and 181/181 interval-event counts are **strict complete-
record sensitivity output only**.  The implementation required finite,
length-matched current, voltage, charge, discharge and time arrays before
retaining a capacity observation.  That selection rule was not the intended
capacity-only primary correction and must not be used to claim Stanford support
or cross-source comparability.

The run did perform restricted built-in Pickle deserialization and wrote
anonymized per-cell prefix and endpoint rows.  It did not reconstruct arbitrary
globals/classes, expose raw cell IDs/member paths, train a model, score a
holdout, or access Tongji.  A50R1 is superseded by the A50R2 capacity-only rule;
the original result and hashes remain immutable.
