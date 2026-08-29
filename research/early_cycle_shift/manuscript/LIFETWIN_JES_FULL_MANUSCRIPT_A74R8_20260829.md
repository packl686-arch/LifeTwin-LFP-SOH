---
title: "Source-dependent reversals limit transferable early-life battery ranking: identifiability-gated issuance across heterogeneous ageing tests"
short-title: "When to issue early-life battery rankings"
date: 2026-08-29
---

# Source-dependent reversals limit transferable early-life battery ranking: identifiability-gated issuance across heterogeneous ageing tests

**Authors:** Yicheng Zhang; Jincheng Liu

**Affiliation:** School of Electrical and Automation Engineering, East China Jiaotong University, Nanchang 330013, Jiangxi, China

**Corresponding author:** Yicheng Zhang (email address to be completed in the submission system).

## Manuscript status and evidence boundary

This manuscript reports the evidence available at the 28 August 2026 cut-off for the *Journal of Energy Storage*, with *Energy and AI* retained only as a conditional alternative. The analysis concerns source-specific, observation-defined pairwise threshold-crossing order. It does not establish a shared physical-cycle L80 endpoint, external or blinded validation, or superiority over other models. “Primary” and pooled-logistic probabilities are numerically identical; the primary *procedure* adds an issuance/rejection rule. <!-- EVIDENCE:C01 -->

## Highlights

- Early-life rankings reverse across battery ageing-test source families.
- Pooled scores are favored on MATR; Farasis favors direct position-5.
- ISU is near-tied; Michigan is rejected at the retained margin.
- Interval-order rules block labels when pair order is not identifiable.
- Pre-truth commitments separate issuance from post-result selection.

## Abstract

Battery-life rankings may change across test schedules and capacity conventions. We compared a frozen, family-equal pairwise logistic score with direct position-5 and a random forest across accepted pairs from four development families, using source-specific, observation-defined threshold-crossing intervals. Pairs were scored only after clearing the frozen margin and having an identifiable order. Predictions for two internal holdouts were committed before truth access: Tongji failed its frozen gate and was retired, whereas RWTH passed under a later model generation; these are procedural contrasts. <!-- EVIDENCE:C02 --> At the result-informed 0.10 margin, Farasis favored direct position-5, MATR favored pooled logistic, ISU was nearly tied, and Michigan was rejected. On RWTH, primary and direct accuracy tied at 0.9536. The primary AUC edge was small (0.9872 versus 0.9849), whereas its log loss (0.2173 versus 0.2052) and Brier score (0.0588 versus 0.0565) were worse. Coverage ranged from 100% at margin 0.00 to 36.3% at 0.40. The results establish neither model superiority nor general transfer. RWTH is an internally process-sealed holdout, not external or blinded validation, and the endpoint is neither physical-cycle nor absolute L80. Primary and pooled probabilities are identical by construction; only the issuance procedure differs. The frozen conclusion is no clear general holdout value-add over direct position-5. <!-- EVIDENCE:C03 -->

**Keywords:** battery ageing; energy-storage testing; early-life ranking; source shift; selective prediction; interval censoring

## 1. Introduction

Cell ageing experiments can occupy test channels for months or years, while engineering teams must decide much earlier which cells, protocols, or campaigns deserve continued testing. Early-life ranking can support screening and test-channel allocation without requiring a universal long-horizon point forecast. A confident but incorrect ranking has practical costs: a promising cell may be terminated, a weak campaign may continue, or scarce diagnostic capacity may be allocated to the wrong specimen. A deployment-oriented system must answer two questions together: what order it predicts and whether the available evidence justifies issuing it.

Battery lifetime prediction has advanced from handcrafted early-cycle descriptors to statistical, deep-learning, cross-condition, and uncertainty-aware methods. Severson et al. showed that voltage-curve differences contain predictive early-life information [1], and subsequent work improved interpretability and statistical control [2]. BatteryML and BatteryLife expanded reusable infrastructure and benchmark coverage [3,4]. BatLiNet, meta-learning, foundation-model, retrieval, and discovery-learning studies have widened the set of source-shift and target-adaptation settings [5–9]. Conformal and reject-option methods further motivate explicit uncertainty and abstention [10–12]. These studies are not presumed inferior here. Several use richer electrochemical inputs, different endpoint definitions, labelled target data, or broader industrial collections, and they cannot be ranked fairly by name alone.

The word “cycle” hides a measurement-process problem. Across public battery sources, a capacity observation may be a dense discharge summary, a sparse reference performance test (RPT), a processed post-cleaning cycle, or a laboratory session ordinal. Failure may consequently be known at an exact recorded position, within a wide interval between inspections, or not before follow-up ends. Treating those clocks as a common physical-cycle L80 coordinate can turn measurement cadence into apparent prediction quality. It can also force labels onto pairs whose interval-censored outcomes overlap. For test evaluation, identifiability is a release condition, not a technical footnote.

Pooling can also hide predictor reversal. A feature learned from a trajectory may add information in one campaign yet duplicate or oppose a direct capacity signal in another. A high aggregate score can then coexist with harmful source-specific behavior. The relevant evidence unit is the complete source family: chemistry, protocol, measurement class, reference rule, inspection cadence, and censoring process. Pair rows are not exchangeable across those conditions. Performance observed after target truth is available cannot substitute for a prediction committed beforehand.

