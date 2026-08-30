# Supplementary material

## Identifiability-gated early-life battery ranking exposes source-dependent reversals across heterogeneous ageing tests

**Evidence cut-off:** 28 August 2026  
**Companion manuscript:** `LIFETWIN_JES_SUBMISSION_A74R10_20260829.md`
**Scientific boundary:** all analyses below are frozen or post-result descriptive evidence from A64--A74. This supplement does not introduce a new model fit, statistical test, source role, endpoint, or holdout.

## S1. Evidence roles and chronology

The current study separates model development, internal process-sealed holdout scoring, post-result attribution, and historical evidence. “Process-sealed” means the repository records show prediction commitment before permitted target-truth access. It does not mean an external institution performed blinding.

**Table S1. Evidence-unit roles and chronology.**

| Evidence unit | Run ID | Role in paper | Truth chronology | Scientific interpretation |
|---|---|---|---|---|
| Tongji score | `A64_TONGJI_CUSTODY_PAIRWISE_SCORE_A1_20260827` | Consumed failed internal holdout | A63 predictions committed before A64 truth | Frozen gate failed; never reopened or used for training |
| Four-source leave-one-development-out (LODO) diagnostic | `A65_FOUR_SOURCE_PAIRWISE_OOD_LODO_A1_20260828` | Development diagnostic | Development truth already available | Conservative source gate rejected all four held-out families; not positive LODO evidence |
| Confidence selector | `A66_POOLED_CONFIDENCE_SELECTOR_A1_20260828` | Result-informed development selection | Derived from immutable A65 OOF rows | Margin 0.10 selected after results; not prospective |
| Final model commitment | `A67_FINAL_FOUR_SOURCE_MODEL_A1_20260828` | Final four-family development model | No RWTH listing, payload, endpoint, or truth access | 25,943 pairs; logistic and RF frozen |
| RWTH prediction commitment | `A71R3_RWTH_PREFIX_PREDICTION_COMMITMENT_A1_20260828` | Prediction-before-truth commitment | Completed 02:39:36Z | 48 cells and 1,128 pair predictions committed |
| RWTH endpoint and score | `A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_A1_20260828` | Passed process-sealed internal holdout task gate | Truth access began 02:53:17Z | 603 issued identifiable pairs; not external/blinded validation |
| Conditional uncertainty | A73 protocol/result | Fixed-prediction cell bootstrap | Performed after A72R2 | Supplementary conditional interval only |
| Attribution | `A74_ATTRIBUTION_ABLATION_A1_20260828` | Post-result source/margin/difficulty analysis | No new training or truth access | Core source-reversal result; scientific increment 0 |

### S1.1 Frozen holdout chronology and gates

Tongji's A63 model was frozen at `2026-08-27T20:24:58+08:00`, its prediction commitment was finalized at `2026-08-27T12:31:50.809691Z`, and permitted A64 truth scoring began at `2026-08-27T12:50:37.456509Z`. Its frozen family gate required at least 25 issued identifiable pairs, coverage of at least 0.20, accuracy of at least 0.80, AUC of at least 0.90, and selective-risk improvement of at least 0.05. The gate failed.

For RWTH, A71R3 finalized the 48-cell, 1,128-pair commitment at `2026-08-28T02:39:36.645385Z`; permitted A72R2 truth access began at `2026-08-28T02:53:17.750981Z`. Qualification required 48 cells in total and at least 25 at-risk cells, interval events, accepted primary pairs, and identifiable accepted pairs. The score gate required accuracy and AUC of at least 0.70. These are task-specific internal gates, not general journal thresholds or external validation criteria.

### S1.2 Material failed/superseded attempts retained

Failed engineering attempts remain part of the reproducibility history and are not presented as scientific null results. A71, A71R1, and A71R2 each terminated `failed_closed` before endpoint/truth access, before qualification counts, and before a prediction commitment. A71R3 is the first successful RWTH commitment in that lineage. Earlier endpoint, source-access, and model-build failures (including A55/A55R1, A59R1/R2, A61, A71/A71R1/R2, and A72/A72R1) remain immutable in their original directories and result indices. The paper does not remove them; it excludes them from performance evidence because no relevant formal score was produced. Post-scoring bookkeeping revisions are also retained and disclosed: after permitted truth access began at 02:53:17Z and the score completed, the A72R2 result record passed through pointer/hash state-transaction revisions (03:44--04:20 UTC on 2026-08-28) and one route-correction reconciliation. These transactions record current-state file hashes and locations only; the scored pair rows, metrics, and gate inputs were not modified, and the read-only semantic validator reproduces the main-text Table 3 metrics exactly from the sealed payload (`A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json`).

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

