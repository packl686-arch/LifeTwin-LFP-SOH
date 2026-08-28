# Selective early-life ranking under source shift: a four-family battery benchmark with a prospective process-sealed holdout

## Manuscript status

**Study type:** positive efficacy manuscript in preparation  
**Evidence cut-off:** 28 August 2026  
**Primary current result:** A72R2 prospective process-sealed RWTH internal holdout  
**Post-result attribution:** A74 same-pair source/difficulty/margin analysis; no new training or truth access  
**Historical artifacts:** V1 complete-case analyses and the A35R1/A44R2 audit manuscript are retained as historical or supplementary evidence and are not used as the primary efficacy claim.  
**Important boundary:** this paper evaluates early-life *pairwise remaining-life ordering* on source-specific observation coordinates. It does not claim a pooled physical-cycle L80 estimand, external validation, or blinded validation.

## Abstract

Early-life battery lifetime prediction is useful only when a model can rank future outcomes for a new source without silently borrowing source identity, future labels, or an incompatible measurement clock. We present LifeTwin, a selective pairwise ranking pipeline that uses the first five valid capacity checks, equalizes the contribution of source families during development, and rejects a source when the frozen score is outside the supported training domain. Four public development families were used to train a nine-feature logistic ranking model and a fixed random-forest comparator. The model was frozen before any RWTH holdout truth access. A71R3 then created a pre-truth prediction commitment for all 48 RWTH cells; A72R2 subsequently opened only the allowed later capacity-check sessions and scored the committed predictions.

On 603 identifiable accepted pairs from 48 RWTH cells, the primary model reached accuracy 0.9536 and AUC 0.9872. The random-forest comparator reached 0.9519 and 0.9798, while the direct fifth-capacity comparator reached 0.9536 and 0.9849. The post-result A74 attribution used exactly the same accepted pairs for all models and showed that the primary score is the pooled-logistic score by construction. Relative to the direct comparator, accuracy was identical, AUC was higher by 0.0023, but log loss (0.2173 versus 0.2052) and Brier score (0.0588 versus 0.0565) were worse. Across eight frozen margins from 0.00 to 0.40, no predeclared RWTH stratum with at least 25 pairs showed simultaneous accuracy and AUC gains. The machine-readable conclusion is therefore `no_clear_general_holdout_value_add_over_direct_pos5`, not model superiority. Of 818 pairs accepted at the result-informed development margin of 0.10, 215 were not identifiable under the pre-declared interval-overlap rule and were reported rather than forced into a label. The RWTH endpoint was a valid 2-A CU/CUv2 capacity-check ordinal, not a physical cycle coordinate; the result is a prospective process-sealed internal holdout, not external or blinded validation. Cross-source absolute-L80 comparability remains blocked. The evidence establishes task predictability and an auditable prediction-before-truth evaluation, while model-specific incremental value remains unproven.

**Keywords:** battery lifetime; early-life prediction; pairwise ranking; source shift; selective prediction; interval censoring; process-sealed holdout; uncertainty

## 1. Introduction

Battery degradation experiments are long, while engineering decisions often need to be made after only a few capacity checks. The practical question is not simply whether a model can fit a familiar laboratory. It is whether early measurements can correctly order two cells from a source that was not used for model fitting, and whether the system can refuse a decision when the source is outside the supported domain.

The established Delta-Q(V) representation demonstrated that informative degradation features can be extracted before an obvious capacity drop [@Severson2019DataDriven]. Statistical-learning work subsequently improved interpretability [@Attia2021Statistical], while recent deep and cross-condition methods expanded the range of operating conditions [@Zhang2025BatLiNet; @Tan2025BatteryLife]. These studies motivate a stricter question for deployment-oriented research: does the apparent gain survive a complete source-family boundary, a pre-truth prediction commitment, and a comparator evaluated on exactly the same identifiable pairs?

LifeTwin addresses this question with four design choices. First, each feature is computed only from a short prefix of five valid capacity checks. Second, pair weights are equalized by source family during development so that a large family cannot dominate the objective. Third, the model emits a probability only inside a frozen distance/support gate; otherwise it rejects the pair. Fourth, the final model is committed before the later RWTH endpoint records are opened. The result is a ranking estimand rather than a claim that heterogeneous source coordinates are interchangeable physical cycles.