The study makes three contributions. First, it provides a source-family-isolated, same-pair comparison that exposes direction and performance reversals rather than hiding them in a macro winner. Second, it separates a conservative development-only source-support diagnostic from the final confidence-margin issuance rule and from interval-order identifiability, so that each refusal has an auditable cause. Third, it demonstrates prediction-before-truth discipline through two process-sealed internal holdout sequences: a consumed failure on Tongji and a passed task gate on RWTH using successive frozen model generations. Together, these elements form the LifeTwin engineering evaluation framework for heterogeneous battery ageing tests; they are not a claim of model superiority.

## 2. Materials and methods

### 2.1 Study questions and evidence roles

Four research questions were fixed in the study's manuscript skeleton. **RQ1** asked whether the frozen score retained direction and incremental value relative to direct position-5 across source families. **RQ2** asked which pairs had an observable order under event/censoring bounds. **RQ3** asked how the development source-support diagnostic and the final confidence margin changed issuance, coverage, and risk. **RQ4** asked whether committing predictions before truth constrained target-driven reselection even when a holdout failed.

Farasis, MATR, Michigan, and ISU were development families. Tongji was an internal process-sealed holdout for the earlier A63 model generation; after A64 opened its truth and the gate failed, Tongji was permanently consumed and was neither retrained on nor reopened. RWTH was reserved for the later A67 model generation; A71R3 committed predictions before A72R2 opened the permitted later capacity-check records. RWTH is a scored process-sealed internal holdout, not an external, independent-institutional, or blinded validation source. No existing source was reassigned as a new holdout. Codes such as A63, A64, A65, A66, A67, A71R3, A72R2, A73, and A74 are internal evidence-run identifiers; their roles are summarized in the Code availability section and Supplementary Table S1. <!-- EVIDENCE:C04 -->

### 2.2 Source-specific measurement constructs

Table 1 describes the measurement construct used by each development family and RWTH. The word “ordinal” is deliberate. Farasis uses grouped C/3 RPT order after the fifth unique RPT; MATR uses concatenated BEEP summary-record order for its A123 cells from the public FastCharge cohort [1,4]; Michigan uses a published processed cycle coordinate distributed with the BatteryLife benchmark [4]; ISU maps sparse RPT timestamps to documented raw cycling positions; and RWTH uses valid 2-A CU/CUv2 capacity-check session order. These coordinates support source-specific pair ordering but are not assumed to be the same physical clock. Planned inspection provenance and coarsening-at-random assumptions were not established across all sources; cross-source absolute-L80 comparability therefore remained blocked. <!-- EVIDENCE:C05 -->

**Table 1. Source-specific capacity and observation constructs.** Counts are physical cells at inventory and cells entering the frozen at-risk model-development or holdout flow. “NMC” follows the frozen source-family classification; it is not a new chemistry assay.

| Source family | Chemistry class | Physical cells | At risk | Event / right-censored (cells) | Capacity measurement | Prefix / endpoint coordinate | Inspection pattern | Evidence role |
|---|---|---:|---:|---:|---|---|---|---|
| Farasis | NMC | 123 | 117 | 58 / 59 | Grouped C/3 RPT capacity | Grouped RPT ordinal after fifth unique RPT | Sparse, cell-type-dependent RPT | Development; not physical-cycle L80 |
| MATR A123 | LFP | 135 | 134 | 83 / 51 | BEEP summary discharge capacity per recorded cycle | One-based concatenated summary-record position | Dense observation order; planned schedule unresolved | Development; one source-specific construct |
| Michigan | NMC | 40 | 40 | 40 / 0 | BatteryLife standardized discharge capacity | Published post-cleaning cycle coordinate | Dense processed order; planned schedule unresolved | Development; zero censoring |
| ISU | NMC | 251 | 189 | 174 / 15 | Raw sparse RPT C/5 discharge capacity | RPT timestamp mapped to raw cycling position | Sparse RPT; delayed landmark entry in 181 of 189 at-risk cells | Development; wide inspection intervals |
| RWTH | NMC | 48 | 48 | 48 / 0 | Valid CU/CUv2 2-A capacity-check session | Valid capacity-check ordinal | Session ordinal; 128 later records invalid under frozen rules | Process-sealed internal holdout |

The four development families supplied 480 at-risk feature rows and 25,943 identifiable training pairs: 3,329 Farasis, 7,024 MATR, 777 Michigan, and 14,813 ISU. Family-equal pair weights prevented the largest source from dominating the logistic objective. This weighting changes contribution to fitting; it does not make the measurement constructs physically interchangeable. <!-- EVIDENCE:C06 -->

![From heterogeneous test campaigns to committed, identifiable pair scores. Final performance uses confidence-margin issuance and interval-order identifiability; the conservative A65 source-support diagnostic is reported separately.](a74r8_assets/fig1_data_flow_a74r8.png)

### 2.3 Observation-defined event, censoring, and pair identifiability

