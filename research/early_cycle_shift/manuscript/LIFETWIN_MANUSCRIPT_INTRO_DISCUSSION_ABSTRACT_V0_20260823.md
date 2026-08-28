# Week 18 manuscript component: Abstract, Introduction, Discussion, and Conclusions

**Version:** V0  
**Date:** 23 August 2026  
**Companion Methods/Results:** `LIFETWIN_MANUSCRIPT_METHODS_RESULTS_V0_20260823.md`  
**Evidence role:** development-only failure-mode and benchmark study

## Candidate titles

**Preferred title**

When Selective Battery Lifetime Prediction Fails under Complete Dataset Shift: A Leakage-Controlled and Auditable Development Benchmark

**Alternative A — more diagnostic**

Risk-Score Saturation and Interval Under-Coverage in Cross-Dataset Early Battery Lifetime Prediction

**Alternative B — more benchmark-oriented**

An Auditable Benchmark for Selective Early-Cycle Battery Lifetime Prediction under Complete Source-Family Shift

## Highlights

- Complete-family shift made all 20 joint-risk rankings non-identifiable.
- Joint abstention was worse than uncertainty alone at 100 cycles.
- Nominal 90% intervals covered only 62.8% and 52.6% of held-out cells.
- Constant scores produced Jaccard 1 through deterministic tie-breaking.
- Hash-linked failures preserved an untouched candidate holdout.

## Abstract

Early-cycle battery lifetime models are commonly evaluated within a dataset, whereas deployment can replace the complete laboratory, protocol, chemistry, and measurement distribution. We developed a leakage-controlled, leave-one-source-family-out benchmark to test point prediction, prediction intervals, and abstention under this stronger shift. Two public source families contributed 383 eligible cells at 50 cycles and 377 at 100 cycles; 286 cells had observed post-landmark 80%-capacity lifetimes at both landmarks. Seven predeclared classical and survival models were compared, and an abstention score combined neighbour-label ambiguity, source-domain distance, and predictive uncertainty. Under complete family shift, the joint score was constant in all 20 landmark–family–seed units, making its association with error non-identifiable. At 100 cycles, joint scoring was worse than uncertainty alone by 0.0283 AURC and 0.0458 risk at 80% selective coverage; the latter paired 95% bootstrap interval was [0.0107, 0.0850]. Source-calibrated nominal 90% intervals achieved only 62.8% and 52.6% campaign-macro empirical coverage at 50 and 100 cycles. Small frozen prefix perturbations changed average metrics little, but a post-result audit showed that perfect accepted-set Jaccard similarity arose from constant scores and deterministic tie-breaking, not informative stability. The untouched candidate holdout was therefore preserved. These development results do not validate a superior predictor; they expose score saturation, threshold degeneration, interval miscalibration, and misleading stability as auditable failure modes that prospective cross-dataset battery benchmarks should test before confirmation.

## Keywords

Battery lifetime; early-cycle prediction; dataset shift; selective regression; abstention; uncertainty calibration; reproducibility

## 1. Introduction

Accurate battery lifetime information is valuable for cell design, fast qualification, warranty planning, second-life decisions, and energy-storage asset management. Yet a definitive end-of-life label may require hundreds or thousands of cycles. This delay motivates early-cycle prediction: using a short prefix of degradation measurements to estimate when capacity will cross a specified threshold. The landmark study by Severson et al. showed that features derived from early discharge curves could predict cycle life within a carefully defined LFP fast-charge campaign [@Severson2019DataDriven]. Subsequent work compared statistical and machine-learning representations [@Attia2021Statistical], extended prediction across varying usage conditions [@Li2024VaryingUsage], and assembled multi-dataset platforms and benchmarks [@Zhang2024BatteryML; @Tan2025BatteryLife]. Inter-cell deep learning and meta-learning have further targeted heterogeneous ageing conditions and transfer to unseen operating regimes [@Zhang2025BatLiNet; @Zhang2026MetaLearning].

These advances do not remove a fundamental evaluation problem. A model can perform well after cells from the same source have been randomly divided into training and test sets while failing when the entire target source is unseen. Dataset identity can encode chemistry, cell design, laboratory procedure, cycling protocol, measurement cadence, preprocessing, and label construction simultaneously. Random cell splits preserve much of this context on both sides of the split. Even “unseen condition” experiments can retain a common source pipeline or use labelled target cells for adaptation. A complete dataset or source-family holdout asks a harsher and operationally distinct question: can a pipeline trained and calibrated elsewhere remain useful when none of the target family's labelled cells were available during development?

