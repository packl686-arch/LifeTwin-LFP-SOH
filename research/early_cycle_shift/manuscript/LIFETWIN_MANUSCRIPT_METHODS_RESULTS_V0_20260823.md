# When Selective Battery Lifetime Prediction Fails under Complete Dataset Shift: A Leakage-Controlled and Auditable Development Benchmark

**Manuscript component:** Methods and Results draft, Version 0  
**Draft date:** 23 August 2026  
**Evidence cut-off:** 23 August 2026  
**Intended article type:** Original research / benchmark and failure-mode study  
**Current evidence role:** Development-only retrospective analysis; not an external confirmation study

> Editorial note for the project team: this file contains the submission-style English Methods and Results sections. The Introduction, Discussion, Abstract, journal-specific formatting, author details, and final references are scheduled for Week 18. Numerical traceability is kept in a separate evidence map so that internal paths do not clutter the eventual submitted manuscript.

## 2. Methods

### 2.1 Study objective and design

We investigated a deliberately narrower question than conventional battery lifetime prediction: whether early-cycle lifetime predictions and their associated abstention scores remain usable when the complete source dataset is replaced by an unseen dataset. The unit of analysis was a physical cell. Repeated cycle rows, derived windows, and alternative prefix representations from the same cell were never treated as independent samples.

The study used a leave-one-source-family-out development design. Two qualified public source families were available: the MATR A123 fast-charge campaign and the ISU-ILCC ageing campaign. For each early-cycle landmark, one complete source family was used for fitting and source-only calibration while the other complete family was held out for development evaluation; the roles were then reversed. This design is more severe than a random cell split because laboratory, protocol, chemistry, instrumentation, and preprocessing differences can change simultaneously. It is also limited: with only two source families, chemistry was perfectly confounded with source family, and each fold trained on only one family. We therefore treat the analysis as a diagnostic development benchmark, not as evidence of chemistry-invariant generalization.

The primary landmarks were the first 50 and first 100 cycles, denoted by \(p\in\{50,100\}\). The design, candidate models, metrics, random seeds, tie-breaking rule, and primary cohort rules were frozen before the formal development analysis. The study nevertheless was not a single fully preregistered execution. Amendments and failed attempts were retained with their timing and information exposure:

1. Amendments V1--V4 were made before formal model fitting and before H1/H2 results. They fixed the executable model grid, analysis interfaces, held-out-family-specific source thresholds, and the cross-source input proxy.
2. Amendment V5 was a mechanical exact-round-trip CSV reading fix made after LODO predictions existed but before H1/H2 results were generated. It did not regenerate predictions or alter any scientific setting.
3. Amendment V6 was a **post-result amendment** written after observing that all primary H1 units had a constant joint-risk score. It recorded H1 as not estimable and prohibited attempts to rescue the hypothesis by changing scores or deleting units.
4. Amendments V7 and V8 were **mechanical pre-metric fixes** written after the frozen robustness predictions existed but before the robustness metrics were computed. They corrected a campaign-index key and bound the prediction and scoring receipts separately.

All failed attempts remained part of the audit trail. We do not describe the complete workflow as fully preregistered.

### 2.2 Data sources, source-family roles, and cohort construction

#### 2.2.1 MATR fast-charge source family

The MATR source consisted of A123 APR18650M1A LFP/graphite cells from the Severson fast-charge study [@Severson2019DataDriven]. The source-specific reference capacity was fixed at 1.1 Ah. The lifetime event \(L_{80}\) was the first actually recorded cycle for which discharge capacity was less than or equal to 0.88 Ah. We did not interpolate between cycles, extrapolate beyond follow-up, impose monotonic degradation, or substitute the publication's precomputed cycle-life label.

The frozen local snapshot contained 135 candidate physical cells. One cell lacked the required prefix; 134 cells entered both landmark releases. At each landmark, 83 cells had an observed post-landmark \(L_{80}\) event and 51 were right-censored.

#### 2.2.2 ISU-ILCC source family

The ISU-ILCC source consisted of NMC/graphite cells from a public ageing campaign. The source-specific reference capacity was fixed at 0.25 Ah. The \(L_{80}\) event was the first raw C/5 reference-performance-test discharge capacity less than or equal to 0.20 Ah, mapped to the number of completed cycling cycles using the frozen timestamp rule. Derived capacity-fade files, interpolated capacity files, wrapper life labels, and extrapolated events were not used.

