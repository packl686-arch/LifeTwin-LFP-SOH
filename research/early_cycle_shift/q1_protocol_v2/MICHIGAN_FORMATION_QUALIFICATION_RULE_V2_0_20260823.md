# Michigan 40-cell formation source rule — LifeTwin Q1 V2.0

Status: frozen before any Michigan Pickle object, cycle number, capacity value,
or individual L80 outcome was deserialized or read.

## Purpose and evidence role

This rule governs the 40-cell `MICH.zip` representation in BatteryLife
Processed v11. The underlying experiment is the University of Michigan fast
formation study (Deep Blue Data DOI `10.7302/pa3f-4w30`; Joule DOI
`10.1016/j.joule.2021.09.015`). It is a development-only source family and can
never become an untouched holdout in this project.

Before this freeze, the README, first-party study metadata, the archive central
directory, and the Pickle instruction structure were inspected. All 40 members
were protocol-4, used the same documented key set, and contained no global
reconstruction, reduce, build, persistence, extension, or object-construction
opcodes. No Pickle object was deserialized and no numeric cycle/capacity value
was read. Published aggregate statements about the original study were already
visible, so this source is not outcome-blind evidence.

## Frozen coordinate and capacity definition

The stored `cycle_number` is used exactly as published. It must be a positive,
unique integer and strictly increase in the stored list order. Missing cycles
are not filled, the list is not sorted, and list position is never substituted.
The coordinate is explicitly the BatteryLife v11 standardized post-cleaning
coordinate; equivalence to an untouched raw Maccor operation count is not
assumed. Results must therefore be stratified from raw-operation endpoints.

BatteryLife documents MICH as format 2: during discharge,
`discharge_capacity_in_Ah` grows from zero to a positive value. A qualifying
cycle capacity is the maximum of the complete stored array. The array must have
at least two values, every value must be numeric, finite, and nonnegative, and
the resulting capacity must be greater than 0 and at most 3.0 Ah. A failed
cycle stays failed: there is no interpolation, extrapolation, smoothing,
monotonic repair, charge-capacity fallback, or imported life-label fallback.

## Endpoint and qualification decision

Reference capacity is the median of qualifying stored cycles 1–10, with one
observation sufficient and a five-observation sensitivity flag. p100 is
primary and p50 secondary. A cell is at risk only when the exact landmark is
observed and no L80 crossing has appeared by that landmark. The event is the
first qualifying post-landmark stored cycle at or below 80% of reference;
otherwise the cell is right-censored at its last qualifying post-landmark
cycle.

Michigan passes as one development family only if p100 contains at least 25
at-risk cells and at least 25 observed post-p100 L80 events. Formation protocol
and temperature groups remain nested campaigns, never independent families.
The threshold cannot be lowered after inspection.

`MICH_EXP.zip` remains excluded under Amendment A3, and BatteryLife's imported
`Life labels.zip` remains forbidden. This rule alone does not authorize model
training, Tongji input access, Tongji truth access, or holdout scoring.

## Rights boundary

The first-party record is publicly deposited and both BatteryArchive and
BatteryLife specify citation duties, but the inspected BatteryLife v11 Zenodo
page did not name a dataset license. Raw and processed members therefore remain
non-redistributable project inputs. Only rules, code, aggregate counts, and
non-individual summaries may enter a candidate public package pending final
institutional rights review.
