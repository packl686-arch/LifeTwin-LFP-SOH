# LifeTwin Q1 V2 current source gate

Status time: 2026-08-23 23:32 +08:00

The frozen V2 source gate is **not passed**.

| Role | Required | Qualified now | Families |
|---|---:|---:|---|
| Development | 4 | 3 | MATR, ISU-ILCC, Michigan |
| Untouched holdout | 2 | 1 | Tongji process-sealed internal holdout |
| Total publication target | 7–8 | 4 | three development plus one holdout |

Michigan is the first newly qualified family under the post-V1 protocol. Its
exact 40-cell BatteryLife v11 snapshot produced 40 p100 at-risk cells and 40
observed post-p100 L80 events under the pre-numeric 25/25 gate. The stored
processed cycle coordinate is not asserted to be an untouched raw Maccor
operation count and remains a separate measurement class.

The exact 41-member BatteryLife Stanford wrapper passed its byte and
central-directory checks, but it failed the representation gate before
deserialization. It is an unresolved 41-of-186 subset, the 186/181/41
exclusion crosswalk is not authoritative, and outcome-dependent selection
cannot be ruled out. No numeric value was opened. The 181-cell processed
representation has a resumable partial download and remains the preferred
Stanford development candidate; the three representations can never count as
separate families.

NASA remains failed at 7 p100 at-risk cells and 3 events. The small Farasis RPT
package has 123 workbooks, but its RPT number is not itself the exact p100 cycle
coordinate: RPT periods vary by cell type, and the paper uses equivalent-full-
cycle interpolation for early features. Because V2 forbids interpolation and
requires the exact landmark, the RPT-only representation does not count. The
author-provided workbook containing life labels remains unopened and forbidden.
Farasis can be reconsidered only with the raw cycle/throughput representation or
an outcome-free, prospectively frozen exact-coordinate mapping.

The pinned BatteryLife v11 XJTU wrapper has only 23 members and therefore cannot
possibly meet a 25-event family gate. This is a structural count finding, not a
numeric outcome result. The official first-party XJTU record contains 55 cells;
its exact raw archive is being acquired without member access and remains a
prospective untouched-holdout reserve.

The next scientific priority is one additional event-bearing development family
and one additional untouched holdout, followed by enough breadth to reach seven
or eight total families. Model training, prediction commitment, Tongji truth
opening, and scoring remain No-Go.