The raw qualification audit found 251 cells with complete 50-cycle prefixes and 247 with complete 100-cycle prefixes. Cells without an observed event or valid post-landmark censoring time were classified as outcome missing and were not placed in the development release. The resulting release contained 249 cells at \(p=50\) (203 observed events and 46 right-censored cases) and 243 cells at \(p=100\) (203 observed events and 40 right-censored cases).

#### 2.2.3 Cohort counts and untouched candidate holdout

Table 1 reports the exact development-release counts. The same 286 observed-event cells (83 MATR and 203 ISU-ILCC) formed the common complete-case point-evaluation cohort at both landmarks. Right-censored cells were retained for the log-normal accelerated failure-time candidate but were not assigned fabricated \(L_{80}\) values and were not point-scored.

**Table 1. Development data and evidence roles.**

| Source family | Chemistry | Role | \(p=50\) released cells | \(p=50\) observed / censored | \(p=100\) released cells | \(p=100\) observed / censored |
|---|---|---|---:|---:|---:|---:|
| MATR A123 fast charge | LFP/graphite | Development | 134 | 83 / 51 | 134 | 83 / 51 |
| ISU-ILCC ageing | NMC/graphite | Development | 249 | 203 / 46 | 243 | 203 / 40 |
| **Total** | Mixed | Development | **383** | **286 / 97** | **377** | **286 / 91** |

A 100-cell \(p=50\) and 78-cell \(p=100\) Tongji multi-chemistry prefix package had passed a separate process-sealing and schema audit. It was reserved as a candidate untouched holdout. Neither its model input, individual outcomes, nor scoring results were opened in the present study. It therefore contributed no fitted parameters, model choices, thresholds, or reported performance numbers.

### 2.3 Landmark eligibility and future-information isolation

Each released prefix had to contain an exact, gap-free grid of cycles \(1,\ldots,p\) for the physical cell. The cell had to remain at risk at the landmark under the source-specific frozen \(L_{80}\) rule, so an event at or before \(p\) was ineligible. An event observed after \(p\) yielded an uncensored \(L_{80}\) outcome. A cell that had valid follow-up after \(p\) but no observed threshold crossing was right-censored at its last valid follow-up. A cell with neither an event nor valid post-landmark follow-up was outcome missing and was not released for modelling.

Prefix features and outcome tables were physically separate. Prefix schemas prohibited columns that encoded lifetime, end of life, censoring, follow-up length, post-landmark measurements, or future-derived normalization. Package manifests recorded the source snapshot, generator, authorization receipt, row counts, and SHA-256 digest of every released file. The \(p=50\) and \(p=100\) packages were generated in independent source passes rather than deriving the shorter prefix by slicing the longer release.

### 2.4 Cross-source input proxy and engineered early-cycle features

The two sources did not expose an identical laboratory SOH measurement. In particular, the ISU daily cycling discharge quantity and the C/5 reference-performance-test capacity used to define \(L_{80}\) were different measurements. Treating both quantities as a common measured SOH would therefore be misleading. Before model fitting, we replaced the proposed common-SOH input with a cross-source early-cycling proxy:

\[
r_t=\frac{Q_{\mathrm{discharge}}(t)}{Q_{\mathrm{discharge}}(1)},
\qquad t=1,\ldots,p.
\]

We call \(r_t\) **relative cycling discharge retention**, not laboratory SOH. The source-specific reference-performance-test or nominal-capacity rule remained responsible for the \(L_{80}\) outcome. Thus, the predictor and the outcome were kept conceptually distinct.

Thirteen source-compatible features were derived using cycles \(1,\ldots,p\) only:

1. \(r_1\), \(r_{10}\), and \(r_p\);
2. \(r_p-r_1\);
3. the least-squares slope over cycles \(1,\ldots,p\);
4. the least-squares slope over the final ten prefix cycles;
5. the mean and population variance of first differences;
6. the natural logarithm of the population variance of \(r_t-r_{10}\) for \(t=10,\ldots,p\), with a numerical floor of \(10^{-12}\);
7. the minimum, maximum, mean, and population standard deviation over the prefix.

