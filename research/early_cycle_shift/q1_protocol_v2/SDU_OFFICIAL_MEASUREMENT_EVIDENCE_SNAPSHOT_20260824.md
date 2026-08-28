# SDU official measurement evidence snapshot — 2026-08-24

This is a dated evidence snapshot, not a retrospective preregistration.

## What the first-party sources establish

- The Zenodo v1 record describes 86 NMC532/graphite 2.4 Ah cells under 16 primary-use protocols.
- It states that diagnostic cycles were performed after every four operational cycles, while regular and diagnostic measurements were both recorded.
- The official repository's capacity-trajectory script selects `Cycle_Index % 5 == 1`, reads `Step_Index == 15`, and takes the final discharge-capacity value in that step.

## Scope boundary

The published script explicitly reads `Second_life_phase`. It does **not** establish that the same modulo offset or Step 15 mapping applies to `Primary_use_phase`. Therefore, the local primary-use schedule/step structure must be audited before any A9 diagnostic-capacity endpoint is frozen. The audit cannot change A8, add a source family, train a model, or score a holdout.

Sources:

- https://zenodo.org/records/14859405
- https://github.com/wshuquan/Deep_sorting_of_reused_batteries/tree/b34b0efb8daa53183bb1e18131a6dd93c002a42e
- https://raw.githubusercontent.com/wshuquan/Deep_sorting_of_reused_batteries/b34b0efb8daa53183bb1e18131a6dd93c002a42e/Feature_engineering/3_capa_trajectory_extraction.py