For cell $i$, an observed threshold crossing was represented by an interval $(L_i,R_i]$, meaning that the cell was above threshold at $L_i$ and observed at or below threshold by $R_i$. A right-censored cell was represented by $T_i>C_i$. Threshold reference and entry rules were frozen source by source; they were not harmonized into a post-result absolute-L80 coordinate. Michigan used its 100th processed observation as the landmark and the median of observations 1--10 as reference; MATR used observation 100 and a nominal 1.1-Ah reference. Both excluded crossings at or before the landmark. ISU used a nominal 0.25-Ah reference and sparse C/5 RPT observations mapped to raw cycling position; 181 of 189 at-risk cells therefore entered after the landmark, and their likelihood was conditioned on the confirmed entry time. Farasis instead used the fifth grouped C/3 RPT as both reference-window endpoint and landmark, with the median of the five grouped RPT capacities as reference. RWTH used the fifth valid 2-A capacity-check session and the median of its five committed prefix capacities. Supplementary Section S2 states the endpoint, entry, and holdout gate rules in full.

The ordered-pair target was

$$
y_{ij}=\mathbf{1}(T_i>T_j),
$$

where $y_{ij}=1$ means the first cell crosses later than the second. A pair label was created only when the bounds forced one order. For two interval events, $R_i\le L_j$ identified cell $i$ as earlier and $R_j\le L_i$ identified it as later. For event versus censoring, an event with $R_i\le C_j$ was earlier than the censored cell; the symmetric rule applied when the second cell had the event. Overlapping intervals and censor-versus-censor pairs were unidentifiable. They were retained in flow accounting but not assigned midpoint or imputed labels. <!-- EVIDENCE:C07 -->

### 2.4 Outcome-free prefix representation

Each at-risk cell contributed the first five valid normalized capacity checks. The within-cell reference was the median of those first five valid checks, with the Farasis variant explicitly using the first five grouped RPT observations. The nine frozen features were normalized capacity at positions 1--5, the position-1-to-position-5 difference, the corresponding slope, the interquartile range, and the valid-observation count. The feature vector contained no event time, censoring indicator, follow-up length, recovery status, final lifetime, or target truth. <!-- EVIDENCE:C08 -->

For an ordered pair, the logistic model received the standardized difference between the first and second cell feature vectors. With coefficient vector $\beta$, its output was

$$
p_{ij}=\operatorname{sigmoid}\{(z_i-z_j)^\mathsf{T}\beta\}=P(T_i>T_j\mid z_i,z_j).
$$

The A67 model used nine features, zero intercept, $C=0.001$, and family-equal pair weights. If family $s$ contributed $n_s$ pairs, with $S=4$ families and $N=\sum_s n_s$ pairs, every pair in that family received weight $w_{s,k}=N/(S n_s)$. Thus, each family had the same total weight and the mean pair weight was one. The valid-count feature was constant at five in the frozen rows; its standardized scale was one and its fitted coefficient was zero. The position-1-to-5 difference and slope were also exactly collinear because the slope divided that difference by four. They are retained as frozen schema redundancy, not counted as independent information. The model digest and coefficients were sealed before any RWTH member listing, numeric payload, endpoint, or truth access.

### 2.5 Models and fair comparators

The **primary / pooled-logistic score** was the A67 family-equal logistic probability, and the two labels denote the same numbers by construction: “primary” refers to the procedure that combines this score with the issuance rule of Section 2.6, not to a second predictive model. Tables keep the combined label so that no comparison is misread as two fitted models.

The **direct position-5 comparator** ranked cells using normalized capacity at the fifth valid observation. For ordered pair $(i,j)$, it used

$$
p^{\mathrm{direct}}_{ij}=\operatorname{sigmoid}\{(x_{i5}-x_{j5})/\sigma_5\},
$$

where a larger position-5 capacity predicts that the first cell crosses later and $\sigma_5=0.009889333335771735$ is the population standard deviation (`ddof=0`) of position-5 capacity over the four A67 development families. It is a fair baseline because it uses the same prefix horizon, pair truth, and accepted pair identities. Its strong performance is part of the scientific result and is not treated as an inconvenience.

The **random-forest comparator** used the same nine feature differences and family-equal pair construction. It contained 500 trees, maximum depth 4, square-root feature subsampling, minimum leaf size 5, and seed 20260828. The forest was frozen with A67 before RWTH truth.

Literature methods were classified as executed, not executable under the available fields, or not executed under the same estimand. Delta-Q(V), the BatteryLife benchmark's CyclePatch method, and BatLiNet were not declared inferior because a fair same-input reproduction was unavailable. The present direct and random-forest comparisons are the only head-to-head baselines in the main efficacy tables. <!-- EVIDENCE:C09 -->

### 2.6 Issuance and rejection

A66/A67 issued a pair when the frozen score satisfied

$$
|p_{ij}-0.5|\ge m
$$