Cross-dataset battery lifetime prediction is already an active research area. BatteryLife consolidated multiple sources and evaluated a broad model inventory, while its main large-domain benchmark used physical-cell splits within constructed domains rather than making every original source a complete zero-label holdout [@Tan2025BatteryLife]. BatLiNet learned across cells and reported transfer with small numbers of labelled target-chemistry cells [@Zhang2025BatLiNet]. More recent studies have examined foundation-model zero-shot and prefix-adapted transfer, discovery learning, Bayesian partial pooling, and retrieval of similar early degradation trajectories [@Zhang2026FoundationCrossDataset; @Zhang2026DiscoveryLearning; @Zhang2026PrefixPooling; @Zou2026Retrieval]. The present study therefore does not claim to introduce cross-dataset prediction, early-prefix retrieval, or multi-source battery learning. Its focus is whether a prediction pipeline can recognize when its own cross-dataset output should not be used.

This recognition problem belongs to selective prediction or learning with a reject option. Rather than issuing every prediction, a selective regressor associates each case with a risk or confidence score and accepts only a subset. Performance is then evaluated as a function of selective coverage: the fraction of cases that receive predictions [@ElYaniv2010Foundations; @Geifman2019SelectiveNet; @Hendrickx2024RejectSurvey]. A useful score should rank cases so that accepting lower-scored cases reduces their observed error. The area under the risk–coverage curve (AURC) summarizes this ordering over all accepted fractions [@Zhou2025PopulationAURC]. Related regression work has used predictive uncertainty, local conditional variance, or statistically tested rejection [@Zaoui2020RegressionReject; @Noskov2024SelectiveNonparametric]. In time-series forecasting, ambiguity and novelty rejection have also been combined [@Feng2025ReliableTimeSeries]. Battery studies have used confidence or uncertainty to retain lower-error predictions under protocol shift [@Jones2022Impedance]. Consequently, neither abstention nor the broad combination of ambiguity and domain novelty is itself a novel algorithmic idea.

The battery setting nevertheless creates a specific ambiguity that deserves direct testing. Two cells may have similar early-cycle features but different observed lifetimes. The dispersion of source-cell lifetimes near a target prefix can be interpreted as **prefix-label ambiguity**: the source evidence does not map that local early representation to a narrow lifetime distribution. Retrieval-based lifetime prediction already uses similar histories and their future trajectories [@Zou2026Retrieval]. The unresolved question is whether neighbour-label dispersion provides an identifiable and useful risk ordering under a complete source-family shift, particularly beyond ordinary predictive uncertainty and source-domain distance.

Prediction intervals pose a parallel challenge. Conformal methods can provide finite-sample marginal coverage under exchangeability, and weighted extensions address particular covariate-shift settings under additional assumptions [@Romano2019CQR; @Tibshirani2019CovariateShift; @Barber2023BeyondExchangeability]. These guarantees do not automatically transfer to an arbitrary unseen battery dataset whose chemistry, protocols, label process, and conditional outcome distribution all differ. Battery lifetime work has begun combining machine-learning predictions with conformal uncertainty quantification [@Liu2026BatteryConformal], but empirical cross-source coverage and the assumptions behind any formal statement still need to be reported separately.

Evaluation is further complicated by censoring and leakage. A cell that has not reached 80% capacity by the end of recorded follow-up has an unknown event time, not a known long lifetime. Extrapolating such trajectories to manufacture labels can bias both prediction and selection metrics. Similarly, using post-landmark measurements, precomputed full-trajectory normalization, duplicated physical cells, or source-family information during target calibration can make a cross-dataset result appear stronger than it is. Recent analyses have emphasized that some battery failure modes may lack sufficiently informative early electrochemical signals, so non-identifiability is a scientifically meaningful outcome rather than a software defect [@Attia2026Limits].

We therefore designed an evidence-first development benchmark with four aims. First, we enforced physical-cell identity, exact early-prefix grids, source-specific observed \(L_{80}\) rules, right-censoring, source-family holdout, future-information isolation, and hash-linked releases. Second, we compared seven predeclared classical and survival candidates under leave-one-source-family-out development and evaluated point risk, selective risk, and source-calibrated interval coverage. Third, we tested whether a joint score based on prefix-label ambiguity, domain distance, and predictive uncertainty remained identifiable and improved risk over single components and random rejection. Fourth, we retained failed attempts and protocol amendments so that a negative result could be distinguished from a post-hoc change in model, threshold, or cohort.

