---
title: "Source-dependent reversals limit transferable early-life battery ranking: identifiability-gated issuance across heterogeneous ageing tests"
short-title: "When to issue early-life battery rankings"
date: 2026-08-28
bibliography: ../literature/references.bib
link-citations: true
---

# Source-dependent reversals limit transferable early-life battery ranking: identifiability-gated issuance across heterogeneous ageing tests

## Manuscript status and evidence boundary

This is the S2 full-manuscript draft prepared from the user-approved Correction 4 skeleton. The evidence cut-off is 28 August 2026. The primary target is the *Journal of Energy Storage*; *Energy and AI* is a conditional backup only. The manuscript evaluates source-specific, observation-defined pairwise threshold-crossing order. It does not claim a common physical-cycle L80 endpoint, external or blinded validation, or superiority of one model over the field. The score referred to as “primary” is numerically the same pooled-logistic score used in the unselective comparator; the primary *procedure* additionally applies an issuance/rejection rule. <!-- EVIDENCE:C01 -->

## Highlights

- One frozen early-life score reversed relative to a fair direct capacity baseline across source families.
- MATR favored the pooled score, Farasis favored direct position-5, ISU was nearly tied, and Michigan was rejected.
- RWTH was highly predictable, but the pooled score showed no clear general value beyond direct position-5.
- Interval-order identifiability prevents overlapping outcomes from being converted into artificial labels.
- Prediction-before-truth commitments distinguish prospective issuance from post-result model selection.

## Abstract

Early battery-life models are often compared after pooling cells or treating unlike inspection coordinates as interchangeable. For storage testing, the operational decision is stricter: whether an early-life ranking can be issued for a new test source and when it should be rejected. We evaluated a frozen family-equal pairwise logistic score, the identical unselective pooled-logistic score, a fair direct fifth-capacity comparator, and a random forest on the same pair identities. Four public development families contributed source-specific observation-defined threshold-crossing intervals. Outcomes were scored only when event or censoring bounds identified pair order; a confidence/support rule could reject issuance. Two internal holdout sequences committed predictions before target truth was opened. The first, Tongji, failed and was permanently consumed. The second, RWTH, used a later frozen model generation and passed the task gate; the two sequences are therefore a procedural contrast, not a same-model comparison. <!-- EVIDENCE:C02 -->

Incremental value reversed by source at the result-informed margin of 0.10. Direct position-5 was better on Farasis (accuracy 0.8404 versus 0.7833; AUC 0.9092 versus 0.7421), whereas the pooled score was better on MATR (accuracy 0.9844 versus 0.1973; AUC 0.9960 versus 0.1237). ISU was nearly tied and Michigan produced no issued pairs. On the process-sealed RWTH internal holdout, primary and direct position-5 both achieved 0.9536 accuracy on the same 603 identifiable accepted pairs. Primary AUC was 0.9872 versus 0.9849, but log loss was worse (0.2173 versus 0.2052) and Brier score was worse (0.0588 versus 0.0565). No predeclared RWTH stratum with at least 25 pairs showed simultaneous accuracy and AUC gains. Across margins 0.00--0.40, higher margins traded coverage for easier accepted pairs; at 0.00 coverage was 100% and primary accuracy 0.8999, whereas at 0.30 coverage was 49.8% and both primary and direct accuracy were 1.000. <!-- EVIDENCE:C03 -->

The frozen score therefore did not transfer consistently across source families, and RWTH did not establish clear general value beyond direct position-5 (`no_clear_general_holdout_value_add_over_direct_pos5`). The engineering contribution is an issuance framework that separates outcome identifiability, source support, explicit rejection, and prediction-before-truth commitment. For heterogeneous battery ageing tests, the central deployment question is not which score wins after pooling, but whether the source, outcome, and pre-truth evidence justify issuing the ranking at all.

**Keywords:** battery ageing; energy-storage testing; early-life ranking; source shift; selective prediction; interval censoring; rejection; reproducible evaluation

## 1. Introduction

Cell ageing experiments occupy test channels for months or years, yet engineering teams must decide much earlier which cells, protocols, or campaigns warrant continued testing. Early-life ranking can support screening and test-channel allocation without requiring a universal long-horizon point forecast. The cost of an incorrect confident ranking, however, is practical: a promising cell may be terminated, a weak campaign may continue, or scarce diagnostic capacity may be allocated to the wrong specimen. A deployment-oriented system must therefore answer two questions together—what order it predicts and whether the available evidence is sufficient to issue that order.