and rejected it otherwise. The retained development margin was $m=0.10$. A66 selected this value after development OOF results were observed, so it is result-informed rather than prospective. A source-family result was issued only if at least 25 pairs were both accepted and truth-identifiable and their coverage among truth-identifiable pairs was at least 0.10. A74 consequently reported the complete fixed grid $m\in\{0.00,0.05,0.10,0.15,0.20,0.25,0.30,0.40\}$, all sources, and every predeclared difficulty stratum. Margin sensitivity was descriptive post-result attribution and was not used to redefine the primary metric or select a more favorable source. <!-- EVIDENCE:C10 -->

A65 had earlier tested a different, deliberately conservative source-support selector. For source expert $e$, it standardized the same nine features on that expert's training cells, computed $d_e(x)=\sqrt{\operatorname{mean}(z_e(x)^2)}$, and defined pair distance as the larger cell distance. Support required a frozen expert-distance quantile, sufficient supported-expert fraction, unanimous supported-expert direction, and a minimum supported-expert margin. That diagnostic rejected issuance for every held-out development family. It was not carried forward as a pair-level gate in A66/A67 and was not part of RWTH issuance; Supplementary Section S3 reports its per-source results.

Outcome identifiability and issuance were separate. A pair could be committed and accepted by the score yet remain unscorable because its later event intervals overlapped. Conversely, an identifiable pair could be rejected because the score was too close to 0.5; a family could also fail the minimum-count or coverage gate. This separation prevents accuracy from being inflated by silently removing only inconvenient labels.

### 2.7 Prediction-before-truth commitments

The holdout sequence was `fit and freeze → compute target-prefix scores → commit predictions → open permitted later records → construct truth → score`. For RWTH, A67 sealed the model without RWTH access. A71R3 committed 1,128 pair predictions for 48 cells at `2026-08-28T02:39:36.645385Z`; permitted truth access began at `2026-08-28T02:53:17.750981Z`. Qualification required 48 cells in total and at least 25 at-risk cells, interval events, accepted pairs, and identifiable pairs. The score gate required both accuracy and AUC of at least 0.70. A72R2 performed no development training or model reselection. A separate read-only validator recomputed denominators and metrics from the sealed payload. This is internal procedural sealing, not third-party blinding: the commitment timestamps are reproducibility records rather than independent attestations, and a prospective external use of this discipline would require a publicly verifiable commitment (for example, a published digest with a trusted timestamp) before truth access. <!-- EVIDENCE:C11 -->

Tongji followed the same prediction-before-truth principle for an earlier A63 model generation. The model was frozen at `2026-08-27T20:24:58+08:00`, predictions were committed at `2026-08-27T12:31:50.809691Z`, and permitted truth scoring began at `2026-08-27T12:50:37.456509Z`. Its frozen family gate required at least 25 issued identifiable pairs, coverage of at least 0.20, accuracy of at least 0.80, AUC of at least 0.90, and selective-risk improvement of at least 0.05; A64 failed. The later A67/RWTH sequence cannot be used to rescore or rehabilitate Tongji. The two sequences demonstrate the consequence of commitment, in which both favorable and unfavorable outcomes remain binding; they are not a comparative efficacy test between identical models.

### 2.8 Metrics and uncertainty

All model comparisons used identical issued, truth-identifiable pair rows. Accuracy assigned label 1 when $p\ge0.5$, so an exact probability tie was resolved toward “first cell later.” AUC used rank sums with average ranks for tied probabilities; it was reported `NA` with a reason for empty or one-class rows. Log loss clipped probabilities to $10^{-15}$ at each boundary, whereas Brier score used the unmodified probability. Coverage was the number of issued pairs whose later bounds identify an order, divided by all truth-identifiable committed pairs; issued-but-unidentifiable pairs are excluded from the numerator. Metrics were reported per source before any cross-source interpretation. Because pair rows share physical cells, no parametric significance test is attached to the paired differences in this paper; comparisons are read descriptively, together with the conditional intervals below.

Pair rows share physical cells and are not independent sampling units. A73 therefore resampled the 48 RWTH physical cells 5,000 times and reweighted fixed pair predictions by cell multiplicities. These percentile intervals are conditional fixed-prediction physical-cell bootstrap intervals: they include neither model refitting nor source/campaign sampling uncertainty. They are not algorithm-level confidence intervals or evidence of external generalization. <!-- EVIDENCE:C12 -->

## 3. Results

### 3.1 Eligibility, issuance, and identifiability

All 48 RWTH cells were at risk under the frozen endpoint rule, all 48 had interval events, and none was right-censored. Five prefix sessions per cell generated 1,128 committed unordered pairs. The later CU/CUv2 audit also encountered 128 invalid session-level observations across 41 cells (at most five per cell), all because the frozen 2-A AhStep capacity lay outside 0.5--3.0 Ah. Those observations were omitted, but their cells remained in the cohort; the capacity rule selected session rows with $1.8\le|I|\le2.2$ A and used the session maximum AhStep. At margin 0.10, 818 pairs were issued and 310 rejected. Of the issued pairs, 603 were truth-identifiable and 215 were unidentifiable because their later bounds did not force an order. Across all committed pairs, 749 were identifiable and 379 unidentifiable. Performance results below therefore refer to the 603 pairs satisfying both issuance and identifiability, not to all possible RWTH pairs. <!-- EVIDENCE:C13 -->