The RWTH reader selected rows with absolute current from 1.8 to 2.2 A, took the session maximum AhStep as the 2-A capacity, and accepted capacities from 0.5 to 3.0 Ah. The later-session audit excluded 128 invalid observations across 41 of 48 cells (maximum five per cell); every exclusion had the frozen reason `RWTH 2-A AhStep capacity is outside the frozen physical range`. These were observation-level omissions: no affected cell was removed, and the flow remained 48 interval events and zero right-censored cells.

### S2.2 Observation-process audit for the three earlier sources

A49 was a read-only source-specific observation-process audit. It did not access raw payloads or holdout truth and produced no support or model increment.

| Source | Measurement class | Coordinate class | Landmark/entry | Interval width median / q90 / max | Post-landmark observations median / q90 / max | CAR / planned schedule |
|---|---|---|---|---:|---:|---|
| MATR | BEEP summary discharge capacity per recorded cycle | One-based concatenated BEEP summary position | Dense exact landmark; exact entry | 1 / 1 / 1 | 693 / 1,216 / 2,139 | Not established |
| ISU | Raw sparse RPT C/5 discharge capacity | RPT timestamp mapped to raw cycling position | 8 exact entries; 181 delayed entries | 118 / 357 / 741 | 13 / 24 / 58 | Not established |
| Michigan | BatteryLife standardized discharge capacity | Published post-cleaning cycle coordinate | Dense exact landmark; exact entry | 1 / 1 / 1 | 392 / 474 / 489 | Not established |

These interval widths are expressed on source-specific coordinates. The value 1 for MATR or Michigan does not prove an identical physical inspection schedule, and the wide ISU intervals are not directly ranked against those sources by absolute NLL.

### S2.3 Frozen endpoint, entry, and sensitivity rules

| Source | Reference and threshold | Landmark / entry | Endpoint construction | Frozen boundary or sensitivity |
|---|---|---|---|---|
| Farasis | Median of the first five grouped C/3 RPT capacities; threshold $0.80q_{\mathrm{ref}}$ | Fifth unique grouped RPT; cells already at/below threshold were excluded from the at-risk set | First later grouped RPT at/below threshold gives $(L,R]$; otherwise right-censor at the last valid grouped RPT | RPT ordinal, not physical cycle or EFC; 0.79/0.81 thresholds, persistence confirmation, and reducer variants were retained as sensitivities |
| MATR | Frozen nominal reference 1.1 Ah; threshold 0.88 Ah | One-based concatenated BEEP summary position 100; crossing at or before 100 excluded | First later valid observation at/below threshold gives $(L,R]$; otherwise censor at last valid position | Observation-order landmark, not independently proven physical cycle 100 |
| Michigan | Median valid capacity over processed positions 1--10; threshold $0.80q_{\mathrm{ref}}$ | Published post-cleaning observation position 100; crossing at or before 100 excluded | First later valid observation at/below threshold gives $(L,R]$; otherwise censor at last valid position | Processed observation coordinate; all 40 at-risk cells had events |
| ISU | Frozen nominal reference 0.25 Ah; threshold 0.20 Ah | Sparse C/5 RPT mapped to raw cycling position; exact entry for 8 cells and delayed entry $E$ for 181 | First separable later RPT crossing gives $(L,R]$; otherwise censor at last valid RPT | Delayed-entry event contribution $\{S(L)-S(R)\}/S(E)$, right-censor contribution $S(C)/S(E)$; planned schedule/CAR not established |
| RWTH | Median of five committed valid 2-A prefix-session capacities; threshold $0.80q_{\mathrm{ref}}$ | Entry after valid position 5 | First later valid capacity at/below threshold gives $(L,R]$; otherwise censor at last valid check | CU/CUv2 valid-capacity-check ordinal; recovery was descriptive and did not move the first crossing |
| Tongji | Published nominal capacity by frozen stratum; threshold $0.80q_{\mathrm{nominal}}$ | Exact raw cycle $>100$ under the earlier A63 construct | First later exact-cycle crossing; otherwise right-censor at the last permitted observation | Earlier model generation; consumed failed process-sealed internal holdout, never reused for training |

