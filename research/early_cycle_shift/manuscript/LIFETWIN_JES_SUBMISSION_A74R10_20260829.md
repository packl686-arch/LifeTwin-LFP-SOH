---
title: "Identifiability-gated early-life battery ranking exposes source-dependent reversals across heterogeneous ageing tests"
short-title: "When to issue early-life battery rankings"
date: 2026-08-29
---

# Identifiability-gated early-life battery ranking exposes source-dependent reversals across heterogeneous ageing tests

**Authors:** Yicheng Zhang; Jincheng Liu

**Affiliation:** School of Electrical and Automation Engineering, East China Jiaotong University, Nanchang 330013, Jiangxi, China

**Corresponding author:** To be designated in the submission system.

## Highlights

- The same early-life score reverses direction across battery source families.
- Same-pair scoring separates task feasibility from incremental model value.
- Overlapping outcome bounds are refused, never forced into artificial labels.
- A confidence gate converts uncertain rankings into explicit refusals.
- Predictions committed before truth keep both holdout outcomes binding.

## Abstract

Battery ageing studies measure capacity on incompatible schedules; a ranking that appears stable in a pooled evaluation can nevertheless change direction from one source family to another. We evaluated a frozen, family-equal pairwise logistic score built from nine features of the first five normalized capacity checks, under source-family isolation, interval-order identifiability, confidence-margin issuance, and prediction-before-truth commitments. Four development families supplied source-specific, observation-defined threshold-crossing intervals; direct position-5 and a random forest served as same-pair comparators. Primary and pooled probabilities are identical; the primary procedure adds issuance. At the result-informed 0.10 margin, the pooled score favored MATR, direct position-5 favored Farasis, ISU was near-tied, and Michigan triggered refusal; at margin 0.00 every identifiable Michigan pair was issued, so the refusal reflects the margin acting on compressed probabilities rather than an intrinsic property of that source. The complete eight-margin grid is reported. On 603 issued, identifiable RWTH pairs, pooled and direct accuracy tied at 0.9536; pooled AUC was 0.9872 versus 0.9849, while log loss (0.2173 versus 0.2052) and Brier score (0.0588 versus 0.0565) favored direct on the frozen direct-comparator scale. Coverage declined from 100% at margin 0.00 to 36.3% at 0.40. An earlier committed Tongji sequence failed its gate and remained consumed. These source reversals show why a battery ranking should be released only when source behavior and prediction chronology support issuance, and why a result should be scored only when later-order identifiability makes the comparison well posed. Both holdouts were internally process-sealed, not external or blinded validation. The results concern observation-defined order rather than physical-cycle or absolute-L80 (80%-of-reference crossing) prediction and do not establish model superiority.

**Keywords:** battery ageing; energy-storage testing; early-life ranking; source shift; selective prediction; interval censoring

## 1. Introduction

Cell ageing experiments can occupy test channels for months or years, while engineering teams must decide much earlier which cells, protocols, or campaigns deserve continued testing. Early-life ranking can support screening and test-channel allocation without requiring a universal long-horizon point forecast. A confident but incorrect ranking has practical costs: a promising cell may be terminated, a weak campaign may continue, or scarce diagnostic capacity may be allocated to the wrong specimen. A deployment-oriented system must answer two questions together: what order it predicts and whether the available evidence justifies issuing it.

Battery lifetime prediction has advanced from handcrafted early-cycle descriptors to statistical, deep-learning, cross-condition, and uncertainty-aware methods. Severson et al. showed that voltage-curve differences contain predictive early-life information [1], and subsequent work improved interpretability and statistical control [2]. BatteryML and BatteryLife expanded reusable infrastructure and benchmark coverage [3,4]. BatLiNet, meta-learning, foundation-model, retrieval, and discovery-learning studies have widened the set of source-shift and target-adaptation settings [5–9]. Conformal and reject-option methods further motivate explicit uncertainty and abstention [10–12]. These methods address adjacent tasks with different inputs, endpoint definitions, target exposure, and data breadth. The present study therefore maps task compatibility explicitly and reserves head-to-head claims for same-input, same-pair comparisons.

The word “cycle” hides a measurement-process problem. Across public battery sources, a capacity observation may be a dense discharge summary, a sparse reference performance test (RPT), a processed post-cleaning cycle, or a laboratory session ordinal. Failure may consequently be known at an exact recorded position, within a wide interval between inspections, or not before follow-up ends. Treating those clocks as a common physical-cycle L80 coordinate can turn measurement cadence into apparent prediction quality. It can also force labels onto pairs whose interval-censored outcomes overlap. For test evaluation, identifiability is a release condition, not a technical footnote.

Pooling can also hide predictor reversal. A feature learned from a trajectory may add information in one campaign yet duplicate or oppose a direct capacity signal in another. A high aggregate score can then coexist with harmful source-specific behavior. The relevant evidence unit is the complete source family: chemistry, protocol, measurement class, reference rule, inspection cadence, and censoring process. Pair rows are not exchangeable across those conditions. Performance observed after target truth is available cannot substitute for a prediction committed beforehand.

The study makes three contributions. First, it provides a source-family-isolated, same-pair comparison that exposes direction and performance reversals hidden by macro aggregation. Second, it combines interval-order identifiability with confidence-margin issuance while reporting source-support diagnostics separately, giving every issued or refused pair an auditable basis. Third, it tests prediction-before-truth discipline through two process-sealed internal holdout sequences whose outcomes remain binding after truth access. Together, these elements form a reproducible engineering release test for early-life rankings across heterogeneous battery ageing experiments.

## 2. Materials and methods

### 2.1 Study questions and evidence roles

Four research questions were fixed in the study's manuscript skeleton. **RQ1** asked whether the frozen score retained direction and incremental value relative to direct position-5 across source families. **RQ2** asked which pairs had an observable order under event/censoring bounds. **RQ3** asked how the development source-support diagnostic and the final confidence margin changed issuance, coverage, and risk. **RQ4** asked whether committing predictions before truth constrained target-driven reselection even when a holdout failed.

Farasis, MATR, Michigan, and ISU were development families. Tongji served as the process-sealed internal holdout for an earlier frozen model generation; its committed predictions failed the permitted truth-stage gate, after which it was permanently consumed and excluded from retraining or rescoring. Tongji is therefore a consumed failed process-sealed internal holdout. RWTH was reserved for a later frozen model generation, with pair predictions committed before access to the permitted later capacity-check records. RWTH is a scored process-sealed internal holdout, not an external, independent-institutional, or blinded validation source. No existing source was reassigned as a new holdout. Reproducibility identifiers and their exact chronology are listed in Supplementary Table S1 and the Code availability section.

### 2.2 Source-specific measurement constructs

