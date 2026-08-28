# LifeTwin Q1 Protocol V2.1/A33 — Stanford module-entrypoint repair

Frozen: 2026-08-24 14:30:22 +08:00

Classification: **forward, post-result mechanical entrypoint repair**. This is
not a preregistration and does not hide the already-seen A30 diagnostic result.

## Why A33 exists

A32/A1 stopped at top-level import because direct-file execution could not
resolve the workspace `scripts` namespace. It stopped before `main()`, before
creating its output, and before reading Stanford archive bytes. The failed A32
run is permanently retained and will not be retried.

A33 changes only the execution entrypoint and run identity. It invokes a new
runner as a module, while reusing the immutable A32 positional scientific
engine. The A32 protocol, lock, tests, and failed output are not edited.

## Evidence already visible at freeze

A30 had completed diagnostically: 181 endpoint rows, zero prefix rows, and all
181 members excluded by its whole-sequence semantic gate. A30 remains
non-model-eligible. A32/A1 produced no numeric or endpoint result. Therefore
A33 is post-A30-result but pre-A33-archive-access.

## Scientific boundary

The intended 181-member identity ledger and position-preserving prefix/suffix
firewall are unchanged. A future support pass can add at most one provisional
development family and adds zero comparable families. Training, holdout
prediction commitment, and holdout scoring remain No-Go. Tests, hashes, and
atomic completion are engineering evidence only.
