# Robustness replay failure R2 (2026-08-26)

This append-only receipt records the failed reproduction invocation separately
from the immutable 2026-08-23 `robustness_v1` result. It is not a new
robustness result and it is not a scientific null finding.

- terminal status: `failed_closed_reproduction`, exit code `1`
- sealed holdout opened: `false`
- observed console tail (verbatim): `failed_closed` followed by
  `KeyError: ('MATR_A123_FASTCHARGE', 'MATR_SEVERSON_FASTCHARGE_2019', 50)`
- exact command, process start/end times, and complete traceback were not
  retained; they are intentionally recorded as unknown rather than guessed
- no model-fit/reselection artifact was produced; the code path was a
  fixed-predictor load path
- the two historical payload files were re-hashed read-only and remain byte
  unchanged (see the JSON receipt for SHA-256 and mtime evidence)

The old `FORMAL_ROBUSTNESS_REPLAY_FAILURE_20260826.json` and canonical
interpretation are retained as historical records; this R2 receipt is the
current failure-verification interpretation. The legacy robustness CLI must
fail fast on the existing `robustness_v1` directory. A genuine rerun requires
a new execution version and output directory.
