# Supplementary material

## Source-dependent reversals limit transferable early-life battery ranking: identifiability-gated issuance across heterogeneous ageing tests

**Evidence cut-off:** 28 August 2026  
**Companion manuscript:** `LIFETWIN_JES_FULL_MANUSCRIPT_A74R7_20260828.md`
**Scientific boundary:** all analyses below are frozen or post-result descriptive evidence from A64--A74. This supplement does not introduce a new model fit, statistical test, source role, endpoint, or holdout.

## S1. Evidence roles and chronology

The study keeps four evidence roles separate: model development, process-sealed internal holdout scoring, post-result attribution, and historical evidence. “Process-sealed” means that repository records place prediction commitment before permitted target-truth access. It does not mean that an external institution performed blinding.

**Table S1. Evidence-unit roles and chronology.**

| Evidence unit | Run ID | Role in paper | Truth chronology | Scientific interpretation |
|---|---|---|---|---|
| Tongji score | `A64_TONGJI_CUSTODY_PAIRWISE_SCORE_A1_20260827` | Consumed failed internal holdout | A63 predictions committed before A64 truth | Frozen gate failed; never reopened or used for training |
| Four-source OOD diagnostic | `A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_A1_20260828` | Development diagnostic | Development truth already available | Conservative source gate rejected all four held-out families; not positive LODO evidence |
| Confidence selector | `A66_POOLED_CONFIDENCE_SELECTOR_A1_20260828` | Result-informed development selection | Derived from immutable A65 OOF rows | Margin 0.10 selected after results; not prospective |
| Final model commitment | `A67_FINAL_FOUR_SOURCE_MODEL_A1_20260828` | Final four-family development model | No RWTH listing, payload, endpoint, or truth access | 25,943 pairs; logistic and RF frozen |
| RWTH prediction commitment | `A71R3_RWTH_PREFIX_PREDICTION_COMMITMENT_A1_20260828` | Prediction-before-truth commitment | Completed 02:39:36Z | 48 cells and 1,128 pair predictions committed |
| RWTH endpoint and score | `A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_A1_20260828` | Passed process-sealed internal holdout task gate | Truth access began 02:53:17Z | 603 issued identifiable pairs; not external/blinded validation |
| Conditional uncertainty | A73 protocol/result | Fixed-prediction cell bootstrap | Performed after A72R2 | Supplementary conditional interval only |
| Attribution | `A74_ATTRIBUTION_ABLATION_A1_20260828` | Post-result source/margin/difficulty analysis | No new training or truth access | Core source-reversal result; scientific increment 0 |

### S1.1 Material failed/superseded attempts retained

Failed engineering attempts remain in the reproducibility history; they are not presented as scientific null results. A71, A71R1, and A71R2 each terminated `failed_closed` before endpoint/truth access, before qualification counts, and before a prediction commitment. A71R3 is the first successful RWTH commitment in that lineage. Earlier endpoint, source-access, and model-build failures (including A55/A55R1, A59R1/R2, A61, A71/A71R1/R2, and A72/A72R1) remain immutable in their original directories and result indices. The paper does not remove them; it excludes them from performance evidence because no relevant formal score was produced.

## S2. Source flows and observation processes

### S2.1 Development and RWTH flow

| Source | Inventory/prefix cells | Terminal before at-risk | At risk | Interval event | Right-censored | Model pair rows | Fixed-margin issued pair rows |
|---|---:|---:|---:|---:|---:|---:|---:|
| Farasis | 123 | 6 already failed at/before RPT5 | 117 | 58 | 59 | 3,329 | 2,418 |
| MATR | 135 | 1 prefix incomplete | 134 | 83 | 51 | 7,024 | 5,387 |
| Michigan | 40 | 0 | 40 | 40 | 0 | 777 | 0 |
| ISU | 251 | 4 prefix incomplete; 58 landmark unavailable/ambiguous | 189 | 174 | 15 | 14,813 | 6,397 |
| RWTH | 48 | 0 | 48 | 48 | 0 | 1,128 committed total; 749 identifiable | 818 issued; 603 issued and identifiable |

For RWTH, the complete pair conservation is

\[
1128=749\;\text{identifiable}+379\;\text{unidentifiable}
\]

and at margin 0.10

\[
1128=818\;\text{issued}+310\;\text{rejected},
\]

with

\[
818=603\;\text{issued and identifiable}+215\;\text{issued but unidentifiable}.
\]