Table 1 describes the measurement construct used by each development family and RWTH. The word “ordinal” is deliberate. Farasis uses grouped C/3 RPT order after the fifth unique RPT; MATR uses concatenated BEEP summary-record order for its A123 cells from the public FastCharge cohort [1,4]; Michigan uses a published processed cycle coordinate distributed with the BatteryLife benchmark [4]; ISU maps sparse RPT timestamps to documented raw cycling positions; and RWTH uses valid 2-A CU/CUv2 capacity-check session order. These coordinates support source-specific pair ordering but are not assumed to be the same physical clock. Planned inspection provenance and coarsening-at-random assumptions were not established across all sources; cross-source absolute-L80 comparability therefore remained blocked.

**Table 1. Source-specific capacity and observation constructs.** Counts are physical cells at inventory and cells entering the frozen at-risk model-development or holdout flow. “NMC” follows the frozen source-family classification; it is not a new chemistry assay.

| Source family | Chemistry class | Physical cells | At risk | Event / right-censored (cells) | Capacity measurement | Prefix / endpoint coordinate | Inspection pattern | Evidence role |
|---|---|---:|---:|---:|---|---|---|---|
| Farasis | NMC | 123 | 117 | 58 / 59 | Grouped C/3 RPT capacity | Grouped RPT ordinal after fifth unique RPT | Sparse, cell-type-dependent RPT | Development; not physical-cycle L80 |
| MATR A123 | LFP | 135 | 134 | 83 / 51 | BEEP (MATR summary-export pipeline) discharge capacity per recorded cycle | One-based concatenated summary-record position | Dense observation order; planned schedule unresolved | Development; one source-specific construct |
| Michigan | NMC | 40 | 40 | 40 / 0 | BatteryLife standardized discharge capacity | Published post-cleaning cycle coordinate | Dense processed order; planned schedule unresolved | Development; zero censoring |
| ISU | NMC | 251 | 189 | 174 / 15 | Raw sparse RPT C/5 discharge capacity | RPT timestamp mapped to raw cycling position | Sparse RPT; delayed landmark entry in 181 of 189 at-risk cells | Development; wide inspection intervals |
| RWTH | NMC | 48 | 48 | 48 / 0 | Valid CU/CUv2 2-A capacity-check session | Valid capacity-check ordinal | Session ordinal; 128 later session observations invalid under frozen rules | Process-sealed internal holdout |

The four development families supplied 480 at-risk feature rows and 25,943 identifiable training pairs: 3,329 Farasis, 7,024 MATR, 777 Michigan, and 14,813 ISU (Figure 1). Family-equal pair weights prevented the largest source from dominating the logistic objective. This weighting changes contribution to fitting; it does not make the measurement constructs physically interchangeable.

![From heterogeneous test campaigns to committed, identifiable pair scores. Final performance uses confidence-margin issuance and interval-order identifiability; the conservative A65 source-support diagnostic is reported separately.](a74r10_assets/fig1_data_flow_a74r10.png)

### 2.3 Observation-defined event, censoring, and pair identifiability

For cell $i$, an observed threshold crossing was represented by a half-open interval $(L_i,R_i]$ (lower bound exclusive, upper inclusive), meaning that the cell was above threshold at $L_i$ and observed at or below threshold by $R_i$. A right-censored cell was represented by $T_i>C_i$. Threshold reference and entry rules were frozen source by source; they were not harmonized into a post-result absolute-L80 coordinate. The references also differ in kind: MATR and ISU use absolute nominal thresholds, whereas Farasis, Michigan, and RWTH use 0.80 of a relative early-median reference (Supplementary Section S2.3), so a threshold crossing is not the same physical event across families. Michigan used its 100th processed observation as the landmark and the median of observations 1--10 as reference; MATR used observation 100 and a nominal 1.1-Ah reference. Both excluded crossings at or before the landmark. ISU used a nominal 0.25-Ah reference and sparse C/5 RPT observations mapped to raw cycling position; 181 of 189 at-risk cells therefore entered after the landmark, and their likelihood was conditioned on the confirmed entry time; that likelihood documents the source-level interval-recertification construct, whereas the reported pairwise pipeline uses only the deterministic separability rules of Supplementary Section S4, and no survival likelihood enters the A67 score or any reported result. Farasis instead used the fifth grouped C/3 RPT as both reference-window endpoint and landmark, with the median of the five grouped RPT capacities as reference. RWTH used the fifth valid 2-A capacity-check session and the median of its five committed prefix capacities. Supplementary Section S2 states the endpoint, entry, and holdout gate rules in full.

The ordered-pair target was

$$
y_{ij}=\mathbf{1}(T_i>T_j),
$$

where $y_{ij}=1$ means the first cell crosses later than the second. A pair label was created only when the bounds forced one order. For two interval events, $R_i\le L_j$ identified cell $i$ as earlier and $R_j\le L_i$ identified it as later. For event versus censoring, an event with $R_i\le C_j$ was earlier than the censored cell; the symmetric rule applied when the second cell had the event. Overlapping intervals and censor-versus-censor pairs were unidentifiable. We use unidentifiable throughout for pairs whose observed bounds do not determine an order (order-non-comparable); this is observation-level non-determination, not model non-identification. Such pairs were retained in flow accounting but not assigned midpoint or imputed labels.

### 2.4 Outcome-free prefix representation

Each at-risk cell contributed the first five valid normalized capacity checks. The within-cell reference was the median of those first five valid checks, with the Farasis variant using the first five grouped RPT observations and the Michigan variant following its published convention of a median over processed positions 1--10, wider than its five-position feature window (Supplementary Section S2.3). The nine frozen features were normalized capacity at positions 1--5, the position-1-to-position-5 difference, the corresponding slope, the interquartile range, and the valid-observation count. The feature vector contained no event time, censoring indicator, follow-up length, recovery status, final lifetime, or target truth. The physical position of the fifth check also differs in kind across sources: on the dense concatenated source the five checks are the first five one-based summary positions, whereas on sparse-RPT sources the fifth check can occur substantially later in test time. The frozen records do not carry per-source physical spacing (cycle number or test time) for the prefix windows, so the operational framing of early decisions should be read per source rather than as one uniform test-time horizon.

For an ordered pair, the logistic model received the standardized difference between the first and second cell feature vectors. With coefficient vector $\beta$, its output was

$$
p_{ij}=\operatorname{sigmoid}\{(z_i-z_j)^\mathsf{T}\beta\}=P(T_i>T_j\mid z_i,z_j).
$$

Strictly, the fitted quantity is the order probability within the order-determinable (comparable) subpopulation; equality with the unconditional pairwise probability would additionally require the observation process to act exchangeably across the two cells of a pair given features, an assumption the inspection records do not establish. The internal same-pair comparisons are unaffected, because training and evaluation apply the same comparability and issuance selections.

The A67 model used nine features, zero intercept, $C=0.001$, and family-equal pair weights. If family $s$ contributed $n_s$ pairs, with $S=4$ families and $N=\sum_s n_s$ pairs, every pair in that family received weight $w_{s,k}=N/(S n_s)$. Thus, each family had the same total weight and the mean pair weight was one. The valid-count feature was constant at five in the frozen rows; its standardized scale was one and its fitted coefficient was zero. The position-1-to-5 difference and slope were also exactly collinear because the slope divided that difference by four. They are retained as frozen schema redundancy, not counted as independent information. The model digest and coefficients were sealed before any RWTH member listing, numeric payload, endpoint, or truth access; the sealed coefficient values are reproduced in Supplementary Section S12.