Battery lifetime prediction has advanced from handcrafted early-cycle descriptors to statistical, deep-learning, cross-condition, and uncertainty-aware methods. Severson et al. showed that voltage-curve differences contain predictive early-life information [@Severson2019DataDriven], and subsequent work improved interpretability and statistical control [@Attia2021Statistical]. BatteryML and BatteryLife expanded reusable infrastructure and benchmark coverage [@Zhang2024BatteryML; @Tan2025BatteryLife]. BatLiNet, meta-learning, foundation-model, retrieval, and discovery-learning studies have widened the set of source-shift and target-adaptation settings [@Zhang2025BatLiNet; @Zhang2026MetaLearning; @Zhang2026FoundationCrossDataset; @Zou2026Retrieval; @Zhang2026DiscoveryLearning]. Conformal and reject-option methods further motivate explicit uncertainty and abstention [@Liu2026BatteryConformal; @Geifman2019SelectiveNet; @Hendrickx2024RejectSurvey]. These studies are not presumed inferior here. Several use richer electrochemical inputs, different endpoint definitions, labelled target data, or broader industrial collections, and they cannot be ranked fairly by name alone.

An unresolved problem is the measurement process hidden beneath the word “cycle”. Across public battery sources, a capacity observation may be a dense discharge summary, a sparse reference performance test (RPT), a processed post-cleaning cycle, or a laboratory session ordinal. Failure may consequently be known at an exact recorded position, within a wide interval between inspections, or not before follow-up ends. Treating those clocks as a common physical-cycle L80 coordinate can turn measurement cadence into apparent prediction quality. It can also force labels onto pairs whose interval-censored outcomes overlap. In a test-evaluation setting, identifiability is therefore a release condition rather than a technical footnote.

Pooling can hide another problem: predictor reversal. A feature learned from a trajectory may add information in one campaign yet duplicate or oppose a direct capacity signal in another. A high aggregate score can then coexist with harmful source-specific behavior. The relevant evidence unit is the complete source family—chemistry, protocol, measurement class, reference rule, inspection cadence, and censoring process—not an exchangeable pool of pair rows. Likewise, performance observed after target truth is available cannot substitute for a prediction committed before truth.

This study makes three contributions. First, it provides a source-family-isolated, same-pair comparison that exposes direction and performance reversals rather than hiding them in a macro winner. Second, it couples an interval-order identifiability rule with a source-support and confidence gate, producing an explicit `issue` or `reject` decision. Third, it demonstrates prediction-before-truth discipline through two process-sealed internal holdout sequences: a consumed failure on Tongji and a passed task gate on RWTH using successive frozen model generations. The result is an engineering evaluation framework for heterogeneous battery ageing tests, not a claim of model superiority.

## 2. Materials and methods

### 2.1 Study questions and evidence roles

Four research questions were fixed by the approved manuscript skeleton. **RQ1** asked whether the frozen score retained direction and incremental value relative to direct position-5 across source families. **RQ2** asked which pairs had an observable order under event/censoring bounds. **RQ3** asked how support and confidence gates changed coverage and risk. **RQ4** asked whether committing predictions before truth constrained target-driven reselection even when a holdout failed.

Farasis, MATR, Michigan, and ISU were development families. Tongji was an internal process-sealed holdout for the earlier A63 model generation; after A64 opened its truth and the gate failed, Tongji was permanently consumed and was neither retrained on nor reopened. RWTH was reserved for the later A67 model generation; A71R3 committed predictions before A72R2 opened the permitted later capacity-check records. RWTH is a scored process-sealed internal holdout, not an external, independent-institutional, or blinded validation source. No existing source was reassigned as a new holdout. <!-- EVIDENCE:C04 -->

### 2.2 Source-specific measurement constructs

Table 1 describes the measurement construct used by each development family and RWTH. The word “ordinal” is deliberate. Farasis uses grouped C/3 RPT order after the fifth unique RPT, MATR uses concatenated BEEP summary-record order, Michigan uses a published processed cycle coordinate, ISU maps sparse RPT timestamps to documented raw cycling positions, and RWTH uses valid 2-A CU/CUv2 capacity-check session order. These coordinates support source-specific pair ordering but are not assumed to be the same physical clock. Planned inspection provenance and coarsening-at-random assumptions were not established across all sources; cross-source absolute-L80 comparability therefore remained blocked. <!-- EVIDENCE:C05 -->

