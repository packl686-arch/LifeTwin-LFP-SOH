# A50R2 result boundary — processed Stanford-181 capacity-only sensitivity

Status: `completed`, run `STANFORD_NUMERIC_CAPACITY_ONLY_V2_1_A50R2_A1`.

This is a post-result, development-only sensitivity analysis on the processed
181-member Stanford cohort read from `D:/LFPData/.../Stanford_2.zip`.  It is
not a physical-cycle L80 result, not a comparable source family, not a LODO
fold, and not a holdout or external-validation result.  The current scientific
pointer remains A44R2 (`current comparable=0`, `model-ready=0`, `interval
holdout=0`).

## What the rule changed

A50R2 keeps an observation when its `discharge_capacity_in_Ah` contains a
finite, positive maximum no greater than twice the nominal capacity.  Current,
voltage, charge, time, temperature and internal-resistance fields are recorded
as QC metadata and cannot delete a capacity observation.  The coordinate is a
processed valid-discharge-observation index, not a physical cycle number.

The primary A50R2 flow is 181 total → 181 at risk → 181 observation-defined
interval events → 0 right-censored.  Ninety-two members have at least one
invalid capacity record in the ledger; non-capacity QC issues are retained as
metadata (they do not remove capacity observations).  These counts describe a
processed-cohort sensitivity and must not be interpreted as “181 physical L80
events” or as evidence of no censoring in a target population.

## Paired interpretation with A50R1

A50R1 remains immutable and is interpreted only through
`A50R1_RESULT_ERRATUM_20260826.{json,md}`.  Its 181/181 flow is a strict
multi-channel complete-record sensitivity because current/voltage/charge/time
validity was allowed to remove capacity observations.  A50R2 is a forward,
post-result capacity-only correction.  Both versions are retained and reported
side by side; neither is selected because it gives a more attractive metric.

Both runs performed restricted built-in Pickle deserialization and exported
anonymous per-cell prefix/endpoint rows.  They did not use third-party
BatteryLife split labels, did not open Tongji, and did not train, tune, predict,
score, or alter any current source-gate pointer.

## Remaining limitations

The 186→181 processed-cohort selection boundary is unresolved.  The processed
observation index is not proven equivalent to physical cycle 100, and planned
inspection schedule/CAR/common-schedule sensitivity is not established.
Therefore A50R2 contributes zero current comparable, model-ready, holdout, or
external-validation evidence.  The raw result's provisional support flag is a
diagnostic field only and is not a current family-count increment.