For all sources, reference construction used only observations available by the declared landmark. Missing reference, unavailable landmark, pre-landmark crossing, entry ambiguity, and lack of post-entry follow-up remained distinct flow reasons rather than being pooled as “not at risk.” The numerical clocks are source specific; the table does not create a shared absolute-L80 or physical-cycle estimand.

## S3. Prefix feature and model specification

Let the first five valid capacity measurements for a cell be \(q_1,\ldots,q_5\), and let the frozen within-cell reference be \(q_{\mathrm{ref}}=\operatorname{median}(q_1,\ldots,q_5)\). The normalized positions are

\[
x_k=q_k/q_{\mathrm{ref}},\quad k=1,\ldots,5.
\]

The nine-feature vector is

\[
x=(x_1,x_2,x_3,x_4,x_5,x_5-x_1,(x_5-x_1)/4,\operatorname{IQR}(x_1{:}x_5),5).
\]

The ninth feature is retained in the frozen schema even though all A67 rows have five valid observations. It is therefore constant, has frozen standardization scale one, and has fitted logistic coefficient zero. The difference $x_5-x_1$ and slope $(x_5-x_1)/4$ are exactly collinear for the fixed five-position window. Both remain because the schema was frozen before RWTH access; they must not be described as independent information.

For an ordered pair, standardization uses A67 training means and scales, followed by logistic scoring of the feature difference. If family $s$ contributed $n_s$ pairs, with $S=4$ and $N=\sum_s n_s$, the pair weight was

\[
w_{s,k}=\frac{N}{S n_s}.
\]

Each family therefore contributed the same total weight, and weights had global mean one. The logistic model uses `C=0.001` and zero intercept. The RF comparator uses the same nine inputs, 500 trees, depth 4, square-root feature sampling, minimum leaf 5, and seed 20260828.

The direct comparator uses only $x_5$:

\[
p^{\mathrm{direct}}_{ij}=\operatorname{sigmoid}\{(x_{i5}-x_{j5})/\sigma_5\},
\qquad \sigma_5=0.009889333335771735.
\]

The scale is the `ddof=0` population standard deviation of position-5 capacity over all four A67 development families. A positive difference predicts that the first cell crosses later. This is a fair same-horizon baseline. No follow-up length, event/censor status, endpoint interval, final lifetime, recovery, or holdout truth enters any prefix feature.

### S3.1 A65 conservative support diagnostic and fold boundary

**Predictor identity.** The A65 diagnostic used its own deliberately conservative predictor: a support-gated per-source-expert ensemble computed from standardized expert distances. It is not the A66/A67 family-equal pooled logistic score whose results appear in Tables 2 and 3 of the main text. Its per-source unselective accuracy/AUC values below therefore cannot be compared arithmetically with the main-text issued-subset metrics, and no A65 quantity enters any main-text results table. The likelihood forms quoted in S2.3 for delayed entry document source-level recertification constructs and do not enter the reported pairwise label construction or the A67 score.

For each source expert $e$, A65 standardized a cell using that expert's training-cell mean and scale and computed

\[
d_e(x)=\sqrt{\operatorname{mean}\{z_e(x)^2\}}.
\]

Pair distance was $\max(d_e(x_i),d_e(x_j))$. Expert support required the pair distance not to exceed the frozen linear-quantile limit from that expert's training cells. Primary acceptance further required the frozen supported-expert fraction, unanimous supported-expert sign, and minimum supported-expert margin. These conservative conditions rejected every held-out family; they were not used by the A66/A67 fixed-margin selector or the RWTH commitment.