Feature validation required finite positive input capacities, unique physical-cell identities, an exact cycle grid, finite derived features, and no future or outcome field. Any scaling used by a model or risk-score component was fitted on the source training data only.

### 2.5 Candidate lifetime models and family-held-out selection

The executable V1 grid contained seven predeclared model classes:

1. source observed-event median;
2. ridge regression;
3. elastic-net regression;
4. random-forest regression;
5. histogram gradient-boosting regression;
6. Gaussian-process regression with RBF or Matérn-3/2 kernels and a white-noise component;
7. log-normal accelerated failure-time regression.

Ridge, elastic net, random forest, histogram gradient boosting, and Gaussian-process models used the 13 shared engineered features. The first six candidates were fitted to observed source events on the natural logarithm of \(L_{80}\). The log-normal accelerated failure-time candidate used both observed and right-censored source cases. This inclusion did not make the primary point evaluation censoring-aware: the main point risk remained restricted to observed \(L_{80}\) complete cases.

The frozen hyperparameter grids included ridge penalties from \(10^{-3}\) to \(10^2\); elastic-net penalties \(\{10^{-3},10^{-2},10^{-1}\}\) with \(l_1\) ratios \(\{0.1,0.5,0.9\}\); 500-tree random forests with three depth and three leaf-size settings and two feature-sampling settings; 12 histogram-gradient-boosting combinations; six Gaussian-process kernel/noise combinations; and five AFT penalties. Detailed grids are provided in the supplementary protocol.

Hyperparameters were selected using source-only inner cross-validation. Physical cells, not cycle rows, were split. Condition groups were used when sufficient groups were available; otherwise, a seeded five-fold physical-cell split was used. Five inner-split seeds and five model-repetition seeds were frozen. No held-out-family outcome was passed to the fit, preprocessing, interval-calibration, or score-building APIs.

Across the two development LODO folds, each candidate model was summarized first by campaign and then with equal campaign weight. The model-selection objective was the mean across the five model seeds of campaign-macro mean absolute log error, followed by the worst seed-level campaign error and the predeclared model order. This was development selection, not confirmation.

LSTM, temporal convolutional network, and BatteryLife CyclePatch [@Tan2025BatteryLife] slots were retained in the protocol but made ineligible for the V1 primary grid before formal fitting. The reasons were a missing pinned deep-learning environment and the absence of the per-cycle voltage/current/curve tensors required for an exact CyclePatch replication. We did not create a lower-information surrogate and label it as a replication.

### 2.6 Prefix-label ambiguity, domain distance, and predictive uncertainty

All selective scores were built within each LODO fold using source information only. Let \(z_p(x)\) be the 13-dimensional, source-standardized feature vector for cell \(x\). Three components were considered.

**Prefix-label ambiguity.** For each target cell, the \(k\) nearest observed-event source cells were found in Euclidean feature space. The dispersion of their \(\log L_{80}\) values was measured by either the median absolute deviation or interquartile range:

\[
A_p(x)=\operatorname{Dispersion}\{\log L_i:i\in N_k(z_p(x))\}.
\]

Source reference ambiguity scores excluded the cell itself. Unknown lifetimes from right-censored source cells were never used as neighbour labels.

**Domain distance.** The domain score was the median Euclidean distance from a target cell to its \(k\) nearest source cells. A source-only 0.99 quantile of leave-self-out source distances defined the support boundary. If a target cell was outside this boundary, its ambiguity component was marked non-identifiable and assigned the neutral source percentile 0.5; its domain component still carried the support failure.

**Predictive uncertainty.** The uncertainty component was obtained from source cross-fitted uncertainty or the candidate model's native predictive log scale, without using target outcomes.

Each raw component was converted to a mid-rank empirical percentile relative to its source cross-fitted reference distribution. The joint score was

\[
S(x)=\alpha S_A(x)+\beta S_D(x)+\gamma S_U(x),
\qquad \alpha+\beta+\gamma=1,
\]

with non-negative weights on a simplex grid with step 0.25. The grid combined \(k\in\{5,10,20\}\), two dispersion measures, and 15 weight triplets, yielding 90 configurations per landmark. Selection minimized development campaign-macro area under the risk--coverage curve (AURC), then worst-campaign risk at the requested 80% selective coverage, then distance from equal weights and fixed lexical rules.