The 603 scored pairs corresponded to 73.7% of issued pairs and 80.5% of all truth-identifiable pairs. No artificial label was generated for the 215 issued but overlapping pairs. This denominator precedes every performance comparison.

### 3.2 Core result: source-dependent reversal

At margin 0.10, the incremental behavior of the pooled score relative to direct position-5 differed sharply by source (Table 2; Figure 2). On Farasis, direct position-5 was better in accuracy by 0.0571 and in AUC by 0.1672. It also had lower log loss (0.3811 versus 0.9788) and Brier score (0.1189 versus 0.2033). On MATR, the direction reversed: the pooled score was higher in accuracy by 0.7871 and AUC by 0.8723, with lower log loss (0.0985 versus 0.7092) and Brier score (0.0210 versus 0.2580). On ISU, point differences were small: accuracy differed by 0.0020 and AUC by 0.0073 in favor of the pooled score, whereas direct position-5 had slightly lower log loss and Brier score. Michigan produced no issued pairs. These development results are computed on the immutable out-of-fold rows of the A65 four-source leave-one-development-out (LODO) diagnostic, in which each family's rows are scored out-of-fold; the A66 selector issued Farasis, MATR, and ISU and rejected Michigan on those rows, and under the strongly regularized model (C=0.001), whose probabilities are compressed toward 0.5, it retained none of Michigan's pairs. <!-- EVIDENCE:C14 -->

**Table 2. Same-pair source attribution at margin 0.10.** Margin 0.10 was selected after development results were observed. Issued counts are issued pairs whose later bounds identify an order; coverage is that count divided by all truth-identifiable pairs (expressed as a fraction). Michigan's coverage is a true zero, not `NA`. Differences are computed from unrounded values.

| Source | Issued and identifiable / identifiable | Coverage | Primary accuracy | Direct accuracy | Δ accuracy | Primary AUC | Direct AUC | Δ AUC | Issuance interpretation |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Farasis | 2,418 / 3,329 | 0.726 | 0.7833 | 0.8404 | -0.0571 | 0.7421 | 0.9092 | -0.1672 | Direct better |
| MATR | 5,387 / 7,024 | 0.767 | 0.9844 | 0.1973 | +0.7871 | 0.9960 | 0.1237 | +0.8723 | Pooled score better |
| Michigan | 0 / 777 | 0.000 | NA | NA | NA | NA | NA | NA | Reject at 0.10 |
| ISU | 6,397 / 14,813 | 0.432 | 0.8493 | 0.8473 | +0.0020 | 0.8964 | 0.8891 | +0.0073 | Near tie |
| RWTH | 603 / 749 | 0.805 | 0.9536 | 0.9536 | 0.0000 | 0.9872 | 0.9849 | +0.0023 | No clear general value-add |

![Source-specific differences between the primary/pooled score and direct position-5 on the same issued pairs. Positive accuracy/AUC differences favor primary; positive log-loss/Brier differences favor direct. Michigan was rejected rather than scored.](a74r2_assets/fig2_source_reversal.png)

The central empirical result is the absence of a pooled winner. The same score added strong source-specific information on MATR, lost to the direct check on Farasis, was nearly tied on ISU, and could not be issued on Michigan at the retained margin. RWTH was predictable but offered no accuracy gain over the direct check. A single average would conceal the release risk exposed by these regimes.

### 3.3 RWTH same-pair holdout score

On the 603 RWTH pairs, the primary/pooled logistic and direct position-5 both reached 0.9536 accuracy (Table 3). Primary AUC was 0.9872, only 0.0023 above direct position-5 at 0.9849. Probability metrics favored direct position-5: primary log loss was 0.2173 versus 0.2052, and primary Brier score was 0.0588 versus 0.0565. The random forest reached 0.9519 accuracy, 0.9798 AUC, 0.2717 log loss, and 0.0687 Brier score. <!-- EVIDENCE:C15 -->

**Table 3. RWTH process-sealed internal holdout metrics on identical issued, truth-identifiable pairs.** Boldface is intentionally omitted; the table is not a winner declaration.

| Model | Accuracy | AUC | Log loss | Brier score | n |
|---|---:|---:|---:|---:|---:|
| Primary / pooled logistic | 0.9536 | 0.9872 | 0.2173 | 0.0588 | 603 |
| Direct position-5 | 0.9536 | 0.9849 | 0.2052 | 0.0565 | 603 |
| Random forest | 0.9519 | 0.9798 | 0.2717 | 0.0687 | 603 |

A73's conditional cell bootstrap placed the paired primary-minus-direct AUC difference between -0.0012 and 0.0105 at the 2.5th and 97.5th percentiles; the corresponding primary-minus-random-forest interval was -0.0040 to 0.0299. These intervals crossed zero. They do not incorporate retraining or model-selection uncertainty and are reported only as supplementary stability diagnostics. <!-- EVIDENCE:C16 -->

The frozen A74 conclusion, restated in plain terms, is that no clear general holdout value-add over the direct comparator was established. This conclusion is stronger than saying that the holdout was unpredictable (the task was highly predictable) and narrower than claiming that no trajectory model could ever help. It states that this frozen predictor and benchmark did not establish a general incremental advantage over the fair direct baseline.