**Table 1. Source-specific capacity and observation constructs.** Counts are physical cells at inventory and cells entering the frozen at-risk model-development or holdout flow. “NMC” follows the frozen source-family classification; it is not a new chemistry assay.

| Source family | Chemistry class | Physical cells | At risk | Event / right-censor | Capacity measurement | Prefix / endpoint coordinate | Inspection pattern | Evidence role |
|---|---|---:|---:|---:|---|---|---|---|
| Farasis | NMC | 123 | 117 | 58 / 59 | Grouped C/3 RPT capacity | Grouped RPT ordinal after fifth unique RPT | Sparse, cell-type-dependent RPT | Development; not physical-cycle L80 |
| MATR A123 | LFP | 135 | 134 | 83 / 51 | BEEP summary discharge capacity per recorded cycle | One-based concatenated summary-record position | Dense observation order; planned schedule unresolved | Development; one source-specific construct |
| Michigan | NMC | 40 | 40 | 40 / 0 | BatteryLife standardized discharge capacity | Published post-cleaning cycle coordinate | Dense processed order; planned schedule unresolved | Development; zero censoring |
| ISU | NMC | 251 | 189 | 174 / 15 | Raw sparse RPT C/5 discharge capacity | RPT timestamp mapped to raw cycling position | Sparse RPT; 181/189 delayed entries | Development; wide inspection intervals |
| RWTH | NMC | 48 | 48 | 48 / 0 | Valid CU/CUv2 2-A capacity-check session | Valid capacity-check ordinal | Session ordinal; 128 later records invalid under frozen rules | Process-sealed internal holdout |

The four development families supplied 480 at-risk feature rows and 25,943 identifiable training pairs: 3,329 Farasis, 7,024 MATR, 777 Michigan, and 14,813 ISU. Family-equal pair weights prevented the largest source from dominating the logistic objective. This weighting changes contribution to fitting; it does not make the measurement constructs physically interchangeable. <!-- EVIDENCE:C06 -->

![Figure 1. From heterogeneous test campaigns to committed, identifiable pair scores. Performance is computed only after support, issuance, and interval-order identifiability are resolved.](a74r2_assets/fig1_data_flow.png)

### 2.3 Observation-defined event, censoring, and pair identifiability

For cell (i), an observed threshold crossing was represented by an interval ((L_i,R_i]), meaning that the cell was above threshold at (L_i) and observed at or below threshold by (R_i). A right-censored cell was represented by (T_i>C_i). Threshold reference and entry rules were frozen source by source; they were not harmonized into a post-result absolute-L80 coordinate.

The ordered-pair target was

\[
y_{ij}=\mathbf{1}(T_i>T_j),
\]

where (y_{ij}=1) means the first cell crosses later than the second. A pair label was created only when the bounds forced one order. For two interval events, (R_i\le L_j) identified cell (i) as earlier and (R_j\le L_i) identified it as later. For event versus censoring, an event with (R_i\le C_j) was earlier than the censored cell; the symmetric rule applied when the second cell had the event. Overlapping intervals and censor-versus-censor pairs were unidentifiable. They were retained in flow accounting but not assigned midpoint or imputed labels. <!-- EVIDENCE:C07 -->

### 2.4 Outcome-free prefix representation

Each at-risk cell contributed the first five valid normalized capacity checks. The within-cell reference was the median of those first five valid checks, with the Farasis variant explicitly using the first five grouped RPT observations. The nine frozen features were normalized capacity at positions 1--5, the position-1-to-position-5 difference, the corresponding slope, the interquartile range, and the valid-observation count. The feature vector contained no event time, censoring indicator, follow-up length, recovery status, final lifetime, or target truth. <!-- EVIDENCE:C08 -->

For an ordered pair, the logistic model received the standardized difference between the first and second cell feature vectors. With coefficient vector \(\beta\), its output was

\[
p_{ij}=\operatorname{sigmoid}\{(z_i-z_j)^\mathsf{T}\beta\}=P(T_i>T_j\mid z_i,z_j).
\]

The A67 model used nine features, zero intercept, (C=0.001), and family-equal pair weights. Its digest and coefficients were sealed before any RWTH member listing, numeric payload, endpoint, or truth access.