The study produced a negative but actionable result. Under the two-family development design, the joint score saturated in every primary unit; transferred thresholds often accepted everyone or no one; nominal 90% intervals substantially under-covered; and perfect accepted-set stability under perturbation was a deterministic tie artefact. We stopped before consuming an untouched candidate holdout. The contribution is therefore not a new high-accuracy lifetime model. It is an auditable characterization of how selective early-cycle lifetime prediction can fail under complete dataset shift, together with concrete identifiability and calibration gates for a stronger prospective benchmark.

## 4. Discussion

### 4.1 Principal findings

This study asked whether an early-cycle lifetime pipeline could both predict and abstain when the target source family was completely unseen. The answer for the frozen two-family development configuration was negative. The selected point models retained substantial cross-family error. More importantly, the proposed joint risk score did not merely correlate weakly with error; it had no within-unit variation in all 20 primary units. H1 was therefore not estimable. At 50 cycles, four non-random rankings were identical. At 100 cycles, uncertainty alone outperformed the selected joint score, including a positive joint-minus-uncertainty risk difference at 80% selective coverage whose paired interval excluded zero. Source-derived thresholds produced zero, near-zero, or complete target coverage, and source-calibrated prediction intervals under-covered the held-out family.

The small-perturbation analysis did not reverse this conclusion. Mean errors and AURC changed little within the frozen perturbation range, but baseline errors and interval miscalibration remained. The post-result decision audit showed why apparently perfect stability was not reassuring: all risk scores were tied, so the same identity hash selected the same cells. Together, these results distinguish three properties that are often conflated: numerical sensitivity of predictions, identifiability of risk ranking, and correctness of accepted predictions.

### 4.2 Why the joint risk score saturated

The most plausible explanation is support collapse under an unusually severe and data-poor shift. Each development fold trained on one source family and evaluated on the other. The source-standardized feature representation therefore had no opportunity to learn how within-family structure relates across multiple laboratories or chemistries. Target cells could occupy a region uniformly distant from the source reference distribution. Empirical source percentiles then saturate at their extremes, and a source-only support rule can mark nearly every target cell the same way.

The ambiguity component was particularly vulnerable. It used observed lifetimes from neighbouring source cells. When the entire target family lay beyond the source support boundary, ambiguity was deliberately treated as non-identifiable rather than extrapolated. This fail-closed choice was scientifically preferable to inventing a precise local lifetime dispersion, but it left little or no target variation. The domain component likewise became nearly constant under a uniform family-level displacement. A weighted sum of saturated components remains saturated.

At 100 cycles, the selected joint weights were 0.5 for ambiguity, 0.5 for domain distance, and 0 for predictive uncertainty. This choice minimized the development configuration objective over the frozen 90-candidate grid; it was not a theory-driven assertion that uncertainty was irrelevant. The later H2 comparison showed that uncertainty-only ranking was better. Because the same development folds were used for configuration selection and descriptive evaluation, this discrepancy also warns against treating a two-family selection optimum as stable. With only two families, there is no independent development family on which to assess whether a selected combination transfers.

The correct response is not to redefine the score after observing its failure. A new score, representation, or support rule would be result-driven and must enter a new prospective protocol. That protocol should require at least three development families so that model and score choices can be tested across more than a single source-to-target relationship before any untouched holdout is opened.

### 4.3 A longer prefix did not guarantee better transfer

The 100-cycle landmark contained more within-cell history than the 50-cycle landmark, yet its selected model had higher campaign-macro MALE and lower empirical interval coverage. This does not show that additional cycles are generally harmful. Different model classes were selected at the two landmarks, the feature distributions changed, and the family shift was confounded with chemistry and laboratory. More history can improve within-source signal while also sharpening source-specific patterns that do not transfer.

This finding cautions against describing prefix length as a simple accuracy dial. Under dataset shift, a longer prefix is valuable only if the representation extracts degradation information that is comparable across sources. The next protocol will treat 100 cycles as primary because it offers a richer opportunity for battery-specific curve features such as \(\Delta Q(V)\), while retaining 50 cycles as a predeclared secondary analysis. That prospective decision does not rewrite the present p50/p100 results.

### 4.4 Interval width did not protect cross-family coverage

Nominal 90% source-calibrated intervals achieved only 62.8% and 52.6% campaign-macro empirical coverage. The large family asymmetry at 50 cycles—approximately 94.0% for MATR and 31.5% for ISU-ILCC—shows that an average interval radius fitted on one source did not transport consistently to the other. Wide intervals were not enough when the residual distribution changed.