### S2.2 Observation-process audit for the three earlier sources

A49 was a read-only source-specific observation-process audit. It did not access raw payloads or holdout truth and produced no support or model increment.

| Source | Measurement class | Coordinate class | Landmark/entry | Interval width median / q90 / max | Post-landmark observations median / q90 / max | CAR / planned schedule |
|---|---|---|---|---:|---:|---|
| MATR | BEEP summary discharge capacity per recorded cycle | One-based concatenated BEEP summary position | Dense exact landmark; exact entry | 1 / 1 / 1 | 693 / 1,216 / 2,139 | Not established |
| ISU | Raw sparse RPT C/5 discharge capacity | RPT timestamp mapped to raw cycling position | 8 exact entries; 181 delayed entries | 118 / 357 / 741 | 13 / 24 / 58 | Not established |
| Michigan | BatteryLife standardized discharge capacity | Published post-cleaning cycle coordinate | Dense exact landmark; exact entry | 1 / 1 / 1 | 392 / 474 / 489 | Not established |

Interval widths use source-specific coordinates. A value of 1 for MATR or Michigan does not prove identical physical inspection schedules, and the wider ISU intervals cannot be ranked directly against them by absolute NLL.

## S3. Prefix feature and model specification

Let the first five valid capacity measurements for a cell be \(q_1,\ldots,q_5\), and let the frozen within-cell reference be \(q_{\mathrm{ref}}=\operatorname{median}(q_1,\ldots,q_5)\). The normalized positions are

\[
x_k=q_k/q_{\mathrm{ref}},\quad k=1,\ldots,5.
\]

The nine-feature vector is

\[
x=(x_1,x_2,x_3,x_4,x_5,x_5-x_1,(x_5-x_1)/4,\operatorname{IQR}(x_1{:}x_5),5).
\]

The ninth feature is retained in the frozen schema even though all A67 rows have five valid observations. For an ordered pair, standardization uses A67 training means and scales, followed by logistic scoring of the feature difference. The logistic model uses `C=0.001`, zero intercept, and family-equal pair weights. The RF comparator uses the same nine inputs, 500 trees, depth 4, square-root feature sampling, minimum leaf 5, and seed 20260828.

The direct comparator uses only \(x_5\) and the frozen training-population scale. It is a fair same-horizon baseline. No follow-up length, event/censor status, endpoint interval, final lifetime, recovery, or holdout truth enters any prefix feature.

## S4. Pair-truth decision table

The ordered label is \(y_{ij}=1\) when the first cell crosses later than the second. The following table specifies the admissible rules.

| First endpoint | Second endpoint | Sufficient relation | Ordered label | Otherwise |
|---|---|---|---:|---|
| Event \((L_i,R_i]\) | Event \((L_j,R_j]\) | \(R_i\le L_j\) | 0 (first earlier) | If intervals overlap, unidentifiable |
| Event \((L_i,R_i]\) | Event \((L_j,R_j]\) | \(R_j\le L_i\) | 1 (first later) | If intervals overlap, unidentifiable |
| Event \((L_i,R_i]\) | Censor \(T_j>C_j\) | \(R_i\le C_j\) | 0 | Otherwise unidentifiable |
| Censor \(T_i>C_i\) | Event \((L_j,R_j]\) | \(R_j\le C_i\) | 1 | Otherwise unidentifiable |
| Censor | Censor | None | NA | Always unidentifiable under the frozen rule |

No midpoint, end-of-window, or imputed event time is used to force an order.

## S5. Complete margin sensitivity

Table S2 contains all 40 A74 margin records: eight margins for each of Farasis, MATR, Michigan, ISU, and RWTH. It is supplied as `a74r2_assets/table_s1_all_margin_records.csv` and is generated directly from the immutable A74 JSON. Empty Michigan rows remain present. The CSV includes accuracy, AUC, log loss, Brier score, RF values, pair counts, coverage, and paired primary-minus-direct differences.

### Table S2a. All eight RWTH margins