### 2.5 Models and fair comparators

The **primary / pooled-logistic score** was the A67 family-equal logistic probability, and the two labels denote the same numbers by construction: “primary” refers to the procedure that combines this score with the issuance rule of Section 2.6, not to a second predictive model. Tables keep the combined label so that no comparison is misread as two fitted models.

The **direct position-5 comparator** ranked cells using normalized capacity at the fifth valid observation. For ordered pair $(i,j)$, it used

$$
p^{\mathrm{direct}}_{ij}=\operatorname{sigmoid}\{(x_{i5}-x_{j5})/\sigma_5\},
$$

where a larger position-5 capacity predicts that the first cell crosses later and $\sigma_5=0.00989$ is the population standard deviation (`ddof=0`) of position-5 capacity over the four A67 development families. It is a fair baseline because it uses the same prefix horizon, pair truth, and accepted pair identities. Its strong performance is part of the scientific result and is not treated as an inconvenience.

Because the direct comparator's sigmoid is a strictly increasing transform of the capacity difference, its accuracy and AUC are invariant to $\sigma_5$; only its log loss and Brier score depend on that scale.

The **random-forest comparator** used the same nine feature differences and family-equal pair construction. It contained 500 trees, maximum depth 4, square-root feature subsampling, minimum leaf size 5, and seed 20260828. The forest was frozen with A67 before RWTH truth.

Literature methods were mapped by input and estimand compatibility. Delta-Q(V), the BatteryLife benchmark's CyclePatch method, and BatLiNet require fields or targets that were unavailable for a same-input reproduction under the present pair estimand. The main efficacy tables therefore reserve head-to-head comparison for direct position-5 and the random forest, both evaluated on the same accepted pairs.

### 2.6 Issuance and rejection

Throughout, run identifiers are provenance anchors, not scientific claims: A65 is the source-support diagnostic, A66 the development margin selector, A67 the final frozen model, A71R3 the RWTH prediction commitment, and A72R2 the RWTH scoring; Supplementary Table S1 maps each to its date and role, ; terminology is defined at first use and summarized in the S11.1 glossary.

A66/A67 issued a pair when the frozen score satisfied

$$
|p_{ij}-0.5|\ge m
$$

and rejected it otherwise. The retained development margin was $m=0.10$. A66 selected this value after development OOF results were observed, so it is result-informed rather than prospective; no separate retention criterion is documented in the frozen records beyond that disclosure, and the complete grid in Supplementary Section S5 is the mitigation. The regularization C=0.001 is part of the sealed A67 specification: the (C, m) pair jointly determines issuance, its selection basis is not separately documented in the frozen records, and neither C nor m was retuned after holdout results were observed. A source-family result was issued only if at least 25 pairs were both accepted and truth-identifiable and their coverage among truth-identifiable pairs was at least 0.10. A74 consequently reported the complete fixed grid $m\in\{0.00,0.05,0.10,0.15,0.20,0.25,0.30,0.40\}$, all sources, and every predeclared difficulty stratum. Margin sensitivity was descriptive post-result attribution and was not used to redefine the primary metric or select a more favorable source.

Timing is part of the protocol. At prediction commitment, the only available instruments are the confidence margin and, where applied, a source-support diagnostic; interval-order identifiability and the family coverage gate become computable only once follow-up accrues, and the task gate is evaluated at truth scoring. Issuing a scientific result is therefore an evaluation-time judgment over pre-committed predictions, not a claim that identifiability was knowable at commitment time. The Tongji gate was frozen with the earlier model generation before that commitment, and the RWTH gate was frozen with the final model before its commitment; stringency was set per sequence rather than by one global rule, a researcher degree of freedom we return to under limitations.

A65 had earlier tested a different predictor: a deliberately conservative source-support selector built on per-expert standardized distances. It is not the pooled logistic score used everywhere else in this paper, and no A65 quantity enters Table 2 or Table 3; Supplementary Section S3.1 states this predictor identity explicitly next to the diagnostic numbers. For source expert $e$, it standardized the same nine features on that expert's training cells, computed $d_e(x)=\sqrt{\operatorname{mean}(z_e(x)^2)}$, and defined pair distance as the larger cell distance. Support required a frozen expert-distance quantile, sufficient supported-expert fraction, unanimous supported-expert direction, and a minimum supported-expert margin. That diagnostic rejected issuance for every held-out development family. It was not carried forward as a pair-level gate in A66/A67 and was not part of RWTH issuance; Supplementary Section S3 reports its per-source results.

Outcome identifiability and issuance were separate. A pair could be committed and accepted by the score yet remain unscorable because its later event intervals overlapped. Conversely, an identifiable pair could be rejected because the score was too close to 0.5; a family could also fail the minimum-count or coverage gate. This separation prevents accuracy from being inflated by silently removing only inconvenient labels.

### 2.7 Prediction-before-truth commitments

The holdout sequence was `fit and freeze → compute target-prefix scores → commit predictions → open permitted later records → construct truth → score`. For RWTH, the development model was sealed before any RWTH access. The 48-cell, 1,128-pair commitment was finalized at `2026-08-28T02:39:36.645385Z`, and permitted truth access began at `2026-08-28T02:53:17.750981Z`. Qualification required 48 cells and at least 25 at-risk cells, interval events, accepted pairs, and identifiable pairs; the task gate required accuracy and AUC of at least 0.70. Truth-stage scoring performed no development training or model reselection, and a separate read-only validator recomputed denominators and metrics from the sealed payload. These records establish an internally auditable chronology. A prospective external implementation would strengthen the same principle with a publicly verifiable commitment, such as a published digest with a trusted timestamp.

Tongji followed the same principle for an earlier frozen model generation. The model seal was attested before any Tongji access by the A63 fit-before-access receipt (locked-model digest with `tongji_prefix_accessed=false` and `tongji_truth_accessed=false`), predictions were committed at `2026-08-27T12:31:50.809691Z`, and permitted truth scoring began at `2026-08-27T12:50:37.456509Z`; all three chronology stamps are UTC. Its family gate required at least 25 issued identifiable pairs, coverage of at least 0.20, accuracy of at least 0.80, AUC of at least 0.90, and selective-risk improvement of at least 0.05; the committed result failed that gate and remained binding. The later RWTH generation was neither used to rescore Tongji nor interpreted as a same-model efficacy comparison. Together, the two sequences test whether a commitment remains fixed across favorable and unfavorable truth-stage outcomes.

### 2.8 Metrics and uncertainty