This is consistent with the limits of ordinary conformal calibration under non-exchangeability. A held-out family can differ not only in the marginal feature distribution but also in \(P(L_{80}\mid X)\), measurement noise, reference-capacity definition, and censoring process. Covariate-shift weighting cannot be invoked without assessing its assumptions and estimating density ratios reliably [@Tibshirani2019CovariateShift]. Methods designed for non-exchangeable data likewise require an explicit drift model or weighting structure [@Barber2023BeyondExchangeability]. We therefore reported empirical coverage without claiming a distribution-free guarantee.

Future evaluation should separate at least three interval questions: zero-label transport, few-shot target calibration using physically separate cells, and fully source-internal calibration. Coverage, width, and selective acceptance should be evaluated jointly, because a method can improve nominal coverage simply by making intervals operationally uninformative.

### 4.5 Right censoring remains a primary limitation

Right-censored cells were retained for the log-normal AFT candidate, but the main point and selective-risk metrics used only observed \(L_{80}\) complete cases. This rule prevented fabricated event times, yet it did not solve censoring. Complete-case evaluation can favour cells with shorter or more observable lifetimes and can change the target population when follow-up differs by source.

The poor AFT point-transfer result does not justify abandoning survival analysis. It indicates that this parametric candidate and feature set did not generalize between the two sources. A stronger prospective benchmark should promote censoring-aware evaluation rather than leaving it as a candidate-model exception. Appropriate additions include time-dependent discrimination and calibration, integrated prediction error with an explicitly justified censoring model, survival-distribution scoring, and sensitivity analyses for source-dependent follow-up. If such a design cannot be made credible, the paper must explicitly limit itself to a diagnostic benchmark among cells with observed \(L_{80}\).

### 4.6 Why Jaccard 1 did not mean stable abstention

Accepted-set Jaccard similarity and cell-level decision flips are useful because average AURC can remain similar even if a method selects different cells. In this study, however, those metrics were insufficient when interpreted alone. A constant score has no risk ordering. Once a deterministic secondary key is applied, the accepted set is reproducible by construction. Repeating the same key after perturbation yields Jaccard 1 and zero flips even if the score contains no cell-specific information.

This creates a general reporting requirement for selective prediction. Accepted-set stability must be accompanied by the number of unique scores, maximum tie fraction, actual rejection rate, and rank-correlation estimability. A method should pass these identifiability checks before its risk–coverage advantage is interpreted. Otherwise, the apparent curve may be a property of arbitrary or identity-based tie-breaking rather than the scientific score.

### 4.7 Contribution and novelty boundaries

The study does not claim the first early-cycle battery lifetime model, the first cross-dataset benchmark, the first reject option, the first neighbour-based lifetime method, the first combination of ambiguity and novelty, or the first conformal battery interval. Each has clear precedents [@Severson2019DataDriven; @Tan2025BatteryLife; @Geifman2019SelectiveNet; @Zou2026Retrieval; @Feng2025ReliableTimeSeries; @Liu2026BatteryConformal]. It also does not claim that “forecastability” is a new term; that term already has a distinct spectral-entropy meaning in time-series analysis [@Goerg2013ForeCA].

The defensible contribution is narrower and empirical. We combined source-family holdout, physical-cell and future-label leakage control, source-specific observed \(L_{80}\) qualification, explicit right censoring, component-wise selective evaluation, interval calibration diagnostics, score-identifiability checks, and immutable failure provenance. The negative evidence revealed a specific chain—support collapse, score saturation, threshold degeneration, under-coverage, and tie-driven pseudo-stability—that would be obscured by reporting only the best point model or an average perturbation delta.

This contribution should be described as a benchmark and failure-mode analysis, not as algorithmic superiority. Its value depends on whether the protocol and diagnostics are reusable across a larger number of sources.

### 4.8 Implications for battery lifetime benchmarking

Several practical lessons follow.

First, the physical cell and original source family should be the default independence units. Derived windows and reprocessed copies must inherit the same identity, and related campaigns should be held out conservatively when their lineage cannot be separated.

Second, lifetime labels should be re-derived under a declared threshold and follow-up rule. An unobserved threshold crossing should remain censored rather than being filled by a smooth curve fit solely to create a benchmark label.

Third, point prediction, interval calibration, and abstention are separate capabilities. A model with modest average error can have unusable intervals; a wide interval can still under-cover after shift; and a deterministic accepted subset can be unrelated to risk.

