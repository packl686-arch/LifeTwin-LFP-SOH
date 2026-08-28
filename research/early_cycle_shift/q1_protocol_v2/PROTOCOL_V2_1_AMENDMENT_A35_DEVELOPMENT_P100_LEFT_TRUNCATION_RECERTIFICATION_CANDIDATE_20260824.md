# LifeTwin V2.1/A35 candidate: development p100 left-truncation recertification

**Candidate created:** 2026-08-24 23:02:35 CST, while A34 was still running.  
**A34 result had not been seen; no A34 result, manifest, or payload was opened.**  
**Status:** candidate only. It is not effective until A34 closes atomically and a
new forward receipt validates this unchanged candidate. No receipt, effective
manifest, implementation lock, execution, or current-pointer update is created
by this candidate.

This document freezes a possible next step for the three already opened
development families. It does not open Tongji, RWTH, or another holdout; it does
not authorize training, prediction commitment, or scoring. The current corrected
endpoint model-ready development-family count remains **0**, and the interval
holdout count remains **0**.

## Why a forward recertification is needed

Historical p100 endpoint construction did not consistently exclude a
variant-specific threshold crossing that started before p100 and later
recovered. The correction must therefore rebuild the complete risk-set flow for
each endpoint variant. Historical A5–A7 and V1 files remain immutable and are
not current model inputs. Any future A35 result would be a **post-result,
development-only mechanical correction**, not confirmation or model evidence.

The candidate binds the read-only input inventory
`DEVELOPMENT_P100_LEFT_TRUNCATION_RECERTIFICATION_INPUT_PLAN_20260824` and the
pure no-I/O endpoint kernel `multi_source_left_truncation.py`. Referencing that
kernel is not an implementation lock. Source adapters, access rules, tests, and
an implementation receipt would still have to be frozen after A34 closes and
before any source access.

## Fixed order and source roles

The execution order is immutable:

1. **Michigan (40 ITT cells):** transform the already released, hash-locked
   visit rows. Use the published standardized discharge-capacity coordinate,
   an exact p100 landmark, a median reference from all exact positions 1–10,
   and begin event search at position 11. All 10 reference positions are
   required.
2. **MATR (135 ITT cells):** reread all 140 hash-locked BEEP structure segments
   under the existing assignment. Use chronological one-based summary position,
   exact p100, and the fixed nominal 1.1 Ah reference. `cycles_interpolated`
   remains unparsed.
3. **ISU-ILCC (251 ITT cells):** stream the already verified Cycling and RPT
   development archives as a pair. Use mapped sparse C/5 RPT observations and
   confirm p100 risk only with an exact above-threshold observation or genuine
   observations on both sides that are both above threshold. Never manufacture
   p100. The reference remains the published rated 0.25 Ah.

Each source is attempted once under a new immutable run ID. A source failure is
preserved and cannot be retried under the same run ID. Earlier source results
cannot change later rules, thresholds, variants, references, or support gates.

## Four frozen variants

Every ITT cell must receive exactly one row for each of the following:

| Variant | Threshold | Persistence |
|---|---:|---:|
| `primary_80` | 80% | no |
| `persistence_80` | 80% | two consecutive qualified low observations |
| `threshold_79` | 79% | no |
| `threshold_81` | 81% | no |

The four variants have independent risk sets and flows. No result-dependent
threshold, persistence, reference, interpolation, extrapolation, smoothing,
monotonic repair, or manufactured landmark is allowed. No additional reference
sensitivity is executed under this candidate.

## Identity, ITT, and flow conservation

Future endpoint rows use a protocol-salted HMAC-SHA256 anonymous key and never
export plain `cell_id` or `physical_cell_id`. A fresh 32-byte salt may be created
only after a forward receipt and before source access; only its SHA-256 is
exported. The same physical cell has one stable anonymous key across the four
variants within a source run.

For each source and variant, all ITT cells receive one mutually exclusive
terminal reason in this order:

`semantic_QC_fail → prefix_incomplete → reference_incomplete → landmark_unavailable_or_ambiguous → crossing_before_p100 → crossing_at_p100 → p100_not_above_without_confirmed_event → no_post_p100_followup → at_risk`

Two equations must hold independently for every source and variant:

1. `total physical cells = sum of mutually exclusive terminal-reason counts`;
2. `at risk = interval event + right censored`.

Stage denominators from total ITT through at-risk must be nonincreasing.
Crossings before p100 and exactly at p100 are distinct terminal reasons.

## Support is not comparability

The frozen support gate uses `primary_80`: at least 25 at-risk cells and at
least 25 interval events in a source. Counts for all variants are reported, but
the most favorable variant cannot be selected after results.

A support pass would add at most one **support-qualified** development family.
It adds **zero** analysis-eligible comparable families under A35. A separate
pre-model measurement-construct gate must compare capacity measurement,
coordinate, reference, inspection cadence, chemistry, operating conditions, and
censoring mechanism. Training, prediction commitment, and holdout scoring remain
No-Go under A35 regardless of the recertification outcome. A separate forward
protocol is required before any model work.

## Evidence boundary

This candidate does not alter A34, any current pointer, or any historical output.
It contains no data access and no battery result. Passing its validator would
only show that the candidate text, planning evidence, predecessor chain, and
frozen rules are internally consistent. It would not establish scientific
support, measurement comparability, prediction performance, external
validation, or JCR Q1 readiness.

The machine-readable companion is
`PROTOCOL_V2_1_AMENDMENT_A35_DEVELOPMENT_P100_LEFT_TRUNCATION_RECERTIFICATION_CANDIDATE_20260824.json`.
