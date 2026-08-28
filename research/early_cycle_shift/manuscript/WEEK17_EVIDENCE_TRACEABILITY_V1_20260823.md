# Week 17 manuscript evidence traceability map V1

Date: 2026-08-23  
Scope: `LIFETWIN_MANUSCRIPT_METHODS_RESULTS_V0_20260823.md`  
Rule: a paper number is eligible for the main text only when the machine-readable primary evidence and the manuscript wording agree. Narrative summaries are secondary evidence, not substitutes for the machine output.

## 1. Evidence status vocabulary

- **verified machine fact**: directly read from a frozen JSON/CSV/manifest or recomputed from it;
- **verified process fact**: directly supported by a timestamped protocol, amendment, access record, or failed-attempt record;
- **derived descriptive value**: a deterministic aggregation of verified machine facts, with no model refit or target-outcome access;
- **interpretation**: a scientific inference that must remain visibly separated from the measurements;
- **future requirement**: a design decision for the next protocol, not a result of the present one.

## 2. Numerical and process traceability

| ID | Manuscript location | Claim or value | Evidence class | Primary evidence | Field / row | Cross-check | Status |
|---|---|---|---|---|---|---|---|
| E01 | 2.2.1, Table 1 | MATR release: 134 cells, 83 observed, 51 censored at both landmarks | verified machine fact | `authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/development_release_matr_severson_fastcharge_2019_v0/package_manifest.json` | `landmark_counts.50`, `landmark_counts.100` | `week16_outputs/core_figures_v2_a2/data/fig1_evidence_roles.csv` | verified |
| E02 | 2.2.2, Table 1 | ISU release: p50 249/203/46; p100 243/203/40 | verified machine fact | `authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/development_release_isu_ilcc_2024_v0/package_manifest.json` | `landmark_counts.50`, `landmark_counts.100` | `fig1_evidence_roles.csv` | verified |
| E03 | 2.2.3, 3.1 | Totals: p50 383 cells, 286 events, 97 censored; p100 377, 286, 91 | derived descriptive value | E01 + E02 | exact integer sums | development package manifests | verified |
| E04 | 2.2.3 | Tongji candidate package: p50 100 cells, p100 78; no model access | verified process fact | `week16_outputs/core_figures_v2_a2/data/fig1_evidence_roles.csv` | Tongji row | `CURRENT_STATUS.md` access flags | verified |
| E05 | 2.2.3, 2.10, 3.8 | Tongji input/truth/score not opened | verified process fact | `CURRENT_STATUS.md` | `tongji_input_opened=false`, `tongji_truth_opened=false`, `tongji_scored=false` | Week 16 figure manifest assertions | verified |
| E06 | 2.3 | Prefix and labels physically separate; no outcome in prefix | verified machine fact | both development `package_manifest.json` files | `assertions.prefix_and_label_tables_physically_separate=true`, `prefix_tables_contain_no_outcome_fields=true` | `prepare_manifest.json` assertions | verified |
| E07 | 2.4 | Input proxy is discharge capacity relative to cycle 1 | verified process + code fact | `PROTOCOL_AMENDMENT_V4_20260823.md` | frozen proxy description | `src/lifetwin/features/early_cycle_relative_retention.py` rule ID | verified |
| E08 | 2.4 | Thirteen engineered features | verified code fact | `src/lifetwin/features/early_cycle_landmark.py` | `SHARED_FEATURE_COLUMNS` | feature extraction tests | verified |
| E09 | 2.5 | Seven eligible V1 classical/survival models | verified process fact | `PROTOCOL_AMENDMENT_V1_20260823.json` | V1 eligible model list | `EXPERIMENT_DESIGN_LOCK_V0.json` model grid | verified |
| E10 | 2.5 | Five model seeds and five inner split seeds | verified machine fact | `EXPERIMENT_DESIGN_LOCK_V0.json` | `random_seeds` | `selection_record.json` | verified |
| E11 | 2.5 | LSTM/TCN/CyclePatch ineligible before real fitting | verified process fact | `PROTOCOL_AMENDMENT_V1_20260823.md` | timing and reasons | frozen model grid flags | verified |
| E12 | 2.6 | 90 selective configurations per landmark | verified machine fact | `selection_record.json` | `selective_score_selection_by_prefix.*.configuration_count=90` | 3 k × 2 dispersion × 15 weights | verified |
| E13 | 2.6 | p50 score config: k10, MAD, weights .25/.25/.50 | verified machine fact | `selection_record.json` | `selective_score_selection_by_prefix.50.selected_configuration` | H2 report joint weights | verified |
| E14 | 2.6 | p100 score config: k5, MAD, weights .50/.50/0 | verified machine fact | `selection_record.json` | `selective_score_selection_by_prefix.100.selected_configuration` | H2 report joint weights | verified |
| E15 | 2.7 | Primary loss, AURC, 80% count, 1,000 random permutations, SHA tie-break | verified protocol + code fact | `EXPERIMENT_DESIGN_LOCK_V0.json` | `metrics`, `selective_prediction` | `src/lifetwin/evaluation/selective.py` | verified |
| E16 | 2.7 | 2,000 paired bootstrap replicates | verified machine fact | `h2_development_report.json` | `prefix_reports.*.paired_bootstrap.bootstrap_resamples` | design lock | verified |
| E17 | 2.7 | 90% source absolute-log-residual interval and no cross-domain guarantee | verified code fact | `src/lifetwin/experiments/early_cycle_intervals.py` | method and receipt | design lock interval section | verified |
| E18 | 2.8 | Eight robustness scenarios, 25 seed pairs per scenario, 152,000 rows, no invalid prefix | verified machine fact | `robustness_report.json` | scenario reports and assertions | `WEEK13_ROBUSTNESS_IMPLEMENTATION_STATUS_20260823.md` | verified |
| E19 | 2.9 | 700 decision-stability comparisons | verified machine fact | `week16_outputs/decision_stability_v1_a2/decision_stability_report.json` | `comparison_unit_count=700` | 7×2×2×5×5 | verified |
| E20 | 2.1, 2.10 | V6 post-result; V7/V8 mechanical pre-metric | verified process fact | `CURRENT_STATUS.md` protocol lineage | explicit timing statements | amendment V6/V7/V8 files | verified |
| E21 | Table 2 | Complete candidate-model MALE table | verified machine fact | `week16_outputs/core_figures_v2_a2/data/fig2_model_baselines.csv` | all 14 rows | `selection_record.json` candidate reports | verified |
| E22 | 3.2 | Selected p50 HGB 0.5601; p100 RF 0.6666 | verified machine fact | `fig2_model_baselines.csv` | `selected=True` rows | selection record selected IDs | verified |
| E23 | 3.3 | H1 constant joint score in 20/20 primary units; H1 not estimable, unsupported | verified machine fact | `analysis_v3/h1_report.json` | both prefix reports and top-level result | `CURRENT_STATUS.md` | verified |
| E24 | 3.3 | Illustrative p50 MATR tie count 82 for 83 events | verified derived value | `h1_report.json` plus risk score identity | one unique score among 83 events implies 82 ties | `CURRENT_STATUS.md` | verified |
| E25 | 3.4, Table 3 | p50 four non-random methods AURC 0.557151 and risk80 0.558351 | verified machine fact | `h2_development_report.json` | p50 aggregate method reports | `fig3_aurc_summary.csv` | verified |
| E26 | 3.4 | p100 joint vs uncertainty AURC delta +0.028273; risk80 delta +0.045801 | verified machine fact | `h2_development_report.json` | `joint_vs_single_point_comparisons.uncertainty_only` | `CURRENT_STATUS.md` | verified |
| E27 | 3.4 | p100 bootstrap CIs: AURC [-.021074,.094435]; risk80 [.010680,.085025] | verified machine fact | `h2_development_report.json` | `paired_bootstrap...uncertainty_only` | no secondary rounding source | verified |
| E28 | 3.4 | Source-threshold coverage degeneracy | verified machine fact | `h2_development_report.json` | aggregate seed reports' `source_threshold_campaign_macro_eligible_coverage` | `CURRENT_STATUS.md` interpretation | verified |
| E29 | 3.5 | Mean macro interval coverage p50 .6275, p100 .5255; widths 1.4705, 1.1759 | verified derived value | `fig4_interval_coverage_width.csv` | campaign-macro seed rows averaged | robustness baseline report | verified |
| E30 | 3.5 | p50 family coverage: MATR .9398, ISU .3153 | verified machine fact | `fig4_interval_coverage_width.csv` | p50 family rows | same across five seeds | verified |
| E31 | 3.6 | Baseline p50 metrics .5601/.5572/.5584/.6275; p100 .6666/.6739/.6733/.5255 | verified machine fact | `robustness_report.json` | baseline reports | Week 13 status | verified |
| E32 | 3.6 | Selected perturbation deltas | verified machine fact | `fig5_robustness_deltas.csv` | p50 noise .01, p100 missing .20 and noise .01 rows | robustness report | verified |
| E33 | 3.7 | Jaccard min 1, flip max 0, risk rank estimable 0/700 | verified machine fact | `decision_stability_report.json` | counts and worst summaries | `fig5_decision_stability.csv` | verified |
| E34 | 3.7 | All 700 baseline/perturbed joint-risk vectors constant | verified machine fact | `decision_stability_units.csv` and report | unique counts and not-estimable count | Week 16 report | verified |
| E35 | 3.8 | Old H2 path stopped before Tongji input for scientific reasons | verified process fact | `CURRENT_STATUS.md` | `current_h2_confirmation=stopped_before_input` | Week 16 report | verified |
| E36 | 3.9 | Next protocol ≥5 families, ≥3 development, ≥2 untouched; p100 primary | future requirement | `CURRENT_STATUS.md` | section 6 | not a result | correctly labelled |
| E37 | 3.9 | Need ΔQ(V), CyclePatch/BatteryLife, BatLiNet, cross-domain and survival baselines | future requirement | `CURRENT_STATUS.md` | section 6 | literature matrix | correctly labelled |

## 3. Interpretation guardrails

The following phrases must not appear unqualified in later manuscript versions:

- “externally validated,” because Tongji input, truth, and scoring are unopened;
- “robust model,” because small perturbation deltas can coexist with high baseline error and interval under-coverage;
- “stable abstention,” because Jaccard 1 and zero flips were produced under constant scores;
- “90% coverage guarantee,” because empirical cross-family coverage was 62.75% and 52.55%;
- “censoring solved,” because the primary point analysis excluded right-censored rows;
- “fully preregistered,” because V6 was post-result and V7/V8 were pre-metric mechanical amendments;
- “LFP-specific result,” because only MATR was LFP and chemistry was confounded with family;
- “method superiority,” because H1 was not estimable and development H2 was not supported.

## 4. Week 17 traceability conclusion

All principal Methods/Results numbers in the V0 manuscript have a machine-readable source and an explicit evidence role. The paper can proceed to Week 18 narrative writing without consuming the untouched Tongji candidate. Any later numerical change must update this map and identify whether it is a correction, a new protocol result, or a post-result analysis.