### 2.5 Models and fair comparators

The **primary / pooled-logistic score** was the A67 family-equal logistic probability. The primary and pooled-logistic probabilities were identical by construction. “Primary” denotes the procedure that combines this score with the issuance rule; it does not denote a second predictive model.

The **direct position-5 comparator** ranked cells using normalized capacity at the fifth valid observation and converted the difference to a probability using a training-derived scale. It is a fair baseline because it uses the same prefix horizon, the same pair truth, and the same accepted pair identities. Its strong performance is part of the scientific result and is not treated as an inconvenience.

The **random-forest comparator** used the same nine feature differences and family-equal pair construction. It contained 500 trees, maximum depth 4, square-root feature subsampling, minimum leaf size 5, and seed 20260828. The forest was frozen with A67 before RWTH truth.

Literature methods were classified as executed, not executable under the available fields, or not executed under the same estimand. Delta-Q(V), BatteryLife/CyclePatch, and BatLiNet were not declared inferior because a fair same-input reproduction was unavailable. The present direct and random-forest comparisons are the only head-to-head baselines in the main efficacy tables. <!-- EVIDENCE:C09 -->

### 2.6 Issuance and rejection

A pair was issued when the frozen score satisfied

\[
|p_{ij}-0.5|\ge m
\]

and the source-level issuance conditions were satisfied; otherwise it was rejected. The retained development margin was (m=0.10). A66 selected this value after development OOF results were observed, so it is result-informed rather than prospective. A74 consequently reported the complete fixed grid (m\in\{0.00,0.05,0.10,0.15,0.20,0.25,0.30,0.40\}), all sources, and every predeclared difficulty stratum. Margin sensitivity was descriptive post-result attribution and was not used to redefine the primary metric or select a more favorable source. <!-- EVIDENCE:C10 -->

Outcome identifiability and issuance were separate. A pair could be committed and accepted by the score yet remain unscorable because its later event intervals overlapped. Conversely, an identifiable pair could be rejected because the score was too close to 0.5 or because the source gate did not issue. This separation prevents accuracy from being inflated by silently removing only inconvenient labels.

### 2.7 Prediction-before-truth commitments

The holdout sequence was `fit and freeze → compute target-prefix scores → commit predictions → open permitted later records → construct truth → score`. For RWTH, A67 sealed the model without RWTH access. A71R3 committed 1,128 pair predictions for 48 cells at `2026-08-28T02:39:36.645385Z`; permitted truth access began at `2026-08-28T02:53:17.750981Z`. A72R2 performed no development training or model reselection. A separate read-only validator recomputed denominators and metrics from the sealed payload. This is internal procedural sealing, not third-party blinding. <!-- EVIDENCE:C11 -->

Tongji followed the same prediction-before-truth principle for an earlier A63 model generation, but A64 failed the frozen gate. The later A67/RWTH sequence cannot be used to rescore or rehabilitate Tongji. The two sequences demonstrate the consequence of commitment—both favorable and unfavorable outcomes remain binding—not comparative efficacy between identical models.

### 2.8 Metrics and uncertainty

All model comparisons used identical issued, truth-identifiable pair rows. Accuracy measured correct direction at probability 0.5; AUC measured ranking of the binary ordered-pair label; log loss and Brier score evaluated probability quality. Coverage was the number of issued pairs divided by all truth-identifiable committed pairs. Metrics were reported per source before any cross-source interpretation.

Pair rows share physical cells and are not independent sampling units. A73 therefore resampled the 48 RWTH physical cells 5,000 times and reweighted fixed pair predictions by cell multiplicities. These percentile intervals are conditional fixed-prediction physical-cell bootstrap intervals: they include neither model refitting nor source/campaign sampling uncertainty. They are not algorithm-level confidence intervals or evidence of external generalization. <!-- EVIDENCE:C12 -->

## 3. Results

### 3.1 Eligibility, issuance, and identifiability

All 48 RWTH cells were at risk under the frozen endpoint rule, all 48 had interval events, and none was right-censored. Five prefix sessions per cell generated 1,128 committed unordered pairs. At margin 0.10, 818 pairs were issued and 310 rejected. Of the issued pairs, 603 were truth-identifiable and 215 were unidentifiable because their later bounds did not force an order. Across all committed pairs, 749 were identifiable and 379 unidentifiable. Performance results below therefore refer to the 603 pairs satisfying both issuance and identifiability, not to all possible RWTH pairs. <!-- EVIDENCE:C13 -->