| Margin | Issued and identifiable | Coverage | Primary accuracy | Direct accuracy | Primary AUC | Direct AUC | Primary log loss | Direct log loss | Primary Brier | Direct Brier |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 749 | 1.0000 | 0.8999 | 0.9039 | 0.9725 | 0.9715 | 0.3021 | 0.2906 | 0.0919 | 0.0890 |
| 0.05 | 677 | 0.9039 | 0.9350 | 0.9350 | 0.9798 | 0.9782 | 0.2607 | 0.2490 | 0.0755 | 0.0729 |
| 0.10 | 603 | 0.8051 | 0.9536 | 0.9536 | 0.9872 | 0.9849 | 0.2173 | 0.2052 | 0.0588 | 0.0565 |
| 0.15 | 523 | 0.6983 | 0.9675 | 0.9675 | 0.9942 | 0.9923 | 0.1685 | 0.1559 | 0.0409 | 0.0384 |
| 0.20 | 464 | 0.6195 | 0.9871 | 0.9871 | 0.9974 | 0.9971 | 0.1231 | 0.1071 | 0.0246 | 0.0217 |
| 0.25 | 406 | 0.5421 | 0.9975 | 0.9975 | 1.0000 | 1.0000 | 0.0827 | 0.0649 | 0.0117 | 0.0086 |
| 0.30 | 373 | 0.4980 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0626 | 0.0475 | 0.0069 | 0.0044 |
| 0.40 | 272 | 0.3632 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0293 | 0.0194 | 0.0016 | 0.0008 |

Margin 0.10 is the result-informed development choice. Reporting the complete grid prevents one favorable threshold from replacing the frozen conclusion. Issued counts are issued pairs whose later bounds identify an order, consistent with the main-text coverage definition.

## S6. Complete pair-difficulty stratification

Table S3 contains all 38 A74 difficulty records and is supplied as `a74r2_assets/table_s2_all_difficulty_records.csv`. It includes 26 development records and 12 RWTH records:

- Farasis: five primary-confidence bands and two endpoint-relation strata;
- MATR: five primary-confidence bands and two endpoint-relation strata;
- Michigan: five primary-confidence bands, all retaining the zero-issuance status where applicable;
- ISU: five primary-confidence bands and two endpoint-relation strata;
- RWTH: five primary-confidence bands, four truth-ordinal-separation strata, and three interval-width strata.

Empty, one-class, and unfavorable strata are retained rather than deleted. `NA` metrics are accompanied by the frozen status/reason in the CSV.

### Table S3a. All RWTH difficulty strata

| Stratum kind | Stratum | n | Primary accuracy | Direct accuracy | Primary AUC | Direct AUC | Interpretation |
|---|---|---:|---:|---:|---:|---:|---|
| Primary confidence | [0.00,0.05) | 72 | 0.5694 | 0.6111 | 0.5764 | 0.6282 | Direct better on both metrics |
| Primary confidence | [0.05,0.10) | 74 | 0.7838 | 0.7838 | 0.8207 | 0.8363 | Accuracy tie; direct AUC higher |
| Primary confidence | [0.10,0.20) | 139 | 0.8417 | 0.8417 | 0.8630 | 0.8249 | Accuracy tie; primary AUC higher |
| Primary confidence | [0.20,0.30) | 91 | 0.9341 | 0.9341 | 0.9298 | 0.9217 | Accuracy tie; small AUC difference |
| Primary confidence | [0.30,0.50] | 373 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | Perfect tie on selected easy pairs |
| Truth-ordinal separation | 0 | 385 | 0.9273 | 0.9273 | 0.9745 | 0.9707 | Accuracy tie; +0.0038 AUC |
| Truth-ordinal separation | 1 | 188 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | Perfect tie |
| Truth-ordinal separation | 2--3 | 30 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | Perfect tie |
| Truth-ordinal separation | ≥4 | 0 | NA | NA | NA | NA | Empty stratum retained |
| Maximum event-interval width | 1 | 603 | 0.9536 | 0.9536 | 0.9872 | 0.9849 | All scored pairs |
| Maximum event-interval width | 2--3 | 0 | NA | NA | NA | NA | Empty; RWTH widths all one |
| Maximum event-interval width | ≥4 | 0 | NA | NA | NA | NA | Empty; RWTH widths all one |

The frozen conditional rule required at least 25 pairs and simultaneous primary gains in accuracy and AUC. No predeclared RWTH stratum met both conditions.

## S7. Same-pair probability metrics by source

The main paper emphasizes accuracy and AUC in the reversal table. This supplement retains log loss and Brier score as equally important evidence.