The selected \(p=50\) configuration used \(k=10\), median absolute deviation, and weights \((0.25,0.25,0.50)\). The selected \(p=100\) configuration used \(k=5\), median absolute deviation, and weights \((0.50,0.50,0.00)\). The latter gave zero weight to predictive uncertainty; this was an outcome of development configuration selection and was not altered after observing H1/H2 results.

### 2.7 Point, selective, and interval metrics

The primary cell-level point loss was absolute natural-log lifetime error:

\[
e_i=\left|\log \widehat{L}_{80,i}-\log L_{80,i}\right|.
\]

This dimensionless metric treats proportional under- and over-prediction symmetrically. Secondary cycle-scale metrics were retained in machine outputs but were not used for the primary decisions.

For a risk score, cells were ordered from lowest predicted risk to highest. At accepted count \(k\), selective risk was the mean \(e_i\) among the first \(k\) cells. AURC was the unweighted mean of this risk over all \(k=1,\ldots,n\). At requested selective coverage 0.8, the accepted count was fixed as

\[
k_{0.8}=\max\{1,\lfloor0.8n\rfloor\}.
\]

Risk-score ties were broken with SHA-256 hashes of a frozen seed and unique physical-cell identity. This rule made computation deterministic but did not create scientific ranking information. Random rejection used 1,000 frozen-seed permutations.

Two abstention scenarios were kept distinct. First, a source threshold was derived from source cross-fitted scores at the ordered \(\lfloor0.8n_s\rfloor\)-th source score. All target scores less than or equal to that threshold were accepted, so boundary ties were allowed to raise actual coverage. Second, target-unlabelled batch ranking selected the lowest-scored target cells at the requested accepted count. The latter is transductive because it uses the target batch's unlabelled score distribution; it does not use target outcomes.

The H1 diagnostic asked whether the joint score ranked absolute log error using within-unit Spearman correlation. A correlation was reported as not estimable when either vector had fewer than two unique finite values. Undefined correlations were never replaced by zero, and constant-score units were never silently dropped.

The H2 development comparison included no rejection, random rejection, ambiguity only, domain only, uncertainty only, and the joint score. Negative values of “joint minus baseline” favoured the joint score. Physical cells were resampled within campaign in 2,000 paired bootstrap replicates, with the same resamples reused across methods and model seeds.

Ninety-percent source-calibrated intervals were constructed from absolute source cross-fitted log residuals. For \(m\) observed source calibration residuals and nominal coverage 0.9, the radius was the ordered residual at rank

\[
\min\{m,\lceil(m+1)\times0.9\rceil\}.
\]

The radius was applied symmetrically on the log scale around the target prediction. We report empirical interval coverage and mean log width. Because source and target families were not exchangeable and no target-labelled calibration was used, no distribution-free 90% cross-domain coverage guarantee was claimed [@Tibshirani2019CovariateShift; @Barber2023BeyondExchangeability].

### 2.8 Frozen-prefix perturbation analysis

The Week 13 robustness analysis evaluated whether small perturbations of the held-out target prefix changed the already selected development pipeline. It did not assess new source families and did not improve the evidence role. Eight scenarios were frozen:

- unperturbed baseline;
- independent relative-retention noise with standard deviation 0.0025, 0.005, or 0.01;
- deletion of 5%, 10%, or 20% of internal prefix cycles, followed by the frozen reconstruction rule;
- a combined 0.005-noise plus 10%-internal-missingness scenario.

Only cycles \(1,\ldots,p\) of the held-out development target were perturbed. Source training data, physical-cell cohorts, models, hyperparameters, score weights, thresholds, and intervals were not reselected. Five model seeds and five perturbation seeds yielded 25 seed combinations per landmark and scenario. Across 760 family--cell--landmark base units, the frozen prediction table contained 152,000 rows. Invalid perturbed prefixes numbered zero.

The predefined report summarized changes in mean absolute log error, AURC, 80%-coverage risk, empirical interval coverage, interval width, and abstention rate. No binary “robustness success” threshold was defined.

### 2.9 Post-result decision-stability supplement

After the predefined robustness averages were known, we added a clearly labelled post-result descriptive analysis. For each non-baseline scenario, source family, campaign, landmark, model seed, and perturbation seed, we compared the accepted set with the corresponding unperturbed baseline. The metrics were accepted-set Jaccard similarity, cell-level decision-flip rate, counts of both flip directions, and Spearman correlation between baseline and perturbed joint-risk scores. Correlation remained not estimable when either score vector was constant.