### 3.4 Margin and pair-difficulty sensitivity

All eight predeclared A74 margins are shown in Figure 3 and Supplementary Table S2. At margin 0.00, all 749 truth-identifiable RWTH pairs were issued and primary accuracy was 0.8999 (direct 0.9039). Raising the margin monotonically reduced coverage while selecting easier pairs. At 0.10, coverage was 0.8051 and both models reached 0.9536 accuracy. At 0.30, coverage was 0.4980 and both models reached 1.000 accuracy; at 0.40, coverage fell to 0.3632 while both remained perfect on the selected pairs. The increase in accuracy therefore reflected selection of easier pairs and was not model-specific. <!-- EVIDENCE:C17 -->

![RWTH coverage and same-pair probability metrics over all eight margins. The dashed line marks margin 0.10, selected after development results were observed.](a74r2_assets/fig3_rwth_margin_sensitivity.png)

Difficulty stratification did not reveal a hidden general advantage. In the low-confidence `[0.00,0.05)` stratum (72 pairs), direct position-5 exceeded primary by 0.0417 accuracy and 0.0518 AUC. In `[0.05,0.10)` (74 pairs), accuracy tied and direct AUC was higher by 0.0156. In `[0.10,0.20)` (139 pairs), accuracy tied while primary AUC was higher by 0.0381. The `[0.20,0.30)` stratum (91 pairs) and the `[0.30,0.50]` stratum (373 pairs) also tied in accuracy, with small or zero AUC differences; the five confidence strata partition all 749 truth-identifiable pairs. <!-- EVIDENCE:C18 -->

Truth-ordinal separation showed 385 zero-gap pairs, for which accuracy tied and primary AUC exceeded direct by 0.0038; all 188 one-gap and 30 two-to-three-gap pairs were perfect ties. No pair had a separation of at least four under the frozen bin. All 48 RWTH event intervals had width one, so every scored pair was built from width-1 intervals and the width-2--3 and width-at-least-4 strata were empty. Empty and degenerate rows were retained in Supplementary Table S3. Across every predeclared RWTH stratum with at least 25 pairs, none showed simultaneous primary accuracy and AUC gains. <!-- EVIDENCE:C19 -->

### 3.5 Two committed holdout outcomes

The earlier Tongji sequence demonstrates why pre-truth commitment matters when results are unfavorable. A63 committed predictions before truth. A64 then observed 78 at-risk cells (63 threshold crossings and 15 right-censored), 2,156 truth-identifiable pairs, and 533 issued identifiable pairs. Selective accuracy was 0.1182, AUC 0.1106, and log loss 8.4069; rejection worsened rather than improved risk, and without the margin gate the same committed predictions reached accuracy 0.2987 and AUC 0.1873 (Supplementary Section S9), so the failure was not created by selective scoring. A dedicated orientation audit consistently defined the target as “first cell later” and found no implementation sign error. Tongji was consequently recorded as a consumed failed process-sealed internal holdout and was never reopened, sign-flipped, or converted to training data. <!-- EVIDENCE:C20 -->

RWTH followed the later A67/A71R3/A72R2 sequence and passed the frozen task gate. It showed that pair ordering was feasible under the RWTH capacity-check process, but A74 showed no clear general model value beyond direct position-5. Tongji and RWTH used different frozen model generations and cannot be interpreted as a head-to-head improvement. Chemistry mixture remains unresolved for Tongji. Endpoint/observation-process mismatch and unsupported prefix transfer are plausible mechanisms, but the available aggregate evidence does not establish a causal explanation. <!-- EVIDENCE:C21 -->

![Two prediction-before-truth sequences. Tongji failed and was consumed; RWTH passed the task gate but did not establish clear model value-add. The sequences used different frozen model generations.](a74r2_assets/fig4_sealed_holdout_chronology.png)

## 4. Discussion

### 4.1 What transferred and what did not

RWTH establishes that the *ranking task* can be predictable from five early capacity checks under one previously unopened, process-sealed source. It does not establish consistent incremental value of the nine-feature score. Accuracy was identical to direct position-5, the AUC difference was small, probability metrics were worse, and the conditional AUC interval crossed zero. The distinction between task feasibility and model value is essential. A model can achieve a high score because the target is easy under the accepted subset, while adding little beyond a direct measurement.

A complementary asymmetry deserves emphasis: the one holdout that passed its task gate is also the least informative source for the identifiability mechanism itself. RWTH had no right-censored cells, every event interval had width one, and 80.5% of its truth-identifiable pairs were scorable, whereas the framework's stress cases sit in the development families: ISU's inspection intervals have median width 118 on its own coordinate and 181 of its 189 at-risk cells had delayed landmark entries, while Michigan, whose intervals are narrow, failed at the confidence gate instead. The release gates were therefore exercised procedurally on every source, but their statistical consequences are best read from the development families rather than from RWTH alone. A four-source leave-one-development-out diagnostic went further: under the conservative source gate, issuance was rejected for every held-out family in turn (Supplementary Section S1), so that diagnostic likewise found no positive cross-family transfer.