All model comparisons used identical issued, truth-identifiable pair rows. Accuracy assigned label 1 when $p\ge0.5$, so an exact probability tie was resolved toward “first cell later.” AUC used rank sums with average ranks for tied probabilities; it was reported `NA` with a reason for empty or one-class rows. Log loss clipped probabilities to $10^{-15}$ at each boundary, whereas Brier score used the unmodified probability. Coverage was the number of issued pairs whose later bounds identify an order, divided by all truth-identifiable committed pairs; issued-but-unidentifiable pairs are excluded from the numerator. Metrics were reported per source before any cross-source interpretation. Because pair rows share physical cells, no parametric significance test is attached to the paired differences in this paper; comparisons are read descriptively, together with the conditional intervals below.

Pair rows share physical cells and are not independent sampling units. A73 therefore resampled the 48 RWTH physical cells 5,000 times and reweighted fixed pair predictions by cell multiplicities. These percentile intervals are conditional fixed-prediction physical-cell bootstrap intervals: they include neither model refitting nor source/campaign sampling uncertainty. They are not algorithm-level confidence intervals or evidence of external generalization. All 5,000 requested replicates were non-degenerate; the frozen record does not document the retention criterion beyond that count. Pair weights were the product of the two cells' resampled multiplicities, targeting the cell-cluster bootstrap for a pair-level statistic. Paired resampling intervals were attached only to the AUC difference: the accuracy difference is identically zero on the fixed pair set, and the proper-score differences are scale-dependent, so no intervals were attached to them, an asymmetry we flag. A confidence interval that contains zero is not evidence of equality, and no equivalence margin was pre-specified; the informative reading is the bound that the data are consistent with a primary AUC advantage of at most about 0.0105 over direct.

## 3. Results

### 3.1 Eligibility, issuance, and identifiability

All 48 RWTH cells were at risk under the frozen endpoint rule, all 48 had interval events, and none was right-censored. Five prefix sessions per cell generated 1,128 committed unordered pairs. The later CU/CUv2 audit also encountered 128 invalid session-level observations across 41 cells (at most five per cell), all because the frozen per-step discharged capacity of the 2-A check (AhStep) lay outside 0.5--3.0 Ah. The frozen records do not decompose these exclusions by direction; sub-0.5-Ah violations would in principle be more consequential (possible genuine severe degradation) than above-3.0-Ah ones (plausible off-protocol diagnostic sessions), and any future requalification should record that split. The observations were omitted, their cells remained in the cohort, and the committed 1,128 pairs require five valid prefix checks for each of the 48 cells, so no cell lost its prefix to these omissions; the capacity rule selected session rows with $1.8\le|I|\le2.2$ A and used the session maximum AhStep. At margin 0.10, 818 pairs were issued and 310 rejected (issued and accepted are used interchangeably for the margin decision; identifiable always refers to the later outcome property). Of the issued pairs, 603 were truth-identifiable and 215 were unidentifiable because their later bounds did not force an order. Across all committed pairs, 749 were identifiable and 379 unidentifiable. Performance results below therefore refer to the 603 pairs satisfying both issuance and identifiability, not to all possible RWTH pairs.

The 603 scored pairs corresponded to 73.7% of issued pairs and 80.5% of all truth-identifiable pairs; 289 of the 603 had the first cell crossing later (prevalence 0.479), so chance accuracy under a balanced-reference reading is near one half and the 0.9536 result is not a prevalence artifact. No artificial label was generated for the 215 issued but overlapping pairs. This denominator precedes every performance comparison.

### 3.2 Core result: source-dependent reversal

At margin 0.10, the incremental behavior of the pooled score relative to direct position-5 differed sharply by source (Table 2; Figure 2). On Farasis, direct position-5 was better in accuracy by 0.0571 and in AUC by 0.1672. It also had lower log loss (0.3811 versus 0.9788) and Brier score (0.1189 versus 0.2033). On MATR, the direction reversed: the pooled score was higher in accuracy by 0.7871 and AUC by 0.8723, with lower log loss (0.0985 versus 0.7092) and Brier score (0.0210 versus 0.2580). On ISU, point differences were small: accuracy differed by 0.0020 and AUC by 0.0073 in favor of the pooled score, whereas direct position-5 had slightly lower log loss and Brier score. Michigan produced no issued pairs. These development results are computed on the immutable out-of-fold rows of the A65 four-source leave-one-development-out (LODO) diagnostic, in which each family's rows are scored out-of-fold; the A66 selector issued Farasis, MATR, and ISU and rejected Michigan on those rows. The Michigan refusal reflects the margin acting on a strongly regularized score (C=0.001) whose probabilities are compressed toward 0.5: the frozen grid shows 777 of 777 identifiable Michigan pairs accepted at margin 0.00 and only 2 at margin 0.05 (Supplementary Section S5). The gate therefore declined to sign an uninformative score on that source; it does not establish a source-specific failure mode. All development-family quantities in Table 2 are point estimates on 117, 134, 40, and 189 at-risk cells respectively; their cell-level stability was not resampled, so the reversal claim rests on effect size rather than interval inference.

**Table 2. Same-pair source attribution at margin 0.10.** Margin 0.10 was selected after development results were observed. Issued counts are issued pairs whose later bounds identify an order; coverage is that count divided by all truth-identifiable pairs (expressed as a fraction). Michigan's coverage is a true zero, not `NA`. Differences are computed from unrounded values. Development-family rows carry no uncertainty intervals, so the issuance-interpretation column is descriptive; the at-risk cell counts (117, 134, 40, 189 development; 48 holdout) bound the independent information behind each row. Each development family's rows were scored out-of-fold by the same frozen specification refit without that family (A65); the sealed coefficients in Supplementary Section S12 are the all-family A67 fit, not the fold models. Development-row metrics at the selected margin are in-sample with respect to margin selection; Supplementary Section S5 reports all eight margins, and RWTH is the only margin-selection-clean evaluation in the paper. Every metric in this table comes from the A66/A67 pooled logistic score evaluated on A65 out-of-fold rows; the separate A65 diagnostic predictor is reported in Supplementary Section S3.1. The RWTH row is a process-sealed holdout result, listed together with the out-of-fold development rows only for compactness; it is not a fifth same-protocol development diagnostic.

| Source | Issued, order-identifiable / all identifiable | Coverage | Primary accuracy | Direct accuracy | Δ accuracy | Primary AUC | Direct AUC | Δ AUC | Issuance interpretation |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Farasis | 2,418 / 3,329 | 0.726 | 0.7833 | 0.8404 | -0.0571 | 0.7421 | 0.9092 | -0.1672 | Direct better |
| MATR | 5,387 / 7,024 | 0.767 | 0.9844 | 0.1973 | +0.7871 | 0.9960 | 0.1237 | +0.8723 | Pooled score better |
| Michigan | 0 / 777 | 0.000 | NA | NA | NA | NA | NA | NA | Reject at 0.10 |
| ISU | 6,397 / 14,813 | 0.432 | 0.8493 | 0.8473 | +0.0020 | 0.8964 | 0.8891 | +0.0073 | Near tie |
| RWTH (holdout) | 603 / 749 | 0.805 | 0.9536 | 0.9536 | 0.0000 | 0.9872 | 0.9849 | +0.0023 | Task gate passed; direct matched accuracy |