The present manuscript is intentionally separate from the earlier evidence-audit manuscript. The audit remains useful for documenting endpoint and observation-process boundaries. Here the main question is positive efficacy: can the frozen four-family ranking model produce useful ordering on one previously untouched process-sealed source, and does it add predictive value beyond direct prefix and nonlinear comparators evaluated on exactly the same truth-identifiable pairs? A74 addresses the second part explicitly and prevents task predictability from being misreported as model-specific superiority.

## 2. Study questions and estimand

### 2.1 Primary question

For two cells with five valid early capacity checks, does the LifeTwin score correctly identify which cell reaches the later capacity-threshold crossing earlier on the target source's declared observation coordinate?

### 2.2 Pairwise estimand

Each cell has an endpoint represented as either an interval event `(L, R]` or a right-censoring bound `C`. For an accepted pair, the truth label is created only when the two endpoint intervals are separable under the frozen rule:

- event versus event: one first-crossing upper bound is no later than the other cell's lower bound;
- event versus censor: the event upper bound is no later than the censor bound;
- overlapping intervals and censor versus censor: not identifiable and excluded from scoring.

The estimand is therefore the probability that cell *i* reaches the source-specific threshold crossing earlier than cell *j*, conditional on the pair being identifiable. This is not a pooled absolute L80 estimand.

### 2.3 Selective decision

The primary model issues a pair probability when `|p - 0.5| >= 0.10` and the pair lies within the frozen source-expert support distance. Otherwise it rejects the pair. Rejection is an explicit output, not an unreported missing prediction. The development selector was frozen from immutable development OOF rows before the A67 final model and A71R3 RWTH prediction commitment, but the value 0.10 itself was selected after development results were seen. A74 therefore reports all margins `0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40` and does not treat 0.10 as prospective.

## 3. Data and evidence roles

### 3.1 Development families

The current four-family model used the following source-specific rows and threshold-crossing labels. Counts are observation-defined and source-specific; they must not be read as interchangeable physical-cycle L80 labels.

| Development family | At risk | Interval events | Right-censored | Prefix feature coordinate | Role |
|---|---:|---:|---:|---|---|
| FARASIS_COMMERCIAL_NMC | 117 | 58 | 59 | grouped RPT ordinal after the fifth unique RPT | Development family |
| MATR_A123_FASTCHARGE | 134 | 83 | 51 | source observation coordinate | Development family |
| MICHIGAN_BATTERY_LAB_NMC | 40 | 40 | 0 | source observation coordinate | Development family |
| UCONN_ISU_ILCC_AGING | 189 | 174 | 15 | sparse RPT/raw-cycle source coordinate | Development family |

The four rows above are model-development evidence, not four interchangeable L80 instruments. The current absolute-L80 cross-source comparability gate remains blocked because measurement class, coordinate scale, inspection density, and censoring mechanism differ.

### 3.2 RWTH holdout

RWTH was kept as an irreversible `RWTH_NMC` process-sealed internal holdout. It contains 48 physical cells. The endpoint uses valid `TBA_CU`/`TBA_CUv2` 2-A capacity-check sessions. The coordinate is the ordinal of valid capacity checks, not a physical cycle number. Five prefix sessions per cell were used for the committed features; later allowed sessions were opened only after A71R3 had sealed predictions.

The endpoint flow was:

`48 total cells -> 48 at risk -> 48 interval events + 0 right-censored`.

The pair table contained 818 accepted primary pairs. The frozen truth rule identified 603 pairs and left 215 pairs unidentifiable because their intervals overlapped or both were censored. All 603 identifiable pairs were scored for the primary model, random forest, and direct fifth-capacity comparator on the same rows.

### 3.3 Evidence chronology

1. A65 evaluated four-family source-held-out diagnostics and found that its conservative OOD gate rejected all four held-out sources.
2. A66 selected a fixed confidence/rejection rule from immutable development OOF rows; it issued Farasis, MATR, and ISU and rejected Michigan. This was result-informed development selection, not an independent validation result.
3. A67 retrained and sealed the final four-family model before any RWTH member listing, payload, endpoint, or truth access. The primary model digest is `c996e42f11c15f1e69d98c0ed5f297ed4680e31c6c2bcbc56353704dc5f6ddeb`.
4. A71R3 generated the prediction commitment for 48 RWTH cells before truth access.
5. A72R2 opened the permitted later sessions and scored the committed probabilities. A read-only semantic validator independently recomputed the pair counts and metrics from the sealed payload.
6. A74 was frozen after A72R2 was known and performed no refit or new truth access. It compared the primary, pooled logistic, direct position-5, and random forest on identical accepted pair identities by source, difficulty stratum, and eight fixed margins.