| Held-out source | Cells | Identifiable pairs | A65 accepted | Coverage | Unselective accuracy | Unselective AUC |
|---|---:|---:|---:|---:|---:|---:|
| Farasis | 117 | 3,329 | 0 | 0 | 0.3608 | 0.3251 |
| MATR | 134 | 7,024 | 0 | 0 | 0.1287 | 0.0369 |
| Michigan | 40 | 777 | 0 | 0 | 0.5122 | 0.5205 |
| ISU | 189 | 14,813 | 0 | 0 | 0.3192 | 0.2405 |

A65 held out one complete source family in each outer fold; its inner evaluation held out one of the remaining development families. Campaign, protocol, and batch identifiers were not consistently available across sources, so the analysis could not impose a higher-level group split. Pair rows also share physical cells. A65 is consequently a source-family-isolated development diagnostic, not an independent group-aware generalization estimate.

**Metric-to-predictor inventory.** Main-text Table 2 (development-family rows): the A66/A67 pooled first-five-check logistic score on A65 out-of-fold rows, margin-0.10 issued subset, issuance defined by the primary score. Main-text Table 3 (RWTH): the A67 pooled logistic, the direct position-5 comparator, and the random forest on identical issued, truth-identifiable pairs, with the issued set defined by the primary score's margin. This section (S3.1): the separate A65 conservative support-gated expert ensemble on the same out-of-fold rows over full unselective sets, with no margin applied. S5: the pooled score and comparators across all eight margins. S7: same-pair probability metrics by source for the pooled score.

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

Accuracy assigned class 1 when $p\ge0.5$, including exact probability ties. AUC used the rank-sum definition with average ranks for equal probabilities and was `NA` with a recorded reason for an empty or one-class row set. Log loss clipped probabilities at $10^{-15}$ and $1-10^{-15}$; Brier score used the original probabilities.

## S5. Complete margin sensitivity

Table S2 contains all 40 A74 margin records: eight margins for each of Farasis, MATR, Michigan, ISU, and RWTH. It is supplied as `a74r2_assets/table_s1_all_margin_records.csv` and is generated directly from the immutable A74 JSON. Empty Michigan rows remain present. The CSV includes accuracy, AUC, log loss, Brier score, RF values, pair counts, coverage, and paired primary-minus-direct differences.

### Table S2a. All eight RWTH margins

| Margin | Issued, order-identifiable | Coverage | Primary accuracy | Direct accuracy | Primary AUC | Direct AUC | Primary log loss | Direct log loss | Primary Brier | Direct Brier |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 749 | 1.0000 | 0.8999 | 0.9039 | 0.9725 | 0.9715 | 0.3017 | 0.2901 | 0.0919 | 0.0892 |
| 0.05 | 677 | 0.9039 | 0.9350 | 0.9350 | 0.9798 | 0.9782 | 0.2609 | 0.2492 | 0.0755 | 0.0730 |
| 0.10 | 603 | 0.8051 | 0.9536 | 0.9536 | 0.9872 | 0.9849 | 0.2173 | 0.2052 | 0.0588 | 0.0565 |
| 0.15 | 523 | 0.6983 | 0.9675 | 0.9675 | 0.9942 | 0.9923 | 0.1681 | 0.1542 | 0.0410 | 0.0385 |
| 0.20 | 464 | 0.6195 | 0.9871 | 0.9871 | 0.9974 | 0.9971 | 0.1227 | 0.1066 | 0.0248 | 0.0217 |
| 0.25 | 406 | 0.5421 | 0.9975 | 0.9975 | 1.0000 | 1.0000 | 0.0820 | 0.0649 | 0.0118 | 0.0087 |
| 0.30 | 373 | 0.4980 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0641 | 0.0479 | 0.0071 | 0.0046 |
| 0.40 | 272 | 0.3632 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.0293 | 0.0194 | 0.0016 | 0.0008 |

**Provenance note.** This table was regenerated in revision directly from the frozen A74 payload (run `A74_ATTRIBUTION_ABLATION_A1_20260828`); an earlier print of the log-loss and Brier columns carried pre-A74 values and has been corrected here. Accuracy and AUC cells were already consistent with the payload. Values are rounded to four decimals. The probability-metric comparison is scale-conditioned in both directions, as stated in the main text (Section 3.3).