| Source | n | Primary log loss | Direct log loss | RF log loss | Primary Brier | Direct Brier | RF Brier |
|---|---:|---:|---:|---:|---:|---:|---:|
| Farasis | 2,418 | 0.9788 | 0.3811 | 0.6551 | 0.2033 | 0.1189 | 0.2189 |
| MATR | 5,387 | 0.0985 | 0.7092 | 0.6272 | 0.0210 | 0.2580 | 0.2173 |
| Michigan | 0 | NA | NA | NA | NA | NA | NA |
| ISU | 6,397 | 0.4391 | 0.4297 | 0.4039 | 0.1371 | 0.1361 | 0.1227 |
| RWTH | 603 | 0.2173 | 0.2052 | 0.2717 | 0.0588 | 0.0565 | 0.0687 |

The table keeps RWTH’s small AUC difference from obscuring poorer primary probability quality and shows that probability-metric differences change direction by source.

## S8. Conditional fixed-prediction cell bootstrap

A73 drew 5,000 non-degenerate bootstrap replicates over 48 physical cells. Pair weights were the product of resampled multiplicities for their two cells. Predictions and model parameters remained fixed. Original-sample estimates are the Table 3 values; bootstrap medians need not equal them.

| Quantity | Original-sample estimate | Bootstrap median | 2.5th percentile | 97.5th percentile |
|---|---:|---:|---:|---:|
| Primary accuracy | 0.9536 | 0.9581 | 0.8745 | 1.0000 |
| Direct accuracy | 0.9536 | 0.9581 | 0.8745 | 1.0000 |
| Primary AUC | 0.9872 | 0.9899 | 0.9534 | 1.0000 |
| Direct AUC | 0.9849 | 0.9884 | 0.9445 | 1.0000 |
| RF AUC | 0.9798 | 0.9832 | 0.9349 | 1.0000 |
| Primary − direct AUC | 0.0023 | 0.0014 | -0.0012 | 0.0105 |
| Primary − RF AUC | 0.0074 | 0.0055 | -0.0040 | 0.0299 |

These intervals condition on frozen OOF/holdout predictions. They do not include retraining, hyperparameter selection, fold selection, campaign/protocol clustering, or a new source draw. They must not be called algorithm-performance confidence intervals.

## S9. Tongji consumed-failure detail

The A64 flow and metrics remain because the framework’s claim depends on both favorable and unfavorable commitments.

| Quantity | A64 value |
|---|---:|
| At-risk cells | 78 |
| Observed crossings | 63 |
| Right-censored cells | 15 |
| Truth-identifiable pairs | 2,156 |
| Issued truth-identifiable pairs | 533 |
| Coverage | 0.2472 |
| Selective accuracy | 0.1182 |
| Selective AUC | 0.1106 |
| Selective log loss | 8.4069 |
| Unselective accuracy | 0.2987 |
| Unselective AUC | 0.1873 |
| Unselective log loss | 4.5891 |
| Selective risk improvement | -0.1805 |

The A61/A63/A64 orientation audit consistently defined the target as “first cell later”; no implementation sign flip was found. The result was not repaired by reversing predictions. Chemistry mixture, endpoint mismatch, observation-process shift, and prefix extrapolation remain hypotheses. Individual Tongji truth was not returned to the modelling workspace, but the holdout was nevertheless consumed because aggregate truth scoring occurred.

## S10. Direct literature comparison boundary

| Work | Inputs/data scope | Endpoint and censoring | Target exposure/split | UQ/rejection | Status in this paper |
|---|---|---|---|---|---|
| Severson et al. 2019 [@Severson2019DataDriven] | 124 A123/MATR cells; ΔQ(V) | Point cycle life; no censoring-aware primary task | Within-family split | No main reject evaluation | Not executed under the five-check pair estimand |
| BatteryLife [@Tan2025BatteryLife] | 16 integrated datasets; repository reports 990 batteries | Mostly 80% SOH; processing varies | Cell-level constructed-domain splits | Point metrics | Not fairly executed; endpoint/rights harmonization open |
| BatLiNet [@Zhang2025BatLiNet] | Multiple public families/chemistries | Point cycle life | Cross-condition/chemistry transfer with labelled target cells | No same-estimand reject result verified | Not fairly executed |
| Retrieval prior [@Zou2026Retrieval] | MATR plus targeted XJTU compatibility screening | Point EOL | Targeted XJTU external confirmation reported | Percentile bands | External confirmation acknowledged; not same estimand |
| Battery conformal [@Liu2026BatteryConformal] | 124 Severson/MATR cells | Point observed 80%-threshold lifetime | Cell-isolated train/calibration/test | Conformal intervals | Within-family precedent; not same estimand |
| Meta-learning [@Zhang2026MetaLearning] | 271 cells across three groups | Point lifetime | Unseen-condition adaptation | No same rejection result verified | Not executed |
| Foundation cross-dataset [@Zhang2026FoundationCrossDataset] | NASA, CALCE, HUST, MIT | Point forecast | Zero-shot and 10--30% target-prefix adaptation | No same censoring-aware rejection result | Not executed |
| Discovery Learning [@Zhang2026DiscoveryLearning] | 123 industrial pouch cells plus public data/code | Point cycle life | Zero-shot/active design | Not LifeTwin-style abstention | Not reproduced |