This chronology makes the RWTH result prospective with respect to truth access, while still distinguishing it from an external or blinded validation study.

### 3.4 D-drive lineage and current use

The D-drive objects are not one homogeneous 40-GB training set. FastCharge/MATR and ISU raw data entered the historical V1 development release and are also represented in the current A67 source-specific development model. The newer custody, wrapper, Stanford, NASA, CALCE, SNL, HUST and duplicate objects were either used only for bounded metadata/endpoint diagnostics, retained as a holdout, or excluded after a frozen gate. The machine-readable boundary is `reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R7_20260828.json`. This distinction prevents historical V1 training from being incorrectly reported as current pooled L80 training, while still giving credit for the data that genuinely produced the present positive result.

## 4. Prefix representation and models

### 4.1 Outcome-free prefix features

For each cell, the model uses only the first five valid prefix capacity checks and an outcome-free within-cell reference. The nine features are:

1. normalized capacity at positions 1--5;
2. position-1-to-position-5 change;
3. position-1-to-position-5 slope;
4. interquartile range over the first five normalized capacities;
5. valid-observation count in the five-position window.

No later endpoint, final lifetime, recovery, censoring, or holdout truth field enters the prefix matrix. The final A67 logistic model has `C=0.001`, zero intercept, family-equal pair weights, and an acceptance margin of 0.10. Its probability for an ordered pair is the sigmoid of the scaled feature difference.

### 4.2 Comparators

The primary model is compared with two frozen alternatives:

- **Direct position-5 capacity rank:** orders cells by normalized fifth capacity, with a training-derived scale for probability conversion. It is intentionally simple and uses the same prefix exposure.
- **Random forest:** 500 trees, maximum depth 4, square-root feature subsampling, minimum leaf size 5, fixed random seed `20260828`, and the same nine-feature input and family-equal pair construction.

The comparisons are pair-matched: a metric is computed only from the same identifiable RWTH pairs for all three models.

## 5. Development evidence

### 5.1 Four-source OOD diagnostic (A65)

A65 used four source-family folds but its primary conservative support gate rejected all four held-out families. The exploratory family-macro metrics over the full A65 OOD diagnostic were:

| Model | Accuracy | AUC | Log loss | Interpretation |
|---|---:|---:|---:|---|
| Family-equal pooled logistic | 0.7296 | 0.7790 | 0.5973 | OOD diagnostic; advance gate failed |
| Family-equal random forest | 0.7038 | 0.7238 | 0.6344 | OOD diagnostic |
| Direct normalized position-5 rank | 0.5673 | 0.5924 | 0.6058 | OOD diagnostic |

These values are not presented as successful LODO evidence because the advance gate failed. Their role is to motivate an explicit support/rejection layer and to prevent a zero-coverage selector from being mistaken for a high-performing model.

### 5.2 Confidence-gated development diagnostic (A66)

A66 applied a fixed confidence selector to immutable A65 OOF rows. It issued three families and rejected Michigan. On the same accepted pairs within the issued families:

| Model | Accuracy | AUC | Log loss |
|---|---:|---:|---:|
| Pooled logistic | 0.8723 | 0.8782 | 0.5055 |
| Random forest | 0.8218 | 0.8655 | 0.5621 |
| Direct position-5 rank | 0.6283 | 0.6407 | 0.5067 |

A66 is a result-informed development diagnostic. It is included to make the route to A67 transparent, not as a second independent holdout.

### 5.3 Post-result source-stratified attribution (A74)

A74 replaced the A66 family-macro summary with a pair-matched source view. The primary score and pooled-logistic score are identical by construction, so their same-pair scoring difference is exactly zero. At the retained margin of 0.10, the primary-versus-direct comparison was heterogeneous:

| Source | Accepted / identifiable pairs | Primary accuracy | Direct accuracy | Primary AUC | Direct AUC | Interpretation |
|---|---:|---:|---:|---:|---:|---|
| Farasis | 2,418 / 3,329 | 0.7833 | **0.8404** | 0.7421 | **0.9092** | Direct position-5 was clearly better |
| MATR | 5,387 / 7,024 | **0.9844** | 0.1973 | **0.9960** | 0.1237 | Pooled model was clearly better |
| Michigan | 0 / 777 | NA | NA | NA | NA | The selector rejected the entire source at 0.10 |
| ISU | 6,397 / 14,813 | 0.8493 | 0.8473 | 0.8964 | 0.8891 | Small point differences only |
| RWTH holdout | 603 / 749 | 0.9536 | 0.9536 | 0.9872 | 0.9849 | Accuracy tied; small AUC difference |

This pattern rules out a universal feature-value claim. The trajectory model adds substantial source-specific signal on MATR, loses to the direct comparator on Farasis, is nearly tied on ISU, cannot issue Michigan at the retained margin, and has no accuracy gain on RWTH. Cross-source macro averages would hide this heterogeneity and are not used as evidence of general superiority.

## 6. Prospective process-sealed RWTH result

### 6.1 Primary result

The A72R2 semantic validator recomputed the metrics from the committed prediction and truth payload. Results are shown for the same 603 identifiable pairs:

| Model | Accuracy | AUC | Log loss | Brier score | Scored pairs | Relative interpretation |
|---|---:|---:|---:|---:|---:|---|
| LifeTwin primary / pooled logistic | 0.9536 | **0.9872** | 0.2173 | 0.0588 | 603 | Frozen before RWTH truth access |
| Direct position-5 rank | 0.9536 | 0.9849 | **0.2052** | **0.0565** | 603 | Accuracy tied; AUC lower by 0.0023; probability scores better |
| Random forest | 0.9519 | 0.9798 | 0.2717 | 0.0687 | 603 | Small point deficits on all four metrics |

The primary model did not improve point accuracy over the direct comparator. It produced a small AUC gain but worse log loss and Brier score. Accordingly, A74 classifies the holdout result as `no_clear_general_holdout_value_add_over_direct_pos5`. The fifth capacity check already separated most accepted pairs; the nine-feature score did not establish broad incremental value on this holdout.

### 6.2 Coverage and unidentifiable pairs

Of 818 accepted pairs, 603 (73.7%) were identifiable and 215 (26.3%) were not. The 215 pairs were not assigned artificial labels. This preserves the interval-overlap estimand but means that the score describes the identifiable-pair population, not every possible pair in the holdout.

### 6.3 Holdout integrity

The A71R3 prediction commitment completed at `2026-08-28T02:39:36.645385Z` UTC. RWTH truth access began at `2026-08-28T02:53:17.750981Z` UTC. The read-only semantic validator returned `validation_status=passed` and independently matched all three metric triplets. The holdout is process-sealed and prospective with respect to truth access; it is not external, blinded, or independent institutional validation.

### 6.4 Conditional cell-cluster uncertainty

As a supplementary diagnostic, A73 resampled the 48 physical cells 5,000 times with replacement and weighted each pair by the multiplicities of its two cells. This keeps the A72R2 predictions fixed and therefore does not include model refitting, fold selection, or hyperparameter uncertainty. The percentile intervals were broad but informative: primary AUC median 0.9899 (2.5--97.5%: 0.9534--1.0000), direct position-5 AUC median 0.9884 (0.9445--1.0000), and random-forest AUC median 0.9832 (0.9349--1.0000). The paired primary-minus-direct AUC interval was -0.0012 to 0.0105, and primary-minus-random-forest was -0.0040 to 0.0299. Thus the observed AUC advantage is compatible with a small gain but is not presented as statistically significant. This is a conditional fixed-prediction cluster-bootstrap interval, not an algorithm-level confidence interval or external-generalization guarantee.

### 6.5 Margin and pair-difficulty sensitivity (A74)

The eight frozen RWTH margins yielded the following same-pair comparison. Coverage uses all 749 truth-identifiable committed pairs as the denominator:

| Margin | Accepted pairs | Coverage | Primary accuracy | Direct accuracy | Primary AUC | Direct AUC |
|---:|---:|---:|---:|---:|---:|---:|
| 0.00 | 749 | 1.0000 | 0.8999 | 0.9039 | 0.9725 | 0.9715 |
| 0.05 | 677 | 0.9039 | 0.9350 | 0.9350 | 0.9798 | 0.9782 |
| 0.10 | 603 | 0.8051 | 0.9536 | 0.9536 | 0.9872 | 0.9849 |
| 0.15 | 523 | 0.6983 | 0.9675 | 0.9675 | 0.9942 | 0.9923 |
| 0.20 | 464 | 0.6195 | 0.9871 | 0.9871 | 0.9974 | 0.9971 |
| 0.25 | 406 | 0.5421 | 0.9975 | 0.9975 | 1.0000 | 1.0000 |
| 0.30 | 373 | 0.4980 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |
| 0.40 | 272 | 0.3632 | 1.0000 | 1.0000 | 1.0000 | 1.0000 |

Higher margins selected easier pairs and increased both models' accuracy, but did not create a robust model-specific gain. In the low-confidence `[0.00,0.05)` stratum (72 pairs), direct position-5 was better in accuracy by 0.0417 and AUC by 0.0518. In `[0.10,0.20)` (139 pairs), accuracy tied while primary AUC was higher by 0.0381. For truth-ordinal separation, all 385 zero-gap pairs tied in accuracy with a primary AUC difference of 0.0038; all larger-gap strata were perfect ties. All RWTH event intervals had width one, so interval-width stratification was degenerate. No predeclared stratum with at least 25 pairs showed simultaneous primary accuracy and AUC gains over direct position-5.

## 7. Interpretation

The result supports three limited claims.

First, a short five-check capacity prefix contains enough information to rank many later RWTH capacity-check outcomes, even though RWTH was not used in development. Second, the auditable prediction-before-truth sequence worked: A67 was frozen, A71R3 committed predictions, and A72R2 opened truth afterward. Third, source-specific attribution is essential: the pooled model was highly useful on MATR, harmful relative to direct position-5 on Farasis, nearly tied on ISU, rejected Michigan at margin 0.10, and showed no clear general incremental value on RWTH.

The result does not support five stronger claims. It does not establish model superiority over direct position-5, a common physical cycle-100 coordinate, a pooled absolute L80 model, a universal calibration guarantee, or external validation. It also does not show that the model will transfer to an unseen chemistry, laboratory, or planned inspection schedule. The remaining 215 unidentifiable accepted pairs and 128 invalid later-session records are part of the observed RWTH process and remain in the report.

### 7.1 Tongji failure attribution without reopening Tongji

A74 used only the frozen A64 aggregate and development-side A49/A62 evidence. Chemistry mixture remains unresolved because the aggregate provides NCA/NCM/blend counts but no chemistry-stratified pair scores. Endpoint and observation-coordinate mismatch is a supported plausible mechanism, not a causal finding: A49 shows different measurement classes, coordinate systems, delayed-entry prevalence, and inspection widths across development sources, while A64 used a different dense cycle-based target process. Prefix-information or probability-extrapolation failure is also plausible because A62 had already rejected Michigan and A64 selection increased rather than reduced risk; aggregate evidence cannot separate weak prefix information from scale or directional transport failure. Tongji was not reopened, prediction signs were not reversed, and the later A67/RWTH result does not rehabilitate the different A63 model.

## 8. Comparison with direct literature

Severson's Delta-Q(V) work established an influential battery-specific early-life representation [@Severson2019DataDriven]. BatteryLife and BatteryML provide broader datasets and benchmark infrastructure [@Tan2025BatteryLife; @Zhang2024BatteryML], while BatLiNet reports cross-condition deep learning [@Zhang2025BatLiNet]. Retrieval and conformal studies provide complementary uncertainty ideas [@Zou2026Retrieval; @Liu2026BatteryConformal]. Recent meta-learning, foundation-model, and discovery-learning work expands target adaptation or experimental design [@Zhang2026MetaLearning; @Zhang2026FoundationCrossDataset; @Zhang2026DiscoveryLearning].

LifeTwin's current evidence should be distinguished on the exact task rather than by claiming broad superiority. The present result uses interval-derived pair truth, source-family separation, a pre-truth prediction commitment, and a direct prefix comparator on identical identifiable rows. A fair head-to-head comparison with each literature model under this endpoint, fold, target exposure, and budget remains future work; methods not reproduced under the same conditions are explicitly not declared inferior.

## 9. Limitations and next efficacy experiments