![Source-specific differences between the primary/pooled score and direct position-5 on the same issued pairs. Positive accuracy/AUC differences favor primary; positive log-loss/Brier differences favor direct. Michigan was rejected rather than scored.](a74r10_assets/fig2_source_reversal_a74r10.png)

The central empirical result is a source-family reversal. The same score added strong source-specific information on MATR, was less reliable than the direct check on Farasis, was nearly tied on ISU, and triggered refusal on Michigan at the retained margin. RWTH was predictable while direct position-5 matched its accuracy. Source-level reporting preserves these distinct release decisions instead of averaging them into a single ranking.

### 3.3 RWTH same-pair holdout score

On the 603 RWTH pairs, the primary/pooled logistic and direct position-5 both reached 0.9536 accuracy (Table 3). Primary AUC was 0.9872, only 0.0023 above direct position-5 at 0.9849. Probability metrics favored direct position-5 on the frozen scale: primary log loss was 0.2173 versus 0.2052, and primary Brier score was 0.0588 versus 0.0565. These probability comparisons carry a scale caveat: the direct comparator's calibration scale is itself the frozen researcher choice of $\sigma_5$, to which its accuracy and AUC are invariant but its log loss and Brier are not, so the comparison establishes at most the absence of a demonstrated probability-quality advantage for the primary score on that scale. The random forest reached 0.9519 accuracy, 0.9798 AUC, 0.2717 log loss, and 0.0687 Brier score.

**Table 3. RWTH process-sealed internal holdout metrics on identical issued, truth-identifiable pairs.**

| Model | Accuracy | AUC | Log loss | Brier score | n |
|---|---:|---:|---:|---:|---:|
| Primary / pooled logistic | 0.9536 | 0.9872 | 0.2173 | 0.0588 | 603 |
| Direct position-5 | 0.9536 | 0.9849 | 0.2052 | 0.0565 | 603 |
| Random forest | 0.9519 | 0.9798 | 0.2717 | 0.0687 | 603 |

A73 was scoped to RWTH because it is the paper's only scored holdout; no development-source resampling was performed. Its conditional cell bootstrap placed the paired primary-minus-direct AUC difference between -0.0012 and 0.0105 at the 2.5th and 97.5th percentiles; the corresponding primary-minus-random-forest interval was -0.0040 to 0.0299. These intervals crossed zero. They do not incorporate retraining or model-selection uncertainty and are reported only as supplementary stability diagnostics.

These same-pair metrics establish two distinct facts: the RWTH ranking task was highly predictable, while the direct fifth-capacity check remained a strong comparator for both discrimination and probability quality. In plain terms, on this holdout the frozen score failed to demonstrate a value-add over the direct fifth-check comparator; the machine-readable label `no_clear_general_holdout_value_add_over_direct_pos5` records that conclusion without erasing the first. The scoping matters: the claim rests on one 48-cell holdout, and the frozen grid shows direct accuracy at least equal to and direct log loss no higher than the primary score at every one of the eight margins, with the Brier score likewise lower at each margin, so the null reading is consistent across the grid rather than an artifact of one operating point. Each model's probability scale is itself a frozen researcher choice (C=0.001 plus standardization for the primary; the population sigma for direct), so probability-metric comparisons are scale-conditioned in both directions. Whether the two models err on the same or complementary pairs was not characterized; complementary error patterns could matter for deployment uses such as routing or ensembling. Separating task feasibility from incremental model value is the operational purpose of the release test.

### 3.4 Margin and pair-difficulty sensitivity

All eight predeclared A74 margins are shown in Figure 3 and Supplementary Table S2. At margin 0.00, all 749 truth-identifiable RWTH pairs were issued and primary accuracy was 0.8999 (direct 0.9039). Raising the margin monotonically reduced coverage while selecting easier pairs. At 0.10, coverage was 0.8051 and both models reached 0.9536 accuracy. At 0.30, coverage was 0.4980 and both models reached 1.000 accuracy; at 0.40, coverage fell to 0.3632 while both remained perfect on the selected pairs. The shared accuracy-coverage curve attributes this trade-off to the issuance rule rather than model identity.

![RWTH coverage and same-pair probability metrics over all eight margins. The dashed line marks margin 0.10, selected after development results were observed. The bottom-right panel re-plots the same eight margins as a coverage-accuracy trade-off; higher margins select easier accepted pairs, so the accuracy increase is not model-specific value-add.](a74r10_assets/fig3_rwth_margin_sensitivity_a74r10.png)

Difficulty stratification localized the same comparison across the confidence range. In the low-confidence `[0.00,0.05)` stratum (72 pairs), direct position-5 exceeded primary by 0.0417 accuracy and 0.0518 AUC. In `[0.05,0.10)` (74 pairs), accuracy tied and direct AUC was higher by 0.0156. In `[0.10,0.20)` (139 pairs), accuracy tied while primary AUC was higher by 0.0381. The `[0.20,0.30)` stratum (91 pairs) and the `[0.30,0.50]` stratum (373 pairs) also tied in accuracy, with small or zero AUC differences; the five confidence strata partition all 749 truth-identifiable pairs.

Truth-ordinal separation showed 385 zero-gap pairs, for which accuracy tied and primary AUC exceeded direct by 0.0038; all 188 one-gap and 30 two-to-three-gap pairs were perfect ties. These adjacent-session orderings should be read with input noise in mind: a literature-typical C/3--C/5 reference-performance repeatability of order 0.5--1% of capacity (an assumption, not a measured quantity here) is comparable to the development-pooled between-cell spread of position-5 capacity ($\sigma_5\approx0.0099$; a cross-family scale rather than a source-specific spread), so zero-gap pairs may be sensitive to re-test noise and are operationally near-ties. No pair had a separation of at least four under the frozen bin. All 48 RWTH event intervals had width one, so every scored pair was built from width-1 intervals and the width-2--3 and width-at-least-4 strata were empty. Empty and degenerate rows were retained in Supplementary Table S3. Across every predeclared RWTH stratum with at least 25 pairs, none showed simultaneous primary accuracy and AUC gains.

### 3.5 Two committed holdout outcomes

The earlier Tongji sequence (Figure 4) provides the complementary stress test for prediction-before-truth commitment. Its permitted truth stage contained 78 at-risk cells (63 threshold crossings and 15 right-censored), 2,156 truth-identifiable pairs, and 533 issued identifiable pairs. The frozen gate metric called selective-risk improvement is selective minus unselective accuracy; here 0.1182 minus 0.2987, or -0.1805. Selective accuracy was 0.1182, AUC 0.1106, and log loss 8.4069; without the margin gate, the same committed predictions reached accuracy 0.2987 and AUC 0.1873 (Supplementary Section S9). Accuracy far below chance and AUC 0.1106 indicate systematic anti-correlation: the margin retained the pairs on which the committed model was most wrong. A dedicated orientation audit retained the target “first cell later” and found no implementation sign error. The committed result therefore remained a consumed failed process-sealed internal holdout: it was not reopened, sign-flipped, or converted to training data.