This is a task map, not a leaderboard. A method is not called weaker merely because the fields needed for same-estimand execution were unavailable.

## S11. Data access, licence, and redistribution boundary

Public acquisition routes: the MATR A123 cohort follows the public FastCharge study (main-text reference [1]), and the Michigan representation is distributed with the BatteryLife benchmark (main-text reference [4]). The remaining families are governed by local custody records; access requests are handled by the authors.

| Source/representation | Current use | Redistribution statement for submission package |
|---|---|---|
| MATR/FastCharge | Historical V1 and current A67 development | Do not bundle raw source bytes; provide source acquisition instructions and immutable local hashes |
| ISU ILCC raw | Historical V1 and current A67 development | Do not bundle raw source bytes unless the original licence explicitly permits redistribution |
| Farasis raw/processed representation | Current A67 source-specific development; raw coordinate diagnostics | Preserve one-family identity across wrappers; link original source and terms rather than repackaging custody archives |
| Michigan BatteryLife representation | Current A67 development | Third-party split labels are provenance only and are not reused as study roles |
| Tongji | Consumed failed internal holdout | Do not redistribute custody truth; provide aggregate A64 evidence and access boundary |
| RWTH | Scored process-sealed internal holdout | Do not redistribute custody archive without permission; provide public acquisition instructions, hashes, committed predictions, and permitted aggregate score artifacts |

Before release, the public archive must contain a licence record for each source. Public accessibility alone does not grant permission to redistribute a copied archive.

## S12. Claim-to-evidence provenance

The companion machine-readable map `LIFETWIN_JES_CLAIM_EVIDENCE_MAP_A74R2_20260828.json` links every `EVIDENCE:Cxx` marker in the manuscript to run IDs, paths, hashes, and interpretation boundaries. HTML comments carry the markers and can be stripped during the journal render without changing the prose. The S2 validator fails if a marker is missing, duplicated, unresolved, or bound to a changed evidence hash.

Primary evidence paths include:

- `q1_v2_outputs/a64_tongji_custody_pairwise_score_a1/aggregate_pairwise_score.json`;
- `q1_v2_outputs/a65_four_source_pairwise_ood_lodo_a1/aggregate_four_source_lodo.json`;
- `q1_v2_outputs/a66_pooled_confidence_selector_a1/aggregate_confidence_selector.json`;
- `q1_v2_outputs/a67_final_four_source_model_a1/final_model_commitment.json`;
- `q1_v2_outputs/a71r3_rwth_prefix_prediction_commitment_a1/rwth_prediction_commitment.json`;
- `q1_v2_outputs/rwth_a72r2/rwth_endpoint_qualification_and_holdout_score.json`;
- `reproducibility/A73_RWTH_CELL_CLUSTER_BOOTSTRAP_20260828.json`;
- `q1_v2_outputs/a74_attribution_ablation_a1/attribution_ablation.json`;
- `reproducibility/A74_ATTRIBUTION_ABLATION_SEMANTIC_VALIDATION_20260828.json`.

## S13. Rendering and interpretation checklist

Before submission, the rendered manuscript and supplement must satisfy all items:

1. Farasis remains in Table 2 and Figure 2.
2. `direct_pos5` remains a fair same-pair baseline.
3. Primary/pooled score identity is stated.
4. RWTH log loss and Brier disadvantages remain visible.
5. Margin 0.10 is labelled result-informed.
6. All eight margins and all 38 difficulty rows are included in the supplement package.
7. Tongji is a consumed failed holdout; RWTH is an internal process-sealed holdout.
8. Tongji and RWTH are labelled as different model generations.
9. RWTH capacity-check ordinal is not renamed physical cycle 100 or absolute L80.
10. No model-superiority, SOTA, external-validation, or blinded-validation claim appears.
11. Every citation key resolves and every literature comparison retains its execution boundary.
12. The public-release archive is not published or assigned a DOI without user confirmation.