Fourth, source-threshold transfer and target-batch ranking answer different operational questions. A source threshold tests whether a fixed release policy transports. Target-batch ranking can enforce a desired fraction without labels but depends on the target batch and does not show that the selected fraction is safe in absolute terms. Both coverage and risk must be reported.

Fifth, identifiability gates should precede confirmatory scoring. Minimum score uniqueness, maximum tie fraction, non-degenerate acceptance, and benefit over random/no-rejection references can be checked without opening target outcomes. A pipeline that fails those gates should fall back or stop before consuming a scarce untouched holdout.

### 4.9 Limitations

The central limitation is sample diversity: only two qualified development source families were available, and each fold trained on one family. Chemistry, source, and laboratory were confounded, so the study cannot attribute failure to any one factor or claim an LFP-specific conclusion. The sample count in cells was larger than the family count, but cells within a family do not replace independent source domains.

The model inventory was also incomplete relative to the current state of the art. Deep sequence models, CyclePatch/BatteryLife, BatLiNet, \(\Delta Q(V)\), and modern domain-generalization baselines were not executable under the frozen common-feature release. Their omission was recorded before real fitting and prevents a claim that all strong contemporary approaches fail. Conversely, adding them after observing the present results would require a new protocol and new untouched data.

The primary outcome used source-specific capacity-reference rules. This preserved each dataset's defensible measured \(L_{80}\), but the physical meaning and measurement cadence were not identical. The predictor used a harmonized cycling-retention proxy rather than a common laboratory SOH measurement. These decisions improved transparency but did not eliminate measurement heterogeneity.

The main selective evaluation used complete cases. Censored cases affected only the AFT candidate and did not enter point-risk or AURC. The robustness scenarios covered small synthetic noise and missingness in already observed prefixes, not protocol changes, sensor drift, new chemistries, or real prospective deployment. The decision-stability supplement was post-result and descriptive. Finally, the candidate Tongji package was process-sealed within the project, not scored by an independent external custodian, and was not opened in this study.

### 4.10 Prospective redesign

The next protocol should include at least five independent source families: at least three for development and at least two untouched holdouts. Family roles, prior exposure, data rights, identity crosswalks, prefix eligibility, \(L_{80}\) rules, and censoring processes should be frozen before any new result. The primary landmark should be 100 cycles, with 50 cycles secondary.

The benchmark should add battery-specific representations and stronger comparators: Severson \(\Delta Q(V)\), CyclePatch/BatteryLife, BatLiNet, retrieval-based degradation priors, domain-generalization or adaptation methods with clearly separated target-label regimes, and multiple survival approaches. Zero-shot, few-shot, and target-prefix adaptation must be reported as different settings rather than pooled.

Before outcome scoring, every selective method should pass outcome-free usability gates: a minimum number of unique scores, a maximum tie proportion, an actual source-threshold acceptance interval away from zero and one, stable but non-trivial accepted sets, and a declared fallback when a gate fails. After outcome release, the method should demonstrate prespecified improvement over random rejection, no rejection, and uncertainty-only baselines without worsening the worst family.

The untouched holdouts should remain unconsumed until this expanded protocol, executable environment, baseline inventory, and reporting plan are frozen. If a new method is motivated by the present negative result, its evaluation must use new data that were not involved in diagnosing the failure.

## 5. Conclusions

A leakage-controlled two-family development benchmark showed that selective early-cycle battery lifetime prediction can fail before its average metrics reveal the problem. Under complete source-family shift, the joint ambiguity–domain–uncertainty score was constant in every primary unit, transferred thresholds degenerated, and source-calibrated nominal 90% intervals under-covered. At 100 cycles, uncertainty-only ranking outperformed the selected joint score. Small prefix perturbations produced little average change, but perfect accepted-set stability was created by constant scores and deterministic tie-breaking.

The study therefore does not validate a superior lifetime predictor. Its result is a fail-closed diagnosis: risk-score identifiability, threshold usability, censoring-aware evaluation, and cross-domain interval calibration must be demonstrated before an untouched battery dataset is used for confirmation. Preserving the candidate holdout leaves that question open for a larger, prospectively frozen benchmark.

## Plain-language take-away for the project team (not for the submitted article)

The model did not “almost succeed.” It failed at a more basic level: its risk score could not tell one target cell from another. The software still produced a deterministic accepted group because it used a fixed hash to settle ties, but that group was not chosen by scientific risk information. This is why the paper's honest contribution is the failure diagnosis and the auditable test protocol. A stronger next study needs more genuinely independent data families before trying a new method on Tongji or any other untouched set.
