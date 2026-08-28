# A53R2 D:\\LFPData MATLAB header inventory

A53R2 is an outcome-free candidate screen. MATLAB `whos('-file', ...)` was
used only to read variable names, shape/class metadata and byte counts. No
table cell, struct field, physical-cell identity, capacity, lifetime, L80,
censoring, label or feature value was evaluated or exported.

## Header observations

| candidate | header-level observations | bounded interpretation |
|---|---|---|
| `2018-02-20_batchdata_updated_struct_errorcorrect.mat` | `batch` `[1 47]` `struct`; `batch_date` `[1 10]` `char` | 47 batch-structure entries, not a cell count |
| `2018-04-03_varcharge_batchdata_updated_struct_errorcorrect.mat` | `batch` `[1 2]` `struct`; `batch_date` `[1 20]` `char` | 2 batch-structure entries, not a cell count |
| `initialdata_all.mat` | 8 `table` variables named for charge conditions | table names reveal protocol labels only; row/cell counts are not established |
| `finaldata_4.mat` | `final_4C` `table` | table presence only; no row/cell count |
| `finaldata_6and8.mat` | `final_6C`, `final_8C` `table` | table presence only; no row/cell count |

The two struct headers expose 49 batch entries and the remaining files expose
11 top-level table variables. Neither quantity is a physical-cell count, an
event count, or a qualification denominator. The names suggest that this is a
multi-condition battery-data candidate, but measurement construct, coordinate,
identity mapping, reference capacity and follow-up are still unverified.

## Evidence boundary and next action

All scientific increments are zero (`source_family=0`, `comparable=0`,
`model_ready=0`, `holdout=0`). The candidate remains development-only and
unqualified. A future numeric route must first freeze an outcome-free MATLAB
table/struct schema and physical-cell crosswalk, then separately define a
capacity-only endpoint and its observation coordinate. It must not infer cell
or event counts from the header shapes or table names.

A53R1's `[]` table-shape parser failure is retained in
`research/early_cycle_shift/reproducibility/A53R1_A1_FAILURE_20260826.json`.
A53R2 is the append-only correction and does not rewrite A53 or A53R1.
No D-drive object enters current V2 training, LODO or holdout scoring.