RWTH followed the later frozen sequence and passed its task gate, demonstrating feasible pair ordering under the RWTH capacity-check process while leaving direct position-5 as a strong comparator. Because Tongji and RWTH used different frozen model generations and different pre-frozen gate stringencies, their paired value is procedural: both favorable and unfavorable committed outcomes remained binding. Two consequences follow. The only failing holdout tested the earlier generation, so the current generation's failure mode has never been observed; and gate stringency set per sequence is itself a researcher degree of freedom, which we mitigated by freezing each gate before its commitment but did not eliminate. Chemistry mixture remains unresolved for Tongji, and the aggregate evidence cannot distinguish among endpoint mismatch, observation-process mismatch, and unsupported prefix transfer as causal mechanisms.

![Pre-truth commitments keep both outcomes binding: Tongji remains consumed after its failed gate, while RWTH proceeds to source-specific task scoring under a later frozen model generation. Predictions preceded truth in both sequences; the distinct model generations keep the two outcomes procedurally paired, not head-to-head.](a74r10_assets/fig4_pretruth_commitment_chronology_a74r10.png)

## 4. Discussion

### 4.1 Source reversal as a release-test signal

The strongest empirical result is the source-family reversal itself. On the same accepted-pair definitions, the pooled trajectory score adds substantial value on MATR, direct position-5 is decisively stronger on Farasis, ISU is near-equivalent, and Michigan is refused at the retained margin. A macro average would obscure these distinct decisions. Source-family isolation instead turns heterogeneity into an actionable release-test signal.

RWTH shows why task feasibility and incremental model value require separate decisions. Five early capacity checks correctly ordered 575 of 603 issued, truth-identifiable pairs. Direct position-5 nevertheless matched the primary accuracy and achieved better log loss and Brier score; the pooled score's AUC edge was small and its conditional interval crossed zero. The framework therefore preserves a useful ranking result while exposing whether the learned trajectory contributes beyond a direct measurement.

The identifiability mechanisms are most visible in the development families. ISU combines wide inspection intervals with delayed landmark entry, whereas Michigan has narrow intervals but is refused by the confidence rule. RWTH, by contrast, has no right-censored cells, width-one event intervals, and 80.5% scorable truth-identifiable pairs. The conservative A65 source-support diagnostic issued for none of the four held-out development families and remains separate from the final confidence-margin rule (Supplementary Section S3.1). Together, these cases show that interval overlap, source support, and score confidence are distinct causes for refusing a ranking.

A fully mechanistic account of the reversal is beyond the frozen evidence, but two design facts and one literature anchor bound the plausible explanations, and we state them as clearly labelled hypotheses rather than attributions. First, the outcome definitions themselves differ in kind across families (Supplementary Section S2.3): MATR and ISU use absolute nominal thresholds (0.88 Ah against a 1.1 Ah reference; 0.20 Ah against 0.25 Ah), whereas Farasis, Michigan, and RWTH use 0.80 of a relative early-median reference. The normalized five-check features are blind to the absolute capacity headroom that decides an absolute-threshold crossing, so a single pooled direction cannot be physically coherent across both threshold kinds, and part of the reversal is plausibly design-induced by this outcome-definition mismatch. Second, the MATR inversion of the direct comparator (AUC 0.1237, far below chance) is consistent with two phenomena that we flag as hypotheses: early capacity fade is a weak predictor of cycle life in that cohort, which is precisely why delta-Q(V) descriptors were introduced for it [1], and LFP cells commonly show an early formation-related capacity rise that a normalized early-ratio feature would reward. The sealed coefficients point in the same direction (position-1 capacity carries a negative weight while position-5 capacity, the early slope, and the early difference carry the largest positive weights; Supplementary Section S12), but the signs alone do not identify a mechanism.

### 4.2 Implications for energy-storage testing and evaluation

A source family is more than a dataset name. It combines cell chemistry, test protocol, temperature and rate regime, capacity-measurement class, reference definition, inspection cadence, censoring, and data processing. A predictor trained on one combination may encode a relationship that reverses under another. In an energy-storage test laboratory, such a reversal can be more consequential than a modest change in pooled AUC because it affects which specimens or protocols continue consuming test resources.

We treat issuance as a test-quality control decision. The identifiability check asks whether later evidence actually orders the pair. The final confidence check asks whether the early score is sufficiently removed from ambiguity, while the separate A65 diagnostic asks whether a held-out source lies within the frozen experts' feature support. The commitment check asks whether the prediction existed before target truth. Keeping these questions separate prevents overlap, unsupported transfer, and post-result reselection from being hidden as ordinary prediction error.

The margin curve further illustrates the operational choice. Increasing the margin can make the issued set more accurate by rejecting harder pairs, but it also reduces coverage. At RWTH, both primary and direct position-5 followed the same accuracy–coverage pattern, attributing selectivity to the shared issuance rule rather than to one score. A deployment policy would require explicit costs for false issuance and refusal; the present study reports the empirical trade-off without inventing a field cost matrix.

For ageing-test design, three operational lessons follow from data already reported. First, inspection cadence and stopping policy jointly price identifiability. Wide outcome intervals are not the only constraint, and not always the dominant one: the sparse-RPT source retained 83.4% of all its cell pairs as order-identifiable despite a median outcome interval of 118 observation positions, while the Farasis cohort kept only 49.1%, mainly because 59 of its 117 at-risk cells were right-censored and censor-censor pairs cannot be ordered. The cleanest cadence contrast in our own data is between two zero-censoring, all-event, width-1 sources: one kept 99.6% of its cell pairs identifiable and the other 66.4%, because pairs whose crossings fall in the same check session share an interval and cannot be ordered. The issued-coverage numbers at the retained margin (43.2% versus 72.6--76.7%) additionally mix in score confidence. Identifiable-pair coverage is therefore a design quantity for ageing campaigns, jointly set by reference-test spacing, test-termination policy, and how concentrated crossings are relative to the inspection grid; the frozen pipeline recorded margin, width, and ordinal-separation strata but not an endpoint-relation decomposition of unidentifiable pairs, which we state as a gap. Second, processed or cleaned coordinates are study-internal clocks: they support within-study ordering but block cross-study pooling, which argues for publishing raw-cycle coordinates alongside any processed derivative in public benchmarks. Third, session-level validity rules gatekeep holdout eligibility: 128 invalid RWTH capacity-check sessions excluded by the frozen 0.5--3.0 Ah rule shaped the holdout before any model ran. We accordingly propose observation-defined, interval-honest pair ordering as a reporting standard for battery ageing benchmarks: state the threshold, the entry rule, the inspection schedule, and which pairs remained order-identifiable.

### 4.3 Relationship to prior work

