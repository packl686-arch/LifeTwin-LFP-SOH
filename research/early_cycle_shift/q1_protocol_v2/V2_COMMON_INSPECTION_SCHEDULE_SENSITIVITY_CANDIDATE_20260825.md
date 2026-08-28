# V2 common inspection-schedule sensitivity candidate

**Frozen:** 2026-08-25 02:33:12 CST, before any A35R1 Michigan, MATR or ISU
recertification result.  
**Status:** candidate only; it authorizes no source execution, training, holdout
access or scoring.

The observed reason taxonomy can describe rows that exist, but it cannot by
itself reveal an unrecorded planned visit or distinguish that visit from early
termination. This candidate therefore fixes a common coarsening sensitivity
without pretending to reconstruct the original study schedule.

After p100, eligible inspections are assigned by coordinate alone to 50-unit
windows. Two frozen schedules use offsets 0 and 25. The last recorded eligible
inspection in each window is retained; an empty window remains missing. Capacity
and threshold values cannot select a retained row, and no interpolation,
extrapolation, smoothing or backward fill is allowed. Changing only capacities
must leave retained indexes unchanged.

The p100 risk set, sparse right-confirmation entry and all endpoint variants are
then rederived on each retained schedule. Delayed-entry likelihood remains
`[S(L)-S(R)]/S(E)` for events and `S(C)/S(E)` for censoring. Retained post-p100
schedule information never enters prefix features.

This sensitivity does not prove coarsening at random, recover planned schedules,
or distinguish missing visits from early termination. A stable direction is
required before any general cross-source claim. Instability or infeasibility
keeps the interpretation measurement-schedule-specific and the model-ready
count at zero. The candidate creates no scientific evidence and does not change
the current source or holdout counts.