This supplement comprised 700 aligned comparison units: seven non-baseline scenarios, two landmarks, two families, five model seeds, and five perturbation seeds. It introduced no new outcomes, fitting, score selection, or threshold selection. Its results were not retroactively used as a preregistered success criterion.

### 2.10 Auditability and fail-closed execution

Each data release, fitted-fold output, source cross-fit, risk-score table, interval table, robustness prediction table, and final report was accompanied by file and/or canonical-content hashes. Truth-free predictions were frozen before outcome joining. Validators rejected duplicate identities, family overlap, future columns, altered row sets, non-finite values, mismatched hashes, and unauthorized stage transitions.

Three consequential failed attempts were preserved rather than overwritten:

1. Formal H1/H2 attempt A1 stopped before H1/H2 output because default CSV float parsing did not reproduce the canonical in-memory digest. Exact round-trip parsing recovered the existing digest; the LODO predictions were not regenerated.
2. Formal H1/H2 attempt A2 stopped after discovering constant risk scores in all H1 units. V6 recorded the failure without modifying the score.
3. Robustness attempts A1 and A2 respectively ended after truth-free prediction freeze and at a pre-metric campaign-index validation error. Final scoring reused the identical 152,000-row frozen prediction file after the mechanical V7/V8 corrections.

The untouched Tongji candidate package was not opened to resolve any development failure.

## 3. Results

### 3.1 Qualified development cohort under complete family shift

The two development releases provided 383 eligible cells at \(p=50\) and 377 at \(p=100\). The primary complete-case evaluation included 286 observed post-landmark \(L_{80}\) events at each landmark. The remaining 97 and 91 released cells, respectively, were right-censored and excluded from point-risk calculations. Thus, `right_censored_rows_point_scored=false` throughout the formal reports.

The family-held-out design created an unusually sharp shift. When MATR was held out, all model fitting and calibration came from the NMC/graphite ISU-ILCC source. When ISU-ILCC was held out, all fitting and calibration came from the LFP/graphite MATR source. Consequently, family, chemistry, protocol, and laboratory effects could not be disentangled. The results below diagnose pipeline behaviour under this complete shift; they do not estimate a chemistry-specific causal effect.

### 3.2 Baseline model selection did not yield low cross-family error

Table 2 gives the mean across the five frozen model seeds of campaign-macro mean absolute log error (MALE), along with the worst seed-level campaign error. Histogram gradient boosting was selected at \(p=50\), with mean campaign-macro MALE 0.5601. Random forest was selected at \(p=100\), with MALE 0.6666. The p100 random forest only narrowly outperformed histogram gradient boosting in the selection objective (0.6666 versus 0.6698).

**Table 2. Development LODO candidate-model results. Lower values are better.**

| Model | \(p=50\) mean MALE | \(p=50\) worst-seed campaign MALE | \(p=100\) mean MALE | \(p=100\) worst-seed campaign MALE |
|---|---:|---:|---:|---:|
| Source observed-event median | 0.9290 | 1.0384 | 0.9290 | 1.0384 |
| Ridge | 15.1284 | 28.8560 | 11.0447 | 20.7934 |
| Elastic net | 14.1300 | 26.9123 | 10.9189 | 20.4514 |
| Random forest | 0.7747 | 0.8224 | **0.6666** | **0.7760** |
| Histogram gradient boosting | **0.5601** | **0.8129** | 0.6698 | 0.8403 |
| Gaussian process | 0.8566 | 0.9069 | 0.8300 | 0.8537 |
| Log-normal AFT | 10.6207 | 18.7875 | 17.6894 | 32.3829 |

The extreme ridge, elastic-net, and AFT errors were retained. They indicate unstable cross-family extrapolation in this small two-family design; they do not establish that these model classes are generally unsuitable for battery lifetime analysis. Likewise, the AFT candidate's poor point score does not negate its censoring-aware likelihood role. It only shows that this implementation did not transfer well between these two sources.

### 3.3 H1 was not estimable because the joint risk score saturated

