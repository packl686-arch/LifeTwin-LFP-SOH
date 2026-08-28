# Stanford formation information known before local numeric outcome access

**Recorded:** 2026-08-23 (China Standard Time)  
**Source family:** `STANFORD_FORMATION_NMC`  
**Evidence role:** prospective development candidate  
**Numeric boundary at this record:** no Stanford archive member, Pickle
object, cycle number, capacity value, individual L80, or individual lifetime
was opened.

## Authoritative activity and versions

The first-party paper reports 186 single-layer pouch cells with SC-NMC532 /
artificial-graphite chemistry, 0.24 Ah nominal capacity, 62 formation protocols,
three replicates per protocol, and a shared 30 degrees C cycling-ageing
condition. It defines published cycle life using the 3C/4 ageing-cycle
discharge capacity at 80% of its initial value. The paper exposes only aggregate
outcome information to this project, including an approximate 400--1,300-cycle
range.

The official `data.matr.io/8` page is CC BY-NC 4.0 and exposes two transport
objects: the 3,254,154,716-byte 2024-07-31 `data.tar.gz` and the
15,639,357,254-byte 2025-03-03 `data_03032025.tgz`. The official record says
the release contains raw formation data and BEEP-structured ageing data. A
partial 18,079,744-byte download of the original archive exists, but no member
was listed or opened.

BatteryLife Processed v11 offers two wrappers for the same activity:
`Stanford.zip` with 41 advertised cells and `Stanford_2.zip` with 181 advertised
cells. Neither wrapper is an independent family. The 186/181/41 mapping and the
reason for exclusions are not yet authoritative.

## Metadata conflicts that must not be silently harmonised

The BatteryLife README for the 41-cell wrapper calls the cells 18650 cylinders,
while its cited paper describes 0.24 Ah single-layer pouch cells. The inspected
BatteryLife preprocessor likewise writes `form_factor='pouch'`. The README's
form-factor statement is therefore not accepted as authoritative.

The same preprocessor resets cycle indices, removes an early cycle, and builds
its published `cycle_number` from processed BEEP data. Any qualification of a
BatteryLife wrapper must call this a standardized post-processing coordinate,
not an untouched raw Maccor operation count. It must preserve the stored
coordinate exactly and cannot sort, fill, or renumber it again.

The first-party analysis repository notes that some cells with testing failures
were not included in shared analysis data and provides helpers for cells that
successfully reached end of life. This creates a possible outcome-dependent
subset boundary for the 41-cell wrapper. Passing a numerical 25/25 count would
not by itself resolve that selection bias.

## Frozen implications for the next audit

- The 41-cell wrapper may be used only as a development representation after
  exact-byte, member-identity, static-Pickle, coordinate, capacity, and rights
  rules are frozen.
- It cannot establish a censoring-representative source unless its mapping and
  exclusion mechanism are resolved; otherwise it is labelled an
  outcome-selected development sensitivity source.
- The 181-cell or official raw/structured release remains the preferred source
  for the final Q1 analysis. Results from 41, 181, and 186 representations may
  never be pooled as extra cells without an authoritative identity crosswalk.
- Imported cycle-life summaries are forbidden. L80 must be derived from
  qualifying stored cycle-level capacity observations using the frozen p100
  endpoint.
- The source remains development-only because published aggregate outcomes and
  analysis code have already been seen.
- Upstream CC BY-NC 4.0 restrictions remain controlling even if a downstream
  processed wrapper advertises a broader license. No raw or processed member is
  included in a public reproducibility package.

