# LifeTwin Q1 protocol V2

This directory is the prospective, post-V1 protocol branch for the next
cross-dataset study. It does not revise, overwrite, or retroactively register the
two-source V1 experiment.

Canonical files:

- `PROTOCOL_V2_0_20260823.md`: human-readable protocol.
- `PROTOCOL_V2_0_20260823.json`: machine-readable protocol contract.
- `KNOWN_INFORMATION_AT_FREEZE_V2_0_20260823.md`: what was and was not known
  when V2 was frozen.
- `SOURCE_ROLE_LOCK_V2_0_20260823.csv`: conservative family grouping and roles.
- `LOCAL_DATA_SOURCE_AUDIT_V0_20260823.md`: read-only inventory of
  `D:\LFPData`.
- `BASELINE_AND_SURVIVAL_METRIC_SPEC_V2_0_20260823.md`: fair-comparison and
  censoring-aware metric rules.
- `SURVIVAL_EVALUATION_IMPLEMENTATION_LOCK_V2_0_20260823.json` and `.md`:
  exact event-bin, censoring, IPCW, Uno C, and calibration behavior locked to
  source/test hashes before any V2 model prediction. The receipt bundle is
  `5d0ca8bb088be2619dc33c5c152ffabaf35ebac24e17e3885ce574551436f27b`.
- `DATA_ACQUISITION_PLAN_V2_0_20260823.md`: outcome-safe acquisition order.
- `TRANSPORT_ESTIMAND_AND_SENSITIVITY_SPEC_V2_0_20260823.md`: post-freeze
  design clarification for mean, tail, harm, prediction-interval, nested-
  selection, and multiplicity sensitivities. It was written before XJTU or
  Stanford numeric access and is planning-only, not a V1 preregistration.
- `XJTU_KNOWN_INFORMATION_BEFORE_NUMERIC_20260823.md` and
  `STANFORD_KNOWN_INFORMATION_BEFORE_NUMERIC_20260823.md`: exact prior-exposure
  and access boundaries recorded before those transport objects completed.
- `SDU_KNOWN_INFORMATION_BEFORE_NUMERIC_20260823.md`: first-party raw-data
  requirement and the prospective rejection of BatteryLife's
  capacity-dependent repair/renumbering path, recorded before raw acquisition.
- `PROTOCOL_V2_1_AMENDMENT_A4_20260823.json` and its companion Markdown:
  forward amendment changing the primary target to interval-censored latent L80,
  closing the candidate-source registry, fixing IPCW source-shift sensitivities,
  and replacing ambiguous holdout/status vocabulary. The effective chain SHA-256
  is `bdbd0afa27f1ad189365c7e97d3183ca2787ba6554de4f3839024a71335dd77b`.
- `INTERVAL_L80_ENDPOINT_SCHEMA_V2_1_A4_20260823.json` and
  `SOURCE_SEARCH_CUTOFF_V2_1_A4_20260823.csv`: authoritative endpoint-row and
  search-order contracts for all subsequent qualification.

The effective protocol is now V2.1 A4. The old 3-development/1-holdout count is
legacy first-recorded-L80 qualification evidence; the A4 interval-recertified
count starts at 0+0. It is not a claim that the source gate has passed. Holdout
input, truth, and scoring remain closed until the machine receipt says that all
required source and implementation gates pass.