The 603 scored pairs corresponded to 73.7% of issued pairs and 80.5% of all truth-identifiable pairs. No artificial label was generated for the 215 issued but overlapping pairs. This denominator precedes every performance comparison.

### 3.2 Core result: source-dependent reversal

At margin 0.10, the incremental behavior of the pooled score relative to direct position-5 differed sharply by source (Table 2; Figure 2). On Farasis, direct position-5 was better in accuracy by 0.0571 and in AUC by 0.1672. It also had lower log loss (0.3811 versus 0.9788) and Brier score (0.1189 versus 0.2033). On MATR, the direction reversed: the pooled score was higher in accuracy by 0.7871 and AUC by 0.8723, with lower log loss (0.0985 versus 0.7092) and Brier score (0.0210 versus 0.2580). On ISU, point differences were small: accuracy differed by 0.0020 and AUC by 0.0073 in favor of the pooled score, whereas direct position-5 had slightly lower log loss and Brier score. Michigan produced no issued pairs. <!-- EVIDENCE:C14 -->

**Table 2. Same-pair source attribution at margin 0.10.** Margin 0.10 was selected after development results were observed. `NA` means no pair was issued; it is not a zero score.

| Source | Issued / identifiable | Primary accuracy | Direct accuracy | Δ accuracy | Primary AUC | Direct AUC | Δ AUC | Issuance interpretation |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Farasis | 2,418 / 3,329 | 0.7833 | 0.8404 | -0.0571 | 0.7421 | 0.9092 | -0.1672 | Direct better |
| MATR | 5,387 / 7,024 | 0.9844 | 0.1973 | +0.7871 | 0.9960 | 0.1237 | +0.8723 | Pooled score better |
| Michigan | 0 / 777 | NA | NA | NA | NA | NA | NA | Reject at 0.10 |
| ISU | 6,397 / 14,813 | 0.8493 | 0.8473 | +0.0020 | 0.8964 | 0.8891 | +0.0073 | Near tie |
| RWTH | 603 / 749 | 0.9536 | 0.9536 | 0.0000 | 0.9872 | 0.9849 | +0.0023 | No clear general value-add |

![Figure 2. Source-specific differences between the primary/pooled score and direct position-5 on the same issued pairs. Positive accuracy/AUC differences favor primary; positive log-loss/Brier differences favor direct. Michigan was rejected rather than scored.](a74r2_assets/fig2_source_reversal.png)

The main empirical finding is therefore not a pooled winner. The same score added strong source-specific information on MATR, lost to the direct check on Farasis, was nearly tied on ISU, and could not be issued on Michigan at the retained margin. RWTH was predictable but offered no accuracy gain over the direct check. Averaging these regimes would conceal the engineering release risk.

### 3.3 RWTH same-pair holdout score

On the 603 RWTH pairs, the primary/pooled logistic and direct position-5 both reached 0.9536 accuracy (Table 3). Primary AUC was 0.9872, only 0.0023 above direct position-5 at 0.9849. Probability metrics favored direct position-5: primary log loss was 0.2173 versus 0.2052, and primary Brier score was 0.0588 versus 0.0565. The random forest reached 0.9519 accuracy, 0.9798 AUC, 0.2717 log loss, and 0.0687 Brier score. <!-- EVIDENCE:C15 -->

**Table 3. RWTH process-sealed internal holdout metrics on identical issued, truth-identifiable pairs.** Boldface is intentionally omitted; the table is not a winner declaration.

| Model | Accuracy | AUC | Log loss | Brier score | n |
|---|---:|---:|---:|---:|---:|
| Primary / pooled logistic | 0.9536 | 0.9872 | 0.2173 | 0.0588 | 603 |
| Direct position-5 | 0.9536 | 0.9849 | 0.2052 | 0.0565 | 603 |
| Random forest | 0.9519 | 0.9798 | 0.2717 | 0.0687 | 603 |

A73's conditional cell bootstrap placed the paired primary-minus-direct AUC difference between -0.0012 and 0.0105 at the 2.5th and 97.5th percentiles; the corresponding primary-minus-random-forest interval was -0.0040 to 0.0299. These intervals crossed zero. They do not incorporate retraining or model-selection uncertainty and are reported only as supplementary stability diagnostics. <!-- EVIDENCE:C16 -->

