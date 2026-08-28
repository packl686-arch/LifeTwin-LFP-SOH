# Known information at the Michigan source-rule freeze

Freeze time: 2026-08-23 22:58 +08:00

Known before numeric access:

- BatteryLife v11 identifies `MICH.zip` as 40 NMC111/graphite pouch cells with
  2.36 Ah nominal capacity, two formation protocols, and cycling at 25°C and
  45°C.
- The first-party Deep Blue record identifies the same 40-cell fast-formation
  study and states that cycling continued well beyond common early landmarks.
- The original paper's public text exposes aggregate/qualitative lifetime
  comparisons and uses a 70% EOL analysis. This makes Michigan prior-exposed
  development evidence, not an outcome-blind holdout. The LifeTwin endpoint is
  separately frozen at observed L80 with right censoring.
- BatteryLife's preprocessing code selects the source's 1C-like cycling records,
  drops two documented problematic early records, and publishes a standardized
  `cycle_number`. That code also contains a set-based reindexing step, so
  LifeTwin preserves the published stored coordinate exactly and does not claim
  it is an untouched raw operation counter.
- The archive SHA-256 is
  `cc1108acd1ffa6a1a5da5916ceb216da16cdcc0c01d19ff79dfbd932e539fdee`.
  Its central directory contains exactly 40 Pickle members under `MICH/`.
- A full static scan of all 40 Pickle instruction streams found protocol 4,
  identical documented key sets, and no global reconstruction, reduce, build,
  persistence, extension, or object-construction opcodes. The scan did not
  deserialize objects or emit numeric values.
- No Michigan cycle number, capacity value, individual L80 value, or imported
  BatteryLife life label had been read locally at freeze time.

Not known at freeze:

- the number of cells at risk at p100 under the frozen LifeTwin L80 rule;
- the number of observed post-p100 L80 events;
- whether any member fails the strict numeric/cycle-quality gates;
- whether the family passes the unchanged 25-at-risk / 25-event rule.

The next permitted action is a single immutable development qualification run
against the exact archive. Formal model training and all Tongji scoring remain
No-Go.
