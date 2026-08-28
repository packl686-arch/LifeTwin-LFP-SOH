# Erratum: Week-13 robustness replay failure timing and provenance

The original `FORMAL_ROBUSTNESS_REPLAY_FAILURE_20260826.json` is retained
unchanged, but its rounded `12:00:00`/`12:00:01` timestamps are not supported by
an execution receipt.  They must not be read as measured start and end times.

The canonical interpretation is:

- the 2026-08-26 replay attempt terminated `failed_closed` with exit code 1;
- the observed failure was a `KeyError` at
  `('MATR_A123_FASTCHARGE', 'MATR_SEVERSON_FASTCHARGE_2019', 50)`;
- `sealed_holdout_opened=false` and no model-fit/reselection artifact was
  produced; the code path was a fixed-predictor load path;
- exact command, process timestamps and complete console capture were not
  retained, so `started_at` and `ended_at` are `unknown`, not estimated;
- the historical 2026-08-23 `robustness_v1` output remains immutable and is not
  replaced by this failed replay.

The canonical machine-readable interpretation is
`FORMAL_ROBUSTNESS_REPLAY_FAILURE_CANONICAL_20260826.json`.  Its input hashes
are the preserved authorization/robustness files, and its console-tail hash is
only a hash of the two observed terminal lines; it is not a substitute for a
full console transcript.