The present task complements point lifetime prediction by asking when an early-life pair ordering is identifiable and safe to issue. Severson's early-cycle representation used voltage-curve differences and a point cycle-life target [1]. BatteryLife integrated 16 datasets and reported broad benchmarking under its processing conventions [4]. BatLiNet addressed cross-condition prediction with inter-cell deep learning [5]. Zou et al. reported targeted Xi'an Jiaotong University (XJTU) external confirmation after compatibility screening [8], and Liu et al. evaluated conformal intervals within the Severson/MATR family [10]. Recent meta-learning and foundation-model studies considered unseen-condition adaptation and target-prefix exposure [6,7], while Discovery Learning used 123 industrial pouch cells and active experimental design [9]. These studies provide adjacent evidence under different input fields, endpoints, target exposure, and data breadth.

The interval-derived pair labels also belong to an older statistical lineage: Harrell's concordance index is the censored-pair discrimination concept this pair task instantiates, and the Gönen–Heller coefficient its model-based analogue: comparing orderings when event times are interval-censored or right-censored. Nonparametric treatment of such data goes back to Turnbull's self-consistency estimator [13], and concordance assessment under censoring underlies Harrell's C-index [14] and the concordance probability of Gönen and Heller [15]; the broader regression framework for such outcomes is treated in standard survival-analysis references [16]. The present pair-truth construction applies that separability logic to source-specific observation ordinals; its novelty lies not in the label algebra but in combining identifiability, a separately reported source-support diagnostic, confidence-margin issuance, and prediction-before-truth commitments across heterogeneous test campaigns.

LifeTwin combines interval-derived pair truth, explicit source-family isolation, same-pair direct comparison, rejection, and prediction-before-truth commitments. Those choices expose whether a result is identifiable and when a prediction was fixed. The comparator map records richer literature systems as task-mapped rather than head-to-head baselines because the required raw fields, endpoint, target exposure, split, and budget differ.

### 4.4 What the release test establishes

The same-pair design assigns a distinct proof burden to each analysis. Pair metrics establish task feasibility and source-specific direction; direct position-5 tests incremental trajectory value; the random forest probes same-input nonlinearity; and the identifiability, issuance, and chronology checks determine whether a ranking can be signed. On RWTH, direct position-5 remained competitive and achieved better probability metrics, so the evidence supports a release-test capability rather than a universal algorithm winner.

That capability is an engineering contribution: it binds a harmful source reversal once truth reveals it rather than detecting it before signing, prevents post-hoc rescue of a failed commitment, preserves the successful RWTH task result on 603 issued, truth-identifiable pairs, and attributes refusal to source support, outcome overlap, or score confidence. The resulting decision boundary is operationally explicit: issue only when source, outcome, and chronology support the decision.

### 4.5 Limitations

The evidence boundary is one passing process-sealed internal holdout rather than external or institutionally blinded validation. Tongji and RWTH used different model generations; margin 0.10 was selected after viewing development results; and A74 is a post-result attribution analysis. Prediction chronology is attested by internal repository records rather than an external notary. The executed head-to-head set comprises two in-house same-input comparators, while published systems remain task-mapped in Supplementary Section S10. Source clocks are non-interchangeable: RWTH uses a capacity-check ordinal and Farasis an RPT ordinal, so the estimand is observation-defined order rather than physical-cycle or absolute-L80 prediction. Planned inspection schedules and coarsening-at-random assumptions could not be established across sources.

Pair rows share cells, and their nominal count exceeds the independent sampling information. A73 resampled physical cells but conditioned on fixed predictions from one source; campaign, protocol, and batch fields were unavailable for a stronger group-aware analysis. RWTH contained no right-censored endpoint cells and all event intervals had width one, limiting its evidence about censoring and interval-width sensitivity. Chemistry-specific causal attribution was unavailable, especially for the mixed Tongji aggregate. The experiments concern cell ageing tests rather than online stationary-storage operation.

### 4.6 Prospective evaluation route

Future work should retain the current evidence roles. Any new family intended as a holdout must receive that role before byte access. Feature, family-weight, and interval-rule ablations must be frozen before refitting. If campaign or protocol identifiers can be recovered without outcome leakage, group-aware evaluation should replace cell-only internal splitting. Field-compatible Delta-Q(V), survival/AFT, BatteryLife/CyclePatch, and BatLiNet comparators should be executed where the same prefix and endpoint can be constructed; otherwise the missing-field boundary should be reported. These experiments would test whether the release rule generalizes across groups and field-compatible predictors, with every outcome retained under the same reporting rule. Converting issued pairwise probabilities into an actionable cell-level ranking, for example by a Bradley--Terry-type aggregation with pair-to-cell error propagation, remains an open step: this paper signs and scores pairs, not aggregated rankings. Applying the confidence margin to a comparator's own probabilities was likewise not executed; the issued set in every reported analysis is defined by the primary score.

## 5. Conclusions

This study demonstrates that a single early-life ranking direction can reverse across battery source families. MATR favored the pooled trajectory score, Farasis favored the direct fifth-capacity check, ISU was nearly tied, and Michigan was refused. RWTH remained highly predictable: 575 of 603 issued, truth-identifiable pairs (95.36%) were correctly ordered. Direct position-5 matched that accuracy and achieved better log loss and Brier score on the frozen comparator scale, separating task feasibility from incremental trajectory value. The machine-readable conclusion remains `no_clear_general_holdout_value_add_over_direct_pos5`.

The practical contribution is a release protocol with three checks. Later pair order must be identifiable; the early score must clear the frozen confidence margin and family-level count/coverage requirements; and the prediction must be committed before truth is opened. A separate development diagnostic asks whether a held-out source lies within the frozen experts' feature support, while the final issuance rule remains based on pair identifiability and confidence. Tongji and RWTH preserve both unfavorable and favorable committed outcomes, demonstrating that source, outcome, and chronology can govern issuance without selecting results after truth access.

Operationally, the release check reduces to a five-step protocol that a test laboratory can execute before any ranking is signed:

1. Fix the source family's measurement construct, endpoint threshold, and entry rule before accessing any target data.
2. Confirm that each pair's later bounds force exactly one order; pairs whose intervals overlap are refused, never imputed.
3. Issue a pair prediction only when it clears the frozen confidence margin, and report any separate source-support diagnostic without conflating the two rules.
4. Commit predictions to an immutable, timestamped store before any permitted truth access.
5. Report per-source results on the common issued-and-identifiable denominator, with coverage, before any cross-source summary.

The protocol is specified to be model-agnostic and was exercised here with one family-equal pairwise logistic, a random forest, and the direct fifth-check comparator; it makes source behavior, outcome identifiability, and chronology explicit before an early-life ranking is signed.

## Data availability

The study uses public battery sources subject to their original terms and locally governed custody records. Restricted or custody-only archives are not redistributed. The MATR A123 representation follows the public FastCharge cohort, and the Michigan representation follows the BatteryLife benchmark distribution; these provenance attributions describe the sources and do not affect the current results. The current A67 pairwise model uses Farasis, MATR, Michigan, and ISU as development families. Tongji and RWTH were holdouts and were never used for their corresponding model training. Per-source licence and redistribution boundaries are listed in Supplementary Section S11; no restricted or custody-only archive is redistributed. The MATR A123 cells come from the public FastCharge cohort [1], and the Michigan representation follows the BatteryLife benchmark distribution [4]; the remaining families are governed by local custody records, with access available on reasonable request to the authors.

