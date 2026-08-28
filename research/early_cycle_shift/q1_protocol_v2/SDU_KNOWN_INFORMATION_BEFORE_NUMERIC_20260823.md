# SDU information known before local numeric outcome access

**Recorded:** 2026-08-23 (China Standard Time)  
**Source family:** `SDU_MULTI_STAGE_NMC`  
**Evidence role:** prospective development reserve under Amendment A2  
**Numeric boundary at this record:** no first-party CSV member, raw cycle,
capacity trace, individual L80, or imported life label was opened.

## First-party source

The Shandong University Zenodo record describes a 30-month experiment on 86
Lishen LR1865SZ NMC532/graphite cells with 2.4 Ah nominal capacity. During the
primary-use phase, cells were assigned to 16 protocols and cycled from new to
approximately 80% SOH. Diagnostic capacity/resistance cycles occurred every
four operating cycles. Cells then entered a standardized second-life phase to
approximately 50% SOH. Batteries originally labelled 61 and 62 are unavailable
because of test damage.

The API declares CC BY 4.0 and two exact transport objects:

- `Primary_use_phase.zip`: 2,694,002,794 bytes, MD5
  `15d94a62d47dd9036899889b3f36992d`;
- `Second_life_phase.zip`: 1,794,732,202 bytes, MD5
  `0ba11864d2c1017c84d96dfe578956fc`.

Both phases belong to one physical-cell source family. They cannot be counted
as two domains. The primary-use phase is the prospective LifeTwin development
candidate; the second-life phase may later support a distinct origin-at-80%
task but cannot be concatenated into the primary new-cell L80 endpoint.

## Why the BatteryLife processed wrapper is not primary evidence

The BatteryLife preprocessing source was inspected without opening `SDU.zip`.
It computes capacity from current/time but then applies battery-specific,
capacity-dependent hard-coded deletions; replaces diagnostic-cycle traces with
the nearest non-diagnostic cycle for most cells; and renumbers all surviving
cycles. Those transformations conflict with the frozen V2 prohibitions on
outcome-dependent repair, interpolation/substitution, and coordinate
renumbering.

Consequently, `SDU.zip` is not eligible for primary V2 qualification even if it
contains enough cells. The first-party raw `Primary_use_phase.zip` must be used.
The wrapper and raw archive are representations of the same source and can
never count separately.

## Consequences fixed before acquisition

- All 16 protocols and both lifecycle phases remain one family in every outer
  split.
- Raw `Battery_ID`, `Protocol_ID`, and the observed raw cycle coordinate must be
  preserved; missing IDs 61 and 62 remain missing.
- Cycle capacity must be recomputed directly from observed current and time
  under a source-specific rule frozen after a header/schema-only audit.
- Diagnostic cycles remain observed diagnostic cycles. They are not replaced
  by neighbours, and capacity-dependent hard-coded deletions are forbidden.
- Exact p100, median baseline capacity from raw cycles 1--10, observed L80, and
  right censoring follow the unchanged V2 endpoint. No approximate 80% stop or
  published lifecycle label substitutes for an observed crossing.
- The unchanged 25 p100-at-risk / 25 post-p100-event gate applies. The aggregate
  statement that cells reached approximately 80% was already public and is
  disclosed; the source is development-only, not an outcome-blind holdout.
- Raw files are not redistributed in the paper package despite CC BY 4.0; the
  package provides acquisition instructions, hashes, rules, code, and permitted
  aggregate summaries.