The A74 machine-readable conclusion was `no_clear_general_holdout_value_add_over_direct_pos5`. This conclusion is stronger than saying that the holdout was unpredictable—the task was highly predictable—but narrower than claiming that no trajectory model could ever help. It states that this frozen predictor and benchmark did not establish a general incremental advantage over the fair direct baseline.

### 3.4 Margin and pair-difficulty sensitivity

All eight predeclared A74 margins are shown in Figure 3 and Supplementary Table S1. At margin 0.00, all 749 truth-identifiable RWTH pairs were issued and primary accuracy was 0.8999 (direct 0.9039). Raising the margin monotonically reduced coverage while selecting easier pairs. At 0.10, coverage was 0.8051 and both models reached 0.9536 accuracy. At 0.30, coverage was 0.4980 and both models reached 1.000 accuracy; at 0.40, coverage fell to 0.3632 while both remained perfect on the selected pairs. The increase in accuracy therefore reflected selection of easier pairs and was not model-specific. <!-- EVIDENCE:C17 -->

![Figure 3. RWTH coverage and same-pair probability metrics over all eight margins. The dashed line marks margin 0.10, selected after development results were observed.](a74r2_assets/fig3_rwth_margin_sensitivity.png)

Difficulty stratification did not reveal a hidden general advantage. In the low-confidence `[0.00,0.05)` stratum (72 pairs), direct position-5 exceeded primary by 0.0417 accuracy and 0.0518 AUC. In `[0.05,0.10)` (74 pairs), accuracy tied and direct AUC was higher by 0.0156. In `[0.10,0.20)` (139 pairs), accuracy tied while primary AUC was higher by 0.0381. The `[0.20,0.30)` and `[0.30,0.50]` strata also tied in accuracy, with small or zero AUC differences. <!-- EVIDENCE:C18 -->

Truth-ordinal separation showed 385 zero-gap pairs, for which accuracy tied and primary AUC exceeded direct by 0.0038; all 188 one-gap and 30 two-to-three-gap pairs were perfect ties. No pair had a separation of at least four under the frozen bin. All 603 RWTH event intervals had width one, so the width-2--3 and width-at-least-4 strata were empty. Empty and degenerate rows were retained in Supplementary Table S2. Across every predeclared RWTH stratum with at least 25 pairs, none showed simultaneous primary accuracy and AUC gains. <!-- EVIDENCE:C19 -->

### 3.5 Two committed holdout outcomes

The earlier Tongji sequence demonstrates why pre-truth commitment matters when results are unfavorable. A63 committed predictions before truth. A64 then observed 78 at-risk cells (63 threshold crossings and 15 right-censored), 2,156 truth-identifiable pairs, and 533 issued identifiable pairs. Selective accuracy was 0.1182, AUC 0.1106, and log loss 8.4069; rejection worsened rather than improved risk. Code review did not identify a label-orientation sign error. Tongji was consequently recorded as a consumed failed process-sealed internal holdout and was never reopened, sign-flipped, or converted to training data. <!-- EVIDENCE:C20 -->

RWTH followed the later A67/A71R3/A72R2 sequence and passed the frozen task gate. It showed that pair ordering was feasible under the RWTH capacity-check process, but A74 showed no clear general model value beyond direct position-5. Tongji and RWTH used different frozen model generations and cannot be interpreted as a head-to-head improvement. Chemistry mixture remains unresolved for Tongji. Endpoint/observation-process mismatch and unsupported prefix transfer are plausible mechanisms, but the available aggregate evidence does not establish a causal explanation. <!-- EVIDENCE:C21 -->

![Figure 4. Two prediction-before-truth sequences. Tongji failed and was consumed; RWTH passed the task gate but did not establish clear model value-add. The sequences used different frozen model generations.](a74r2_assets/fig4_sealed_holdout_chronology.png)

## 4. Discussion

### 4.1 What transferred—and what did not

RWTH establishes that the *ranking task* can be predictable from five early capacity checks under one previously unopened, process-sealed source. It does not establish consistent incremental value of the nine-feature score. Accuracy was identical to direct position-5, the AUC difference was small, probability metrics were worse, and the conditional AUC interval crossed zero. The distinction between task feasibility and model value is essential. A model can achieve a high score because the target is easy under the accepted subset, while adding little beyond a direct measurement.