The current prospective result justifies continuing the efficacy-paper route but is not yet a final Q1 submission. The following experiments are required before submission:

1. **Group-aware uncertainty:** repeat the nested evaluation with campaign/protocol/batch clusters where available, and report cluster-level intervals rather than treating 603 pairs as 603 independent cells.
2. **Prospective ablations:** A74 completed the result-seen same-pair attribution required to diagnose current value. Any new removal of family-equal weights, trajectory features, or the interval rule must be frozen before refitting and reported in full.
3. **Fair strong baselines:** implement Severson Delta-Q(V), a survival/AFT baseline, and any BatteryLife/CyclePatch or BatLiNet comparator that can be executed under the same prefix, endpoint, split, and budget. If a comparator cannot be made fair, document the exact missing field or license constraint.
4. **Uncertainty and costs:** freeze a source-level uncertainty score, risk--coverage curve, and rejection-cost matrix. A51R5's fixed-OOF bootstrap remains supplementary conditional uncertainty, not an algorithm-level confidence interval.
5. **Second untouched holdout:** RWTH is a process-sealed internal holdout. A second untouched family or a genuinely external protocol is needed for a stronger generalization claim; Tongji was already consumed and will not be reused.
6. **Measurement and coordinate sensitivity:** either establish a common estimand across sources or keep the primary claim explicitly source-specific. No source will be relabelled as physical-cycle L80 merely to increase the family count.

## 10. Reproducibility and evidence map

Primary machine evidence:

- A67 final model commitment: `research/early_cycle_shift/q1_v2_outputs/a67_final_four_source_model_a1/final_model_commitment.json`;
- A71R3 prediction commitment: `research/early_cycle_shift/q1_v2_outputs/a71r3_rwth_prefix_prediction_commitment_a1/`;
- A72R2 score: `research/early_cycle_shift/q1_v2_outputs/rwth_a72r2/`;
- A72R2 read-only semantic validation: `research/early_cycle_shift/reproducibility/A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json`;
- A73 conditional cell-cluster uncertainty supplement and execution receipt: `research/early_cycle_shift/reproducibility/A73_RWTH_CELL_CLUSTER_BOOTSTRAP_20260828.json` and `research/early_cycle_shift/reproducibility/A73_RWTH_CELL_CLUSTER_BOOTSTRAP_RECEIPT_20260828.json`;
- A74 same-pair attribution, all margin/difficulty rows, Tongji aggregate-only attribution and report: `research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1/`;
- A74 read-only exact recomputation: `research/early_cycle_shift/reproducibility/A74_ATTRIBUTION_ABLATION_SEMANTIC_VALIDATION_20260828.json`;
- current evidence map: `research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_A72R2_RWTH_HOLDOUT_SCORE_20260828.json`.

The A72R2 score payload is bound to the prediction commitment and reports all relevant hashes. The current research state records one interval internal holdout, four source-specific pairwise development model families, zero current absolute-L80 comparable families, and zero external or blinded validation families. These state fields are not a negative-paper conclusion; they define exactly which positive result is being claimed.

## 11. Conclusion

LifeTwin's first current-generation efficacy result is a prospective process-sealed RWTH internal holdout score. A model trained on four source families using only five early capacity checks achieved 0.9536 accuracy and 0.9872 AUC on 603 identifiable accepted pairs. A74 then showed, on exactly the same pairs, that accuracy tied direct position-5, the AUC gain was only 0.0023, probability scores were worse, and no predeclared margin/difficulty stratum demonstrated simultaneous accuracy and AUC gains. The defensible contribution at this stage is therefore task predictability plus an auditable source-shift prediction-before-truth and rejection framework; general model-specific value over the simple direct comparator is not established. This is not a claim of physical-cycle L80 universality or external validation. Prospective ablations, fair literature baselines, group-aware inference, and genuinely new external data are still required before a final JCR Q1 submission decision.

## References and machine-readable citation source

Citation keys are resolved from `research/early_cycle_shift/literature/references.bib`. The direct-comparator metadata and execution boundary are maintained in `DIRECT_COMPETITOR_MATRIX_V2_20260826.csv` and `DIRECT_COMPETITOR_CITATION_MAP_V2_20260826.csv`. The current manuscript must be rendered with a citation processor before submission; unresolved citation keys are a release failure.