The development results reinforce that conclusion rather than weaken it. MATR demonstrates that trajectory information can be decisive in one source; Farasis demonstrates that the same learned direction can be less reliable than a direct check; ISU shows near equivalence; Michigan shows a source for which the procedure should not issue at the selected margin. The reversal is the useful scientific result. It identifies source-family evaluation as a necessary part of battery-model release testing.

### 4.2 Implications for energy-storage testing and evaluation

A source family is more than a dataset name. It combines cell chemistry, test protocol, temperature and rate regime, capacity-measurement class, reference definition, inspection cadence, censoring, and data processing. A predictor trained on one combination may encode a relationship that reverses under another. In an energy-storage test laboratory, such a reversal can be more consequential than a modest change in pooled AUC because it affects which specimens or protocols continue consuming test resources.

We treat issuance as a test-quality control decision. The identifiability check asks whether later evidence actually orders the pair. The final confidence check asks whether the early score is sufficiently removed from ambiguity, while the separate A65 diagnostic asks whether a held-out source lies within the frozen experts' feature support. The commitment check asks whether the prediction existed before target truth. Keeping these questions separate prevents overlap, unsupported transfer, and post-result reselection from being hidden as ordinary prediction error.

The margin curve further illustrates the operational choice. Increasing the margin can make the issued set more accurate by rejecting harder pairs, but it also reduces coverage. At RWTH, both primary and direct position-5 followed the same accuracy–coverage pattern. Rejection is therefore a procedure-level property in this experiment, not evidence that the learned score itself is better. A deployment policy would require explicit costs for false issuance and refusal; the present study reports the empirical trade-off without inventing a field cost matrix.

### 4.3 Relationship to prior work

The present task differs from point lifetime prediction and does not claim superiority to Delta-Q(V), BatteryLife/CyclePatch, BatLiNet, retrieval, conformal, meta-learning, foundation-model, or discovery-learning systems. Severson's early-cycle representation used voltage-curve differences and a point cycle-life target [1]. BatteryLife integrated 16 datasets and reported broad benchmarking under its processing conventions [4]. BatLiNet addressed cross-condition prediction with inter-cell deep learning [5]. Zou et al. reported targeted Xi'an Jiaotong University (XJTU) external confirmation after compatibility screening [8], and Liu et al. evaluated conformal intervals within the Severson/MATR family [10]. Recent meta-learning and foundation-model studies considered unseen-condition adaptation and target-prefix exposure [6,7], while Discovery Learning used 123 industrial pouch cells and active experimental design [9].

The interval-derived pair labels also belong to an older statistical lineage: comparing orderings when event times are interval-censored or right-censored. Nonparametric treatment of such data goes back to Turnbull's self-consistency estimator [13], and concordance assessment under censoring underlies Harrell's C-index [14] and the concordance probability of Gönen and Heller [15]; the broader regression framework for such outcomes is treated in standard survival-analysis references [16]. The present pair-truth construction applies that separability logic to source-specific observation ordinals; its novelty lies not in the label algebra but in combining identifiability, a separately reported source-support diagnostic, confidence-margin issuance, and prediction-before-truth commitments across heterogeneous test campaigns.

LifeTwin's contribution is complementary: interval-derived pair truth, explicit source-family isolation, same-pair direct comparison, rejection, and prediction-before-truth commitments. Those choices expose whether a result is identifiable and when a prediction was fixed. A fair accuracy comparison with richer literature systems would require the same raw fields, endpoint, target exposure, split, and budget. Because those conditions were not met, this manuscript labels such methods “not executed under the same estimand” instead of ranking them.

### 4.4 Why this is not a model-superiority study

Four results rule out a model-superiority interpretation. First, the primary probability equals the pooled-logistic probability; only the issuance procedure differs. Second, direct position-5 is competitive and sometimes clearly better. Third, RWTH log loss and Brier score favor the direct comparator. Fourth, the random forest is only one same-input nonlinear baseline and cannot stand in for all nonlinear or deep methods. The manuscript's central claim is therefore about source-dependent transfer and evidence-controlled issuance, not a universal algorithm winner.

This framing is positive in an engineering sense. It provides a reproducible release test for detecting a harmful source reversal before a ranking is signed. It also preserves the successful task result on the 603 issued, truth-identifiable RWTH pairs, of which 95.36% were correctly ordered, without converting it into an unsupported model claim. Its value lies in a disciplined decision boundary: issue only when source, outcome, and chronology support the decision.

### 4.5 Limitations

Several limitations define the reach of the conclusions. Only one process-sealed internal holdout passed the task gate, and no external or institutionally blinded validation was performed. Tongji and RWTH used different model generations. Margin 0.10 was selected after development results were seen, and A74 itself was post-result attribution. The prediction-before-truth discipline is attested by internal repository records rather than an external notary. Numeric endpoint, entry, metric, and holdout gate rules are reproduced in Supplementary Sections S2--S4 and remain traceable to the frozen payloads. The executed baselines are two in-house comparators, with no published method rerun under the same pair estimand, so the fairness boundary rests on the execution map of Supplementary Section S10. The source clocks remain non-interchangeable; RWTH is a valid capacity-check ordinal, Farasis is an RPT ordinal, and the result is not physical-cycle L80 prediction. Inspection scheduling and coarsening-at-random assumptions were not established across sources.