H1 required the joint score to provide a within-unit ordering that could be related to absolute log error. It did not. In every combination of landmark, held-out source family, and model seed, the joint score had exactly one unique value. All 20 primary units were therefore classified as `not_estimable_all_primary_units_constant_joint_risk`.

The prediction errors themselves were not constant: for example, the 83-cell MATR \(p=50\) units contained 77 unique absolute log errors, whereas the joint risk score contained one unique value. An illustrative 83-event unit consequently had `risk_score_tie_count=82`. The inability to calculate Spearman correlation was caused by score saturation, not by absence of error variation.

No undefined correlation was imputed, no primary unit was dropped, and no H1 bootstrap was performed. The formal result was:

\[
\text{H1 status} = \text{not estimable}, \qquad
\text{H1 supported} = \text{false}.
\]

This result removed prefix-label ambiguity as a supported predictive contribution in the present configuration.

### 3.4 The joint abstention score did not improve development risk

At \(p=50\), ambiguity-only, domain-only, uncertainty-only, and joint rankings were identical. Their median-seed campaign-macro AURC was 0.5572 and their risk at requested 80% selective coverage was 0.5584. All joint-minus-single point differences and paired bootstrap intervals were exactly zero. The deterministic risk--coverage curve therefore reflected the frozen identity-hash tie-break among constant scores, rather than an identified risk ordering.

At \(p=100\), uncertainty-only ranking performed better than the selected joint score. The median-seed campaign-macro AURC was 0.6500 for uncertainty only and 0.6783 for the joint score. The corresponding 80%-coverage risks were 0.6328 and 0.6786. Joint minus uncertainty was therefore +0.0283 for AURC and +0.0458 for 80%-coverage risk, where positive values indicate that the joint score was worse. The paired 95% bootstrap interval was [-0.0211, +0.0944] for AURC difference and [+0.0107, +0.0850] for 80%-coverage risk difference.

**Table 3. Median-seed development selective performance. Lower values are better.**

| Landmark | Method | Campaign-macro AURC | Risk at requested 80% coverage |
|---:|---|---:|---:|
| 50 | Random rejection | 0.5603 | 0.5602 |
| 50 | Ambiguity only | 0.5572 | 0.5584 |
| 50 | Domain only | 0.5572 | 0.5584 |
| 50 | Uncertainty only | 0.5572 | 0.5584 |
| 50 | Joint | 0.5572 | 0.5584 |
| 100 | Random rejection | 0.6734 | 0.6731 |
| 100 | Ambiguity only | 0.6783 | 0.6786 |
| 100 | Domain only | 0.6783 | 0.6786 |
| 100 | Uncertainty only | **0.6500** | **0.6328** |
| 100 | Joint | 0.6783 | 0.6786 |

The source-threshold action was also unusable across families. At \(p=50\), campaign-macro eligible coverage was 100% for ambiguity, uncertainty, and joint thresholds but 0% for the domain threshold. At \(p=100\), ambiguity accepted 100%, domain and joint accepted 0%, and uncertainty accepted only approximately 3.7%--6.1% across model seeds. These outcomes were retained rather than forcing nominal 80% coverage by post-hoc threshold adjustment.

Taken together, the development evidence did not support H2. This is a development conclusion; no untouched-holdout H2 score was generated.

### 3.5 Source-calibrated 90% intervals under-covered in the held-out family

The nominal 90% source-calibrated intervals did not retain 90% empirical coverage under complete family shift. Mean campaign-macro empirical coverage across model seeds was 0.6275 at \(p=50\) and 0.5255 at \(p=100\). Mean log interval widths were 1.4705 and 1.1759, respectively.

Coverage was highly asymmetric by held-out family. At \(p=50\), MATR coverage was 0.9398, whereas ISU-ILCC coverage was 0.3153. At \(p=100\), coverage varied across model seeds but remained systematically much lower for ISU-ILCC than for MATR. Wider intervals therefore did not produce stable cross-family calibration.

These values are empirical complete-case results only. They do not satisfy, and were not presented as, a formal cross-domain conformal guarantee.

### 3.6 Frozen small perturbations changed average metrics little but did not establish reliability

The unperturbed robustness baseline reproduced the selected development results. Mean point MALE, AURC, 80%-coverage risk, and empirical interval coverage were 0.5601, 0.5572, 0.5584, and 0.6275 at \(p=50\); the corresponding \(p=100\) values were 0.6666, 0.6739, 0.6733, and 0.5255.