**Provenance note.** This table was regenerated in revision directly from the frozen A74 payload (run `A74_ATTRIBUTION_ABLATION_A1_20260828`); an earlier print of the log-loss and Brier columns carried pre-A74 values and has been corrected here. Accuracy and AUC cells were already consistent with the payload. Values are rounded to four decimals. The probability-metric comparison is scale-conditioned in both directions, as stated in the main text (Section 3.3).

**Provenance note.** This table was regenerated in revision directly from the frozen A74 payload (run `A74_ATTRIBUTION_ABLATION_A1_20260828`); an earlier print of the log-loss and Brier columns carried pre-A74 values and has been corrected here. Accuracy and AUC cells were already consistent with the payload. Values are rounded to four decimals. The probability-metric comparison is scale-conditioned in both directions, as stated in the main text (Section 3.3).

**Provenance note.** This table was regenerated in revision directly from the frozen A74 payload (run `A74_ATTRIBUTION_ABLATION_A1_20260828`); an earlier print of the log-loss and Brier columns carried pre-A74 values and has been corrected here. Accuracy and AUC cells were already consistent with the payload. Values are rounded to four decimals. The probability-metric comparison is scale-conditioned in both directions, as stated in the main text (Section 3.3).

**Provenance note.** This table was regenerated in revision directly from the frozen A74 payload (run `A74_ATTRIBUTION_ABLATION_A1_20260828`); an earlier print of the log-loss and Brier columns carried pre-A74 values and has been corrected here. Accuracy and AUC cells were already consistent with the payload. Values are rounded to four decimals. The probability-metric comparison is scale-conditioned in both directions, as stated in the main text (Section 3.3).

**Provenance note.** This table was regenerated in revision directly from the frozen A74 payload (run `A74_ATTRIBUTION_ABLATION_A1_20260828`); an earlier print of the log-loss and Brier columns carried pre-A74 values and has been corrected here. Accuracy and AUC cells were already consistent with the payload. Values are rounded to four decimals. The probability-metric comparison is scale-conditioned in both directions, as stated in the main text (Section 3.3).


**Provenance note.** This table was regenerated in revision directly from the frozen A74 payload (run `A74_ATTRIBUTION_ABLATION_A1_20260828`); an earlier print of the log-loss and Brier columns carried pre-A74 values and has been corrected here. Accuracy and AUC cells were already consistent with the payload. Values are rounded to four decimals. The probability-metric comparison is scale-conditioned in both directions, as stated in the main text (Section 3.3).



**Provenance note.** This table was regenerated in revision directly from the frozen A74 payload (run `A74_ATTRIBUTION_ABLATION_A1_20260828`); an earlier print of the log-loss and Brier columns carried pre-A74 values and has been corrected here. Accuracy and AUC cells were already consistent with the payload. Values are rounded to four decimals. The probability-metric comparison is scale-conditioned in both directions, as stated in the main text (Section 3.3).


Margin 0.10 is the result-informed development choice; the complete grid prevents a single favorable threshold from replacing the frozen conclusion. Issued counts are issued pairs whose later bounds identify an order, consistent with the main-text coverage definition.

Michigan illustrates why its fixed-margin result is a refusal, not missing reporting. Its A66 acceptance counts were 777 of 777 identifiable pairs at margin 0.00, 2 of 777 at margin 0.05, and 0 of 777 at every retained margin from 0.10 through 0.40. The retained margin therefore rejected the whole family before same-pair model metrics were computed.

## S6. Complete pair-difficulty stratification

Table S3 contains all 38 A74 difficulty records and is supplied as `a74r2_assets/table_s2_all_difficulty_records.csv`. It includes 26 development records and 12 RWTH records:

- Farasis: five primary-confidence bands and two endpoint-relation strata;
- MATR: five primary-confidence bands and two endpoint-relation strata;
- Michigan: five primary-confidence bands, all retaining the zero-issuance status where applicable;
- ISU: five primary-confidence bands and two endpoint-relation strata;
- RWTH: five primary-confidence bands, four truth-ordinal-separation strata, and three interval-width strata.

No stratum is deleted because it is empty, one-class, or unfavorable. `NA` metrics are accompanied by the frozen status/reason in the CSV.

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

This table prevents the small AUC difference on RWTH from obscuring worse primary probability quality and shows that the direction of probability-metric differences also varies by source.

## S8. Conditional fixed-prediction cell bootstrap

