# Protocol V2.1 amendment A34: Stanford interrupted-run recovery

Frozen at **2026-08-24 20:42:00 CST**, after A30 closed as a diagnostic
scientific-gate failure, after A32 failed before archive access, and after the
A33 restricted process disappeared following its last observed anonymous
progress at 70/181. A33 created no `COMPLETE`, manifest, result, aggregate, or
release row. Its exact exit code and operating-system cause were not observed.

## Why A34 exists

A33 was not a completed scientific qualification and cannot be resumed or
retried under the same run ID. A34 is a forward, post-result mechanical
execution-recovery amendment. It authorizes exactly one fresh execution under
a new run ID while reusing the unchanged, hash-locked A32 positional
prefix/suffix scientific engine.

A34 is not a new scientific configuration or a second opportunity to change a
cohort, threshold, endpoint, feature, support gate, or reporting rule. It does
not erase the fact that up to 70 members were transiently processed inside the
failed restricted A33 process. No A33 aggregate or individual output was
visible when this amendment was frozen.

## Immutable scientific boundary

- Intended cohort: all 181 processed selected Stanford members proven by A26.
- Prefix eligibility: identity plus processed sequence positions 1--100 only.
- Post-position-100 values, element types, events, follow-up, or failures may
  not delete or mutate a prefix.
- Prefix and interval endpoint releases remain physically separate and may
  join only by salted anonymous hash.
- Object reconstruction, raw identity export, training, model selection, and
  holdout access remain forbidden.
- A support pass could add at most one **provisional** development family.
  Measurement comparability remains blocked, so comparable-family increment is
  zero under A34.

## Failure discipline

The A33 `FAILED.json` and `CLOSURE.md` hashes are part of this amendment. A34
may not read or resume any A33 partial state. It must write into a new output
directory and publish a completion marker last. If A34 is unexpectedly
interrupted, the A34 run fails closed and its run ID is not retried.

Tests, hashes, a successful recovery, or a completed computation remain
engineering evidence. Only the frozen aggregate support gate can establish
provisional support, and no result under A34 can establish cross-source
measurement comparability, model performance, holdout confirmation, or JCR Q1
readiness.