The development results reinforce that conclusion rather than weaken it. MATR demonstrates that trajectory information can be decisive in one source; Farasis demonstrates that the same learned direction can be less reliable than a direct check; ISU shows near equivalence; Michigan shows a source for which the procedure should not issue at the selected margin. The useful scientific result is the reversal itself. It identifies source-family evaluation as a necessary part of battery-model release testing.

### 4.2 Implications for energy-storage testing and evaluation

A source family is more than a dataset name. It combines cell chemistry, test protocol, temperature and rate regime, capacity-measurement class, reference definition, inspection cadence, censoring, and data processing. A predictor trained on one combination may encode a relationship that reverses under another. In an energy-storage test laboratory, such a reversal can be more consequential than a modest change in pooled AUC because it affects which specimens or protocols continue consuming test resources.

The framework therefore treats issuance as test-quality control. The identifiability gate asks whether later evidence actually orders the pair. The support and confidence gate asks whether the early score is sufficiently removed from ambiguity and allowed for the source. The commitment gate asks whether the prediction existed before target truth. A pair is issued only when all three questions are answered. This prevents overlap, unsupported transfer, or post-result reselection from being hidden as ordinary prediction error.

The margin curve further illustrates the operational choice. Increasing the margin can make the issued set more accurate by rejecting harder pairs, but it also reduces coverage. At RWTH, both primary and direct position-5 followed the same accuracy–coverage pattern. Rejection is therefore a procedure-level property in this experiment, not evidence that the learned score itself is better. A deployment policy would require explicit costs for false issuance and refusal; the present study reports the empirical trade-off without inventing a field cost matrix.

### 4.3 Relationship to prior work

The present task differs from point lifetime prediction and does not claim superiority to Delta-Q(V), BatteryLife/CyclePatch, BatLiNet, retrieval, conformal, meta-learning, foundation-model, or discovery-learning systems. Severson's early-cycle representation used voltage-curve differences and a point cycle-life target [@Severson2019DataDriven]. BatteryLife integrated 16 datasets and reported broad benchmarking under its processing conventions [@Tan2025BatteryLife]. BatLiNet addressed cross-condition prediction with inter-cell deep learning [@Zhang2025BatLiNet]. Zou et al. reported targeted XJTU external confirmation after compatibility screening [@Zou2026Retrieval], and Liu et al. evaluated conformal intervals within the Severson/MATR family [@Liu2026BatteryConformal]. Recent meta-learning and foundation-model studies considered unseen-condition adaptation and target-prefix exposure [@Zhang2026MetaLearning; @Zhang2026FoundationCrossDataset], while Discovery Learning used 123 industrial pouch cells and active experimental design [@Zhang2026DiscoveryLearning].

LifeTwin's contribution is complementary: interval-derived pair truth, explicit source-family isolation, same-pair direct comparison, rejection, and prediction-before-truth commitments. Those choices expose whether a result is identifiable and when a prediction was fixed. A fair accuracy comparison with richer literature systems would require the same raw fields, endpoint, target exposure, split, and budget. Because those conditions were not met, this manuscript labels such methods “not executed under the same estimand” instead of ranking them.

### 4.4 Why this is not a model-superiority study

Four results rule out a model-superiority interpretation. First, the primary probability equals the pooled-logistic probability; only the issuance procedure differs. Second, direct position-5 is competitive and sometimes clearly better. Third, RWTH log loss and Brier score favor the direct comparator. Fourth, the random forest is only one same-input nonlinear baseline and cannot stand in for all nonlinear or deep methods. The manuscript's central claim is therefore about source-dependent transfer and evidence-controlled issuance, not a universal algorithm winner.

This framing is positive in an engineering sense. It provides a reproducible release test that can detect a harmful source reversal before a ranking is signed. It also preserves a successful task result—603 accurately ordered RWTH pairs—without converting that success into an unsupported model claim. The method's value is the disciplined decision boundary: issue when source, outcome, and chronology support the decision; otherwise reject.

### 4.5 Limitations

Several limitations define the reach of the conclusions. Only one process-sealed internal holdout passed the task gate, and no external or institutionally blinded validation was performed. Tongji and RWTH used different model generations. Margin 0.10 was selected after development results were seen, and A74 itself was post-result attribution. The source clocks remain non-interchangeable; RWTH is a valid capacity-check ordinal, Farasis is an RPT ordinal, and the result is not physical-cycle L80 prediction. Inspection scheduling and coarsening-at-random assumptions were not established across sources.

