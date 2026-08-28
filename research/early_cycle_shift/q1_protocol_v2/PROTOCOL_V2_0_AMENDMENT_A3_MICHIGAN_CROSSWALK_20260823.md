# V2.0 amendment A3: Michigan processed-representation crosswalk correction

**Amendment ID:** `LIFETWIN_Q1_V2_0_A3_20260823`  
**Issued:** 2026-08-23 22:45:08 +08:00  
**Timing:** after A2 and README-only access; before any `MICH.zip` or
`MICH_EXP.zip` member listing, extraction, deserialization, cycle value, or
capacity outcome access

## Correction

A2 registered the University of Michigan source family using first-party
Battery Archive study descriptions: one 31-cell stress/expansion study and one
40-cell formation study. The pinned BatteryLife v11 `READMEs.zip` was then read.
It maps `MICH.zip` to 40 formation-study cells but describes `MICH_EXP.zip` as
only 12 cells. That 12-cell processed representation cannot be assumed to be a
complete or identity-resolved representation of the 31-cell study.

The earlier shorthand linking the two processed ZIP names directly to the
31+40 underlying study counts is therefore withdrawn prospectively, not
silently rewritten.

## Frozen consequence

- `MICH.zip` (expected MD5 `cc34ea7ed8edc6419cb30757548ca3da`) is the only
  Michigan processed representation eligible for the next qualification pass.
  It represents the 40-cell formation campaign.
- `MICH_EXP.zip` (expected MD5 `e267051a90f0fc02f8e6701b9f3ecc58`)
  is excluded from the primary gate until an authoritative cell-level
  crosswalk proves what the 12 records represent and what happened to the
  remaining underlying study cells.
- Both still belong to one University of Michigan source family. The 12-cell
  package can never become an independent source.
- `Life labels.zip` remains forbidden. L80 must be rederived from cycle-level
  capacities under the unchanged V2 endpoint.

No endpoint, p100 landmark, 25/25 gate, source-level estimand, holdout role,
Tongji boundary, or training authorization changes. This amendment corrects a
representation crosswalk before outcome access.