A73 drew 5,000 non-degenerate bootstrap replicates over 48 physical cells. Pair weights were the product of resampled multiplicities for their two cells. Predictions and model parameters remained fixed. Original-sample estimates are the Table 3 values; bootstrap medians (the archived JSON's estimate fields hold bootstrap medians; the original-sample values appear in main-text Table 3) need not equal them.

| Quantity | Original-sample estimate | Bootstrap median | 2.5th percentile | 97.5th percentile |
|---|---:|---:|---:|---:|
| Primary accuracy | 0.9536 | 0.9581 | 0.8745 | 1.0000 |
| Direct accuracy | 0.9536 | 0.9581 | 0.8745 | 1.0000 |
| Primary AUC | 0.9872 | 0.9899 | 0.9534 | 1.0000 |
| Direct AUC | 0.9849 | 0.9884 | 0.9445 | 1.0000 |
| RF AUC | 0.9798 | 0.9832 | 0.9349 | 1.0000 |
| Primary − direct AUC | 0.0023 | 0.0014 | -0.0012 | 0.0105 |
| Primary − RF AUC | 0.0074 | 0.0055 | -0.0040 | 0.0299 |

The intervals are conditional on frozen OOF/holdout predictions. They do not include retraining, hyperparameter selection, fold selection, campaign/protocol clustering, or a new source draw. They must not be called algorithm-performance confidence intervals.

## S9. Tongji consumed-failure detail

The A64 flow and metrics are retained because the framework's claim depends on both favorable and unfavorable committed outcomes.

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

This is a task map, not a leaderboard. A literature method is never called weaker merely because fields required for same-estimand execution were unavailable.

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

### S11.1 Terminology used in the evidence chain

- **Process-sealed:** repository records place a fixed prediction commitment before the permitted target-truth access. This is an internal chronology claim, not third-party blinding or external validation.
- **Consumed holdout:** aggregate truth was opened for scoring, so the source cannot be reused as an unseen holdout even if individual truth was not returned to the modelling workspace.
- **At risk:** the source-specific reference and landmark are evaluable and the threshold crossing was not already established at or before entry.
- **Issued:** the frozen score cleared the applicable confidence margin; a family-level result additionally had to meet its frozen count and coverage requirements. Issuance does not itself imply that later bounds identify an order.
- **Evidence run:** a versioned protocol/execution unit used to preserve role, chronology, payload identity, and interpretation boundary. A run identifier is provenance, not a scientific result by itself.

## S12. Sealed A67 model parameters

The frozen A67 family-equal pooled logistic model was sealed before any RWTH access; its committed parameters are reproduced here from the frozen payload without modification. The pairwise probability is sigmoid((x_first - x_second) dot beta) with zero intercept, applied to z-score-standardized features (population mean and scale over the four development families' training rows).

| Feature (standardized) | Coefficient beta |
|---|---:|
| capacity_norm_first5_pos_01 | -0.585465 |
| capacity_norm_first5_pos_02 | -0.006626 |
| capacity_norm_first5_pos_03 | +0.212552 |
| capacity_norm_first5_pos_04 | -0.079757 |
| capacity_norm_first5_pos_05 | +0.811194 |
| capacity_norm_first5_delta_01_to_05 | +0.621427 |
| capacity_norm_first5_slope_01_to_05 | +0.625193 |
| capacity_norm_first5_iqr_01_to_05 | -0.122617 |
| capacity_valid_count_first5 | 0.0 |

The largest standardized coefficients are position-5 capacity (+0.811), the position-1-to-5 slope (+0.625), and the position-1-to-5 difference (+0.621); position-1 capacity carries a negative weight (-0.585), and the valid-observation count has exactly zero weight (a constant feature). The raw slope and difference features are exactly collinear (the frozen slope is the difference divided by four), so their two standardized coefficients express one redundant direction on two scales. These are global coefficients shared across all source families: family-equal weights change each family's loss contribution, not the coefficient structure. The source-dependent reversal therefore reflects distribution shift of one linear direction across families, not per-family refitting, and no mechanistic attribution is implied by the signs alone. Model digest: `c996e42f11c15f1e69d98c0ed5f297ed4680e31c6c2bcbc56353704dc5f6ddeb`.
