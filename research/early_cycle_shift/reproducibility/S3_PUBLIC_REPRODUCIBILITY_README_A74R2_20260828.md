# LifeTwin S3 reproducibility candidate (A74R2)

## What this candidate reproduces

The package performs two fail-closed checks:

1. It recomputes the complete A74 same-pair attribution, eight-margin
   sensitivity and pair-difficulty tables from the eleven frozen inputs named
   in the A74 protocol, without fitting a model or opening a raw archive.
2. It validates the S2 manuscript, supplement, figures, machine tables,
   citations and all 23 claim-to-evidence links against immutable hashes.

The central empirical finding is source reversal, not model superiority:
MATR favored the pooled score, Farasis favored direct position-5, ISU was
nearly tied, Michigan was rejected at the retained margin, and RWTH showed no
clear general value add over direct position-5.

## Boundaries

- This is a local **release candidate**, not a publication.
- No repository push, public upload or DOI registration is authorized.
- Tongji remains a consumed failed internal holdout and is not reopened.
- RWTH remains a scored process-sealed internal holdout, not external or
  blinded validation.
- No raw/custody battery archive is redistributed.
- No new model fit, endpoint, source role, metric, margin or scientific claim
  is introduced by the replay.

## Reproduction command after extraction

From the extracted package root, with Python 3.11 or the environment described
by `pyproject.toml` and `uv.lock`:

```powershell
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
python scripts/replay_lifetwin_s3_release.py --root .
```

The formal project-side replay uses `.venv/Scripts/python.exe`, records the
exact command and archive hash before extraction, and writes either COMPLETE
or FAILED. A failed formal replay is not silently retried.

See `research/early_cycle_shift/reproducibility/S3_DATA_ACCESS_AND_LICENSE_A74R2_20260828.md`
for source access and redistribution boundaries.