Across the seven non-baseline perturbations, average metric changes were numerically small relative to the baseline errors. At \(p=50\), 0.01 relative-retention noise produced the largest positive mean MALE and AURC changes, +0.00706 and +0.00769. At \(p=100\), 20% internal missingness increased mean MALE by +0.00287, while 0.01 noise increased AURC by +0.00402 and reduced empirical interval coverage by -0.01419. Some smaller perturbations produced negative error deltas; these descriptive fluctuations were not interpreted as beneficial noise effects.

The perturbation analysis therefore supports only the statement that **mean metrics changed little within the frozen perturbation range**. It cannot establish accurate lifetime prediction, useful abstention, adequate interval calibration, robustness to new families, or operational reliability. A pipeline can be stably poor.

### 3.7 Apparent decision stability was a deterministic tie artefact

The post-result supplement initially appeared reassuring: across all 700 perturbation-versus-baseline comparison units, the minimum accepted-set Jaccard similarity was 1.0 and the maximum cell-level decision-flip rate was 0.0. No cell changed from accept to abstain or from abstain to accept.

However, every baseline and perturbed joint-risk vector in all 700 units had exactly one unique value. Risk-rank correlation was therefore not estimable in 700/700 units; the estimable fraction was zero. Applying the same frozen SHA-256 tie-break to the same physical identities mechanically selected the same cells, producing Jaccard 1 and zero flips without any risk-score information.

This finding changes the interpretation of decision stability:

\[
\text{identical accepted sets under a constant score}
\;\not\Rightarrow\;
\text{a stable or reliable selective predictor}.
\]

Accepted-set metrics must be reported together with score uniqueness, maximum tie proportion, and rank identifiability.

### 3.8 Integrated failure chain and scientific stopping decision

The development evidence formed a coherent failure chain:

1. each LODO fold had only one source family and a complete family/chemistry shift;
2. selected point-prediction errors remained substantial;
3. the joint risk score saturated in all primary H1 units;
4. transferred source thresholds produced all-accept, all-abstain, or near-all-abstain behaviour;
5. nominal 90% source-calibrated intervals under-covered the held-out family;
6. apparently stable accepted sets were generated by a deterministic tie-break, not an informative ordering.

Accordingly, we stopped the old H2 confirmation path before opening the untouched Tongji candidate input or outcomes. This was a scientific fail-closed decision, not a missing-authorization event. The present evidence supports an auditable account of failure modes under complete dataset shift; it does not support superiority of the proposed joint score or external validation of the lifetime predictor.

### 3.9 Implications for the next prospective protocol

Before any new untouched evaluation, the next protocol will require at least five independent source families, with at least three used for development and at least two retained as untouched holdouts. It will make \(p=100\) primary and \(p=50\) secondary, while leaving the present frozen analysis unchanged. Prospective gates will include a minimum number of unique risk scores, a maximum tie proportion, non-degenerate source-threshold coverage, rejection rates strictly between zero and one, decision-stability metrics, and minimum benefit relative to random and no rejection.

The next benchmark will also need stronger battery-specific and cross-domain baselines, including Severson \(\Delta Q(V)\), BatteryLife/CyclePatch, BatLiNet [@Zhang2025BatLiNet], general domain-generalization methods, and survival models. Most importantly, it must either promote censoring-aware tasks and metrics to the primary analysis or explicitly restrict its claims to cells with observed \(L_{80}\) during follow-up.

## Data and code availability statement (draft)

The analysis code, frozen protocol records, machine-readable aggregate reports, figure data, and failure logs are being organized for a reproducibility package. Raw public battery data are not redistributed in the manuscript repository; users will be directed to the original providers and must reproduce the source-specific qualification steps. The untouched Tongji candidate package was not opened or scored in the present analysis. Exact public-release paths and repository revision will be inserted after the Week 19 reproducibility audit.

## Reporting boundary

This manuscript component reports development evidence from two public source families. It does not demonstrate performance on a real energy-storage station, a commercial LFP product, or a 15--25-year field lifetime. It does not claim that conformal intervals retain nominal coverage under arbitrary dataset shift. It does not describe the process-sealed candidate as independent external validation, and it does not treat right-censored cases as known lifetimes.