Pair rows share cells, so their nominal count overstates independent sampling information. A73 partly addressed this by resampling physical cells, but it conditioned on fixed predictions and one source. Campaign, protocol, and batch group fields were not consistently available for a stronger group-aware analysis. RWTH contained no right-censored endpoint cells, limiting evidence about censoring behavior on that holdout. All RWTH event intervals had width one, making width sensitivity degenerate. Chemistry-specific causal attribution was unavailable, especially for the mixed Tongji aggregate. Finally, the evidence comes from cell ageing tests rather than online stationary-storage operation.

### 4.6 Prospective evaluation route

Future work should retain the current evidence roles. Any new family intended as a holdout must receive that role before byte access. Feature, family-weight, and interval-rule ablations must be frozen before refitting. If campaign or protocol identifiers can be recovered without outcome leakage, group-aware evaluation should replace cell-only internal splitting. Field-compatible Delta-Q(V), survival/AFT, BatteryLife/CyclePatch, and BatLiNet comparators should be executed only where the same prefix and endpoint can be constructed; otherwise the missing-field boundary should be reported. None of these future steps is assumed to produce a favorable result.

## 5. Conclusions

A single frozen early-life ranking score did not transfer consistently across battery source families. MATR strongly favored the pooled trajectory score, Farasis favored the direct fifth capacity check, ISU was nearly tied, and Michigan was rejected. RWTH was highly predictable, but primary accuracy tied direct position-5, its AUC advantage was only 0.0023, and its log loss and Brier score were worse. The frozen machine conclusion was `no_clear_general_holdout_value_add_over_direct_pos5`.

The defensible contribution is an engineering evaluation framework in which three gates determine issuance: the later pair order must be identifiable, the early score must pass source support and rejection rules, and predictions must be committed before truth. Tongji demonstrates that a failed committed holdout remains failed; RWTH demonstrates that a passed task gate need not imply model superiority. For heterogeneous battery ageing tests, the central deployment question is not which single score wins after pooling, but whether the source, outcome, and pre-truth evidence justify issuing the ranking at all.

## Data availability

The study uses public battery sources subject to their original terms and locally governed custody records. Restricted or custody-only archives are not redistributed. FastCharge/MATR and ISU were also used in historical V1 development, but historical complete-case outputs are not current evidence. The current A67 pairwise model uses Farasis, MATR, Michigan, and ISU as development families. Tongji and RWTH were holdouts and were never used for their corresponding model training. Data access, representation, licence, and redistribution boundaries are listed source by source in the supplementary material and the machine-readable D-drive usage boundary. <!-- EVIDENCE:C22 -->

## Code availability and reproducibility

The evidence-bearing runs are A64, A65, A66, A67, A71R3, A72R2, A73, and A74. Frozen payloads, protocols, hashes, semantic validators, and failure records are retained separately. The same-pair source/margin/difficulty tables and Figures 1--4 are generated directly from the immutable A74 result. Hashes prove byte identity, not scientific validity. A clean-extract replay and public-release closure are required before submission; no repository, archive, or DOI has been published by this drafting step. <!-- EVIDENCE:C23 -->

## Author contributions

To be completed from the verified author list before submission using the CRediT taxonomy. No contribution role will be inferred from repository activity alone.

## Funding

To be completed from verified institutional or project records. No unverified sponsor statement is included.

## Declaration of competing interest

To be completed and signed by all authors before submission.

## Declaration of generative AI and AI-assisted technologies

Generative AI tools assisted with code generation, evidence indexing, and language drafting under human direction. All quantitative statements are bound to frozen machine-readable results and require author verification. The final disclosure will be aligned with the live *Journal of Energy Storage* policy on the submission date.

## Supplementary material

The accompanying file `LIFETWIN_JES_SUPPLEMENT_A74R2_20260828.md` contains source flows, endpoint rules, complete margin and difficulty-stratum records, uncertainty boundaries, the Tongji/RWTH chronology, competitor execution boundaries, and claim-to-evidence provenance. Machine-readable Tables S1 and S2 are supplied in `a74r2_assets/`.

## References

References are resolved from `research/early_cycle_shift/literature/references.bib` during the release render. An unresolved citation key is a release failure.
