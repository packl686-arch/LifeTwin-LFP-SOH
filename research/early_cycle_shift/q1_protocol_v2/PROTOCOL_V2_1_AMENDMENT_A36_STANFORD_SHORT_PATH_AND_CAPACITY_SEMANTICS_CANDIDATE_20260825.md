# LifeTwin V2.1/A36 candidate: Stanford short-path and capacity semantics repair

**Created:** 2026-08-25 01:22:10 CST, after the immutable A34 `FAILED.json`
was available.  
**Status:** candidate only—no receipt, effective manifest, implementation lock,
execution, data access, or current-pointer update exists under A36.

This is a **post-result, development-only** mechanical and semantic repair
candidate. It does not retry A34, does not open the A34 ledger or endpoint
JSONL files, and does not read the Stanford archive. The 181-cell processed
cohort remains an ITT flow; support and measurement comparability remain
separate.

## What A34 did and did not establish

A34 ended with `FileNotFoundError` while its runner attempted to write the long
intermediate result filename. Reconstructing the path recorded in the formal
failure file gives **268 characters**, eight beyond the traditional Windows
`MAX_PATH=260` boundary. This is **consistent with, and most likely reflects, a
path-length failure**, but the exception and path length alone do not uniquely
prove that causal mechanism. Irrespective of the precise mechanical cause, the
computation failed before a result, manifest, and `COMPLETE.json` could form a
valid terminal package.

The zero-byte `prefix_position_100_development_only.jsonl` is only a failed
payload metadata fact. Its contents were not opened for this candidate, and it
is not evidence of zero eligible prefixes, zero events, zero support, or model
performance. Partial ledger and endpoint payloads are neither scientific
results nor reusable inputs. A34 remains **scientific gate not evaluated** and
adds zero support, comparable, or model-ready families.

The A34 run ID is permanently retired. A future run must use the new A36 run ID
and must never resume, retry, or reuse the A34 partial directory.

## Mechanical repair before any future payload access

The candidate fixes the future output directory to
`research/early_cycle_shift/q1_v2_outputs/s36a1` and permits only short payload
names (`pfx.jsonl`, `ep.jsonl`, `flow.json`, `report.md`, and terminal-control
files). At the current workspace root, the longest planned absolute path is 139
characters. Every actual future path must pass a fail-closed 240-character
preflight before a run reservation or source access.

A future effective protocol must first hash-lock the run-reservation
implementation and its negative tests. `RUN_STARTED.json` must be created
atomically before source/member access and must reject any previous reservation,
staging directory, terminal marker, or final directory for the same run ID. A
payload manifest binds every relative path, size, and SHA-256; the sole terminal
marker is written last. Adding, deleting, or changing a payload after terminal
publication must fail verification.

## Frozen interpretation of processed Stanford capacity

The pinned BatteryLife processor evidence establishes three distinctions that
A34 did not reach as a valid scientific result:

1. `temperature_in_C` is an optional covariate copied without imputation and is
   absent from BatteryLife's required model curve keys. Missing or nonnumeric
   temperature therefore does **not** invalidate a cell or its capacity
   endpoint. A36 performs no temperature imputation and does not authorize
   temperature as a model feature.
2. Zero entries in `discharge_capacity_in_Ah` are expected on charge/rest rows.
   An individual zero does not invalidate a cycle. At each original stored
   position, the observation-defined cycle capacity is the maximum of finite,
   nonnegative discharge-capacity values; a capacity-producing cycle requires a
   strictly positive maximum.
3. An empty array or nonpositive maximum is a missing qualified capacity
   inspection at that original position—not a zero-capacity failure event and
   not permission to delete the cell from the 181-member ITT ledger. Negative
   or nonfinite capacity values receive a position-level QC failure. Positions
   are never compacted, interpolated, smoothed, repaired monotonically, or
   backward-filled.

The reference remains the median of exact original positions 1–10 with 10/10
qualified observations. Prefix eligibility is determined only from identity,
static structure, and original positions 1–100. Post-p100 missingness, endpoint
crossing, recovery, or follow-up may change only the endpoint/flow ledger; it
must not change prefix membership, row order, bytes, or hash. Post-p100
charge/rest-only records are missing inspections, not threshold events.

## Evidence boundary

All 181 processed members remain in the flow ledger with one mutually exclusive
terminal reason per endpoint variant. The unresolved 186-to-181 selection
boundary remains explicit, and third-party BatteryLife train/validation/test
labels are not used.

Even a future complete A36 support pass would not establish measurement
comparability. This candidate adds zero support families and zero comparable
families. Training, prediction commitment, and holdout scoring remain No-Go;
the corrected model-ready development-family count remains 0 and the interval
holdout-family count remains 0. It creates no external, blinded, independent,
or JCR-Q1 evidence.

The adjacent JSON is the decision-bearing candidate. Its validator reads only
that candidate, the formal A34 failure, the immutable A34 runner, and the pinned
processor semantic evidence. It does not read A34 ledger/endpoint payloads or
any Stanford archive member.