## Code availability and reproducibility

The evidence-bearing runs are A64 (Tongji truth opening and consumed-failure scoring), A65 (four-source out-of-fold diagnostic), A66 (result-informed confidence-margin selection), A67 (final four-family model freeze), A71R3 (RWTH prediction commitment), A72R2 (RWTH truth opening and holdout scoring), A73 (conditional physical-cell bootstrap), and A74 (post-result grid attribution). Frozen payloads, protocols, hashes, semantic validators, and failure records are retained separately; no public repository or DOI exists for this version; a public archival release with a citable DOI, containing the frozen payloads, semantic validators, machine-readable tables, and commitment records to the extent that data-custody terms allow, will accompany submission, and interim access is available to the editors and reviewers on reasonable request. The same-pair source/margin/difficulty tables and Figures 1--4 are generated directly from the immutable A74 result. Hashes prove byte identity, not scientific validity.

## Author contributions

Yicheng Zhang: Conceptualization, Methodology, Software, Data curation, Formal analysis, Visualization, Writing - original draft, Writing - review & editing.

Jincheng Liu: Conceptualization, Data curation, Validation, Visualization, Writing - review & editing.

## Funding

This research did not receive any specific grant from funding agencies in the public, commercial, or not-for-profit sectors.

## Declaration of competing interest

The authors declare that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.

## Declaration of generative AI and AI-assisted technologies in the writing process

During the preparation of this work, the authors used OpenAI Codex and Anthropic Claude to assist with code development, data-processing pipelines, evidence bookkeeping, and language editing under human direction. After using these tools, the authors reviewed and edited the content as needed, verified all quantitative statements against frozen machine-readable results, and take full responsibility for the content of the published article.

## Supplementary material

The accompanying file `LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R10_20260830.md` contains source flows, endpoint rules, complete margin and difficulty-stratum records, uncertainty boundaries, the Tongji/RWTH chronology, competitor execution boundaries, and claim-to-evidence provenance. Machine-readable Tables S2 and S3 are supplied as separate submission files.

## References

[1] K.A. Severson, P.M. Attia, N. Jin, N. Perkins, B. Jiang, Z. Yang, M.H. Chen, M. Aykol, P.K. Herring, D. Fraggedakis, M.Z. Bazant, S.J. Harris, W.C. Chueh, R.D. Braatz, Data-driven prediction of battery cycle life before capacity degradation, Nature Energy 4 (2019) 383–391. https://doi.org/10.1038/s41560-019-0356-8.

[2] P.M. Attia, K.A. Severson, J.D. Witmer, Statistical learning for accurate and interpretable battery lifetime prediction, Journal of The Electrochemical Society 168 (9) (2021) 090547. https://doi.org/10.1149/1945-7111/ac2704.

[3] H. Zhang, X. Gui, S. Zheng, Z. Lu, Y. Li, J. Bian, BatteryML: an open-source platform for machine learning on battery degradation, in: International Conference on Learning Representations, 2024. https://arxiv.org/abs/2310.14714.

[4] R. Tan, W. Hong, J. Tang, X. Lu, R. Ma, X. Zheng, J. Li, J. Huang, T.-Y. Zhang, BatteryLife: a comprehensive dataset and benchmark for battery life prediction, in: Proceedings of the 31st ACM SIGKDD Conference on Knowledge Discovery and Data Mining V.2, ACM, 2025, pp. 5789–5800. https://doi.org/10.1145/3711896.3737372.

[5] H. Zhang, Y. Li, S. Zheng, Z. Lu, X. Gui, W. Xu, J. Bian, Battery lifetime prediction across diverse ageing conditions with inter-cell deep learning, Nature Machine Intelligence 7 (2) (2025) 270–277. https://doi.org/10.1038/s42256-024-00972-x.

[6] Y. Zhang, J. Zhang, W. Jiang, L. Shen, Z. Song, A meta-learning framework for battery lifetime prediction across unseen operating conditions, Energy Storage Materials 90 (2026) 105296. https://doi.org/10.1016/j.ensm.2026.105296.

[7] L. Zhang, D. Diallo, C. Delpha, M. Benbouzid, Cross-dataset battery life forecasting with time-series foundation models: from zero-shot to prefix-adapted, Energy and AI 25 (2026) 100771. https://doi.org/10.1016/j.egyai.2026.100771.

[8] Y. Zou, Y. Zhang, K. Lv, Retrieval-augmented degradation priors for data-efficient early lithium-ion battery lifetime prediction, Batteries 12 (8) (2026) 284. https://doi.org/10.3390/batteries12080284.

[9] J. Zhang, Y. Zhang, B. Yi, Y. Ren, Q. Jiao, H. Bai, W. Jiang, Z. Song, Discovery learning predicts battery cycle life from minimal experiments, Nature 650 (8100) (2026) 110–115. https://doi.org/10.1038/s41586-025-09951-7.

[10] M. Liu, Y. Wang, W. Li, J. Cao, F. Yang, Toward reliable battery life prediction: a hybrid data-driven framework with uncertainty quantification, Energy Engineering 123 (8) (2026) 15. https://doi.org/10.32604/ee.2026.074783.

[11] Y. Geifman, R. El-Yaniv, SelectiveNet: a deep neural network with an integrated reject option, in: Proceedings of the 36th International Conference on Machine Learning, PMLR 97 (2019), pp. 2151–2159. https://proceedings.mlr.press/v97/geifman19a.html.

[12] K. Hendrickx, L. Perini, D. Van der Plas, W. Meert, J. Davis, Machine learning with a reject option: a survey, Machine Learning 113 (5) (2024) 3073–3110. https://doi.org/10.1007/s10994-024-06534-x.

[13] B.W. Turnbull, The empirical distribution function with arbitrarily grouped, censored and truncated data, Journal of the Royal Statistical Society: Series B (Methodological) 38 (3) (1976) 290–295. https://doi.org/10.1111/j.2517-6161.1976.tb01597.x.

[14] F.E. Harrell, K.L. Lee, D.B. Mark, Multivariable prognostic models: issues in developing models, evaluating assumptions and adequacy, and measuring and reducing errors, Statistics in Medicine 15 (4) (1996) 361–387. https://doi.org/10.1002/(SICI)1097-0258(19960229)15:4%3C361::AID-SIM168%3E3.0.CO;2-4.

[15] M. Gönen, G. Heller, Concordance probability and discriminatory power in proportional hazards regression, Biometrika 92 (4) (2005) 965–970. https://doi.org/10.1093/biomet/92.4.965.

[16] J.D. Kalbfleisch, R.L. Prentice, The Statistical Analysis of Failure Time Data, second ed., Wiley, Hoboken, NJ, 2002. ISBN 978-0-471-36357-6.