Pair rows share cells, so their nominal count overstates independent sampling information. A73 partly addressed this by resampling physical cells, but it conditioned on fixed predictions and one source. Campaign, protocol, and batch group fields were not consistently available for a stronger group-aware analysis. RWTH contained no right-censored endpoint cells, limiting evidence about censoring behavior on that holdout. All RWTH event intervals had width one, making width sensitivity degenerate. Chemistry-specific causal attribution was unavailable, especially for the mixed Tongji aggregate. Finally, the evidence comes from cell ageing tests rather than online stationary-storage operation.

### 4.6 Prospective evaluation route

Future work should retain the current evidence roles. Any new family intended as a holdout must receive that role before byte access. Feature, family-weight, and interval-rule ablations must be frozen before refitting. If campaign or protocol identifiers can be recovered without outcome leakage, group-aware evaluation should replace cell-only internal splitting. Field-compatible Delta-Q(V), survival/AFT, BatteryLife/CyclePatch, and BatLiNet comparators should be executed only where the same prefix and endpoint can be constructed; otherwise the missing-field boundary should be reported. None of these future steps is assumed to produce a favorable result.

## 5. Conclusions

The frozen early-life ranking changed direction across source families. MATR favored the pooled trajectory score, Farasis favored the direct fifth-capacity check, ISU was nearly tied, and Michigan was rejected. RWTH was highly predictable: 575 of its 603 issued, truth-identifiable pairs (95.36%) were correctly ordered, primary accuracy matched direct position-5, its AUC edge was only 0.0023, and its log loss and Brier score were worse. The frozen conclusion label remains `no_clear_general_holdout_value_add_over_direct_pos5`, the study's machine-readable summary of the result above.

The practical contribution is a release rule with three checks. The later pair order must be identifiable; the early score must clear the frozen confidence margin and family-level count/coverage requirements; and the prediction must be committed before truth is opened. A separate development diagnostic asks whether a held-out source lies within the frozen experts' feature support, but that conservative A65 rule was not part of A66/A67 or RWTH pair issuance. Tongji shows that a failed commitment remains failed, whereas RWTH shows that passing the task gate does not establish model superiority. For heterogeneous ageing tests, the decision is whether source, outcome, and chronology justify issuing a ranking, not which score wins after pooling.

Operationally, the release check reduces to a five-step protocol that a test laboratory can execute before any ranking is signed:

1. Fix the source family's measurement construct, endpoint threshold, and entry rule before accessing any target data.
2. Confirm that each pair's later bounds force exactly one order; pairs whose intervals overlap are refused, never imputed.
3. Issue a pair prediction only when it clears the frozen confidence margin, and report any separate source-support diagnostic without conflating the two rules.
4. Commit predictions to an immutable, timestamped store before any permitted truth access.
5. Report per-source results on the common issued-and-identifiable denominator, with coverage, before any cross-source summary.

The protocol is deliberately model-agnostic: it constrains when a ranking may be issued, not which model must win.

## Data availability

The study uses public battery sources subject to their original terms and locally governed custody records. Restricted or custody-only archives are not redistributed. FastCharge/MATR and ISU were also used in historical V1 development, but historical complete-case outputs are not current evidence. The current A67 pairwise model uses Farasis, MATR, Michigan, and ISU as development families. Tongji and RWTH were holdouts and were never used for their corresponding model training. Per-source licence and redistribution boundaries are listed in Supplementary Section S11; no restricted or custody-only archive is redistributed. The MATR A123 cells come from the public FastCharge cohort [1], and the Michigan representation follows the BatteryLife benchmark distribution [4]; the remaining families are governed by local custody records, with access available on reasonable request to the authors. <!-- EVIDENCE:C22 -->

## Code availability and reproducibility

The evidence-bearing runs are A64 (Tongji truth opening and consumed-failure scoring), A65 (four-source out-of-fold diagnostic), A66 (result-informed confidence-margin selection), A67 (final four-family model freeze), A71R3 (RWTH prediction commitment), A72R2 (RWTH truth opening and holdout scoring), A73 (conditional physical-cell bootstrap), and A74 (post-result grid attribution). Frozen payloads, protocols, hashes, semantic validators, and failure records are retained separately; no public repository or DOI exists for this version, and the archived payloads are available to the editors on reasonable request. The same-pair source/margin/difficulty tables and Figures 1--4 are generated directly from the immutable A74 result. Hashes prove byte identity, not scientific validity. A clean-extract replay and public-release closure are required before submission; no repository, archive, or DOI has been published by this drafting step. <!-- EVIDENCE:C23 -->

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

The accompanying file `LIFETWIN_JES_SUPPLEMENT_A74R8_20260829.md` contains source flows, endpoint rules, complete margin and difficulty-stratum records, uncertainty boundaries, the Tongji/RWTH chronology, competitor execution boundaries, and claim-to-evidence provenance. Machine-readable Tables S2 and S3 are supplied in `a74r2_assets/`.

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
