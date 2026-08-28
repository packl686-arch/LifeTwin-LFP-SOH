# Supplementary Information

## When Selective Battery Lifetime Prediction Fails under Complete Dataset Shift

**Version:** V0, 23 August 2026  
**Evidence role:** Supplement to the two-source exploratory development audit  
**Scientific boundary:** No Tongji input, truth, or score was opened; this supplement adds no new model result

## S1. Purpose and interpretation

This supplement expands the executable details behind the main manuscript. It is intended to make the
negative development result inspectable rather than to increase its evidential grade. All reported model,
selective-risk, interval, and perturbation results came from two development source families. In each
leave-one-source-family-out (LODO) fold, one entire family supplied training and calibration data and the
other supplied development outcomes. The five model seeds are repeated computations within these two
domains; they are not five independent source domains.

The principal point estimand was absolute natural-log \(L_{80}\) error among cells with an observed
post-landmark event. Right-censored cases were retained as censored observations for the log-normal AFT
candidate but were not assigned artificial event times and were not included in the main point-risk,
risk–coverage, or interval-coverage calculations. Consequently, this work is not a completed
censoring-aware lifetime benchmark.

The p100 paired bootstrap interval reported in the manuscript used physical-cell resampling within the two
observed campaigns, paired across methods and model seeds. It is a conditional development uncertainty
summary after configuration selection. It is not a source-level confidence interval for an imagined
population of future laboratories or chemistries and is not corrected for the wider model, landmark, and
90-configuration selection process.

## S2. Protocol chronology and information exposure

Table S1 separates design choices made before results from changes made after a result or after a frozen
intermediate file existed. “Mechanical” means that the permitted change concerned parsing, validation, or
provenance linkage and was not allowed to alter a scientific setting. It does not mean the entire study was
preregistered.

**Table S1. Protocol and amendment timing.**

| Record | Timing and information already visible | Permitted change | Explicitly unchanged |
|---|---|---|---|
| Base design and freeze | Before formal development fitting | Source-family roles, landmarks, cohorts, outcomes, metrics, seeds, model and score search spaces | All later results unknown |
| V1 | Before real development release, fitting, H1/H2 | Restricted the executable primary grid to seven reproducible candidates; deep slots remained documented but ineligible | Landmark, outcome, split, metrics, seeds, H1/H2 criteria, holdout role |
| V2 | Before real fitting and H1/H2 | Closed analysis-interface details, label-free risk receipts, unit definitions and H2 decision rule | Scientific endpoints and thresholds |
| V3 | Before real fitting and H1/H2 | Made source thresholds specific to held-out family, landmark, seed and method | H2 support rule and target-label isolation |
| V4 | After the first prepare stage failed, before any fit | Replaced a falsely common “SOH” predictor with relative cycling-discharge retention | Source-specific \(L_{80}\), cohorts, censoring and landmarks |
| V5 | LODO predictions already existed; H1/H2 not yet generated | Required exact round-trip CSV float reading so the persisted values reproduced the pre-write canonical digest | Predictions, models, features, weights, thresholds, seeds and success rules |
| V6 | After the constant-score H1 result was seen | Recorded H1 as not estimable and prohibited rescue by score changes or unit deletion | H2 configuration and all frozen data/model settings |
| V7 | Robustness predictions frozen; metrics not yet computed | Corrected a campaign-size validation index from physical-cell ID to landmark | Prediction file, scenarios, cohorts, models, scores and metrics |
| V8 | Robustness predictions frozen; metrics not yet computed | Bound the prediction-generation lock and repaired scoring lock as separate receipts | Every scientific output and setting |
| Week 16 stability plan | After robustness averages and H1/H2 were visible | Added accepted-set overlap, decision flips and rank-estimability as descriptive diagnostics | No retraining, threshold selection, new outcomes or confirmatory claim |

V6 is a post-result amendment. V7 and V8 are mechanical pre-metric fixes, not a new prospective protocol.
The decision-stability analysis is post-result and supplementary. Failed attempts described in Section S11
remain part of the study record.

## S3. Source qualification and cohort accounting

The development releases were made from physically separate prefix and outcome tables. Every prefix was
required to contain a unique physical-cell identity and the exact gap-free cycle grid \(1,\ldots,p\). An
event at or before the landmark made the cell ineligible. An event after the landmark was an observed
outcome. A cell with later valid follow-up but without the event was right-censored. A cell with neither an
event nor valid post-landmark follow-up was outcome-missing and was not released for modelling.

**Table S2. Frozen development-release accounting.**

| Source family | Landmark | Released cells | Prefix rows | Observed \(L_{80}\) | Right-censored |
|---|---:|---:|---:|---:|---:|
| MATR A123 fast charge | 50 | 134 | 6,700 | 83 | 51 |
| MATR A123 fast charge | 100 | 134 | 13,400 | 83 | 51 |
| UConn/ISU-ILCC ageing | 50 | 249 | 12,450 | 203 | 46 |
| UConn/ISU-ILCC ageing | 100 | 243 | 24,300 | 203 | 40 |

For MATR, the frozen reference capacity was 1.1 Ah and the observed event was the first recorded discharge
capacity at or below 0.88 Ah. For ISU-ILCC, the frozen reference capacity was 0.25 Ah and the event was the
first raw C/5 reference-performance-test discharge capacity at or below 0.20 Ah, mapped to completed
cycling cycles by the frozen timestamp rule. These rules are internally defensible but not physically
identical: source family, chemistry, protocol, laboratory, capacity measurement and endpoint construction
are confounded in a two-family comparison.

The development totals were 383 released cells at p50 and 377 at p100. Both landmarks had 286 common
observed-event cells for point evaluation. The 97 p50 and 91 p100 censored cells were not point-scored.

## S4. Predictor construction and the 13-feature vector

The two sources did not expose the same laboratory SOH quantity. The harmonized predictor was therefore
defined as relative cycling-discharge retention,

\[
r_t=Q_{\mathrm{discharge}}(t)/Q_{\mathrm{discharge}}(1),\qquad t=1,\ldots,p.
\]

This ratio is a cycling-data proxy, not the source-specific reference-test measurement used to define
\(L_{80}\). It normalizes a cell to its own first observed cycling discharge and avoids calling unlike
measurements a common SOH.

**Table S3. Shared features computed only from cycles \(1,\ldots,p\).**

| No. | Feature | Definition and intuition |
|---:|---|---|
| 1 | \(r_1\) | First-cycle relative retention; equals 1 by construction after validation |
| 2 | \(r_{10}\) | Relative retention at cycle 10 |
| 3 | \(r_p\) | Relative retention at the landmark |
| 4 | \(r_p-r_1\) | Net prefix change |
| 5 | Global slope | Least-squares slope of \(r_t\) over all prefix cycles |
| 6 | Tail slope | Least-squares slope over the final ten prefix cycles |
| 7 | Difference mean | Population mean of \(r_t-r_{t-1}\) |
| 8 | Difference variance | Population variance of first differences |
| 9 | Log variance from cycle 10 | \(\log\{\max[\operatorname{Var}(r_t-r_{10}),10^{-12}]\}\) for \(t\ge10\) |
| 10 | Prefix minimum | Minimum \(r_t\) in the prefix |
| 11 | Prefix maximum | Maximum \(r_t\) in the prefix |
| 12 | Prefix mean | Population mean of \(r_t\) |
| 13 | Prefix standard deviation | Population standard deviation of \(r_t\) |

All scaling was fitted on the source training family only. Validators rejected non-finite or non-positive
input capacities, duplicated identities, missing cycles, non-finite derived features, and columns whose
names indicated outcome, lifetime, censoring, follow-up or future information.

## S5. Model grid and source-only selection

The executable model grid contained 57 hyperparameter configurations across seven model classes. The
observed-event median had no tuning parameter. Ridge and elastic net were fitted in a standardized feature
pipeline. Random forest used 500 trees. Histogram gradient boosting disabled early stopping so target data
could not implicitly affect stopping. Gaussian-process candidates combined a constant kernel with either
RBF or Matérn-3/2 plus white noise. The log-normal AFT candidate used observed and censored source cases.

**Table S4. Frozen executable hyperparameter grid.**

| Model | Frozen candidates | Count |
|---|---|---:|
| Source observed-event median | No hyperparameter | 1 |
| Ridge | \(\alpha\in\{0.001,0.01,0.1,1,10,100\}\) | 6 |
| Elastic net | \(\alpha\in\{0.001,0.01,0.1\}\), \(l_1\) ratio \(\in\{0.1,0.5,0.9\}\), 20,000 iterations | 9 |
| Random forest | 500 trees; depth \(\in\{\text{None},6,12\}\); minimum leaf \(\in\{1,3,5\}\); feature sampling \(\in\{\sqrt{d},0.5d\}\) | 18 |
| Histogram gradient boosting | learning rate \(\in\{0.03,0.1\}\); leaves \(\in\{7,15,31\}\); L2 \(\in\{0,1\}\); 500 iterations | 12 |
| Gaussian process | RBF or Matérn-3/2; numerical \(\alpha\in\{10^{-6},10^{-4},10^{-2}\}\); normalized target; two optimizer restarts | 6 |
| Log-normal AFT | L2 penalty \(\in\{0,0.01,0.1,1,10\}\) | 5 |

Hyperparameters were selected by inner source-only cross-validation. Physical cells, rather than derived
rows, were split. The outer held-out family's labels were not provided to fitting, preprocessing,
uncertainty construction, interval calibration or risk-score construction. Candidate model selection then
used mean campaign-macro absolute log error across five frozen model seeds, followed by worst-seed
campaign error and the predeclared model order.

**Table S5. Complete development model-selection summary.**

| Model | p50 mean / worst MALE | p100 mean / worst MALE | Selected landmark |
|---|---:|---:|---|
| Source median | 0.9290 / 1.0384 | 0.9290 / 1.0384 | — |
| Ridge | 15.1284 / 28.8560 | 11.0447 / 20.7934 | — |
| Elastic net | 14.1300 / 26.9123 | 10.9189 / 20.4514 | — |
| Random forest | 0.7747 / 0.8224 | 0.6666 / 0.7760 | p100 |
| Histogram gradient boosting | 0.5601 / 0.8129 | 0.6698 / 0.8403 | p50 |
| Gaussian process | 0.8566 / 0.9069 | 0.8300 / 0.8537 | — |
| Log-normal AFT | 10.6207 / 18.7875 | 17.6894 / 32.3829 | — |

The very large Ridge, elastic-net and AFT errors require numerical and extrapolation diagnosis in a future
protocol; they are retained here and are not presented as evidence that those model families generally
fail. The grid did not include fair executable reproductions of Severson \(\Delta Q(V)\), CyclePatch,
BatteryLife, BatLiNet or other deep sequence models because the frozen common release lacked their
required curve tensors and the pinned deep-learning environment. No low-information surrogate was given
one of those method names.

## S6. Selective-score construction

For a target feature vector standardized by the source training data, three raw components were calculated:

1. **Ambiguity:** median absolute deviation or interquartile range of \(\log L_{80}\) among the
   \(k\in\{5,10,20\}\) nearest observed-event source neighbours. A source reference cell excluded itself.
2. **Domain distance:** median Euclidean distance to \(k\) source neighbours. The source leave-self-out
   0.99 quantile defined the support boundary.
3. **Predictive uncertainty:** source cross-fitted uncertainty or a model's native predictive log scale,
   without target outcomes.

Each component was converted to a mid-rank empirical percentile against its source cross-fitted reference
distribution. The joint score was

\[
S(x)=\alpha S_A(x)+\beta S_D(x)+\gamma S_U(x),
\quad \alpha,\beta,\gamma\ge0,\quad \alpha+\beta+\gamma=1.
\]

The non-negative weight simplex used increments of 0.25, giving 15 triplets. Combining 15 triplets, three
neighbour counts and two ambiguity dispersions produced 90 configurations per landmark. Selection first
minimized development campaign-macro AURC, then worst-campaign risk at requested 80% coverage, then
distance from equal weights and a fixed lexical tie-break.

The selected p50 configuration was \(k=10\), median absolute deviation and weights
\((0.25,0.25,0.50)\). The selected p100 configuration was \(k=5\), median absolute deviation and weights
\((0.50,0.50,0.00)\). Thus the selected p100 joint score gave predictive uncertainty zero weight; this was
a development-selection output, not a later manual change.

Two operating modes were separated. A **source threshold** transported the source's nominal 80% cutoff
to the target and could accept everyone or no one because boundary ties were not split. A **target-unlabelled
batch ranking** selected \(\max(1,\lfloor0.8n\rfloor)\) target cases with the lowest scores. The latter uses
the target batch's score distribution and is therefore transductive, although it uses no target labels.

Risk at accepted count \(k\) was the average absolute log error of the first \(k\) ordered cells. AURC was
the unweighted mean over \(k=1,\ldots,n\). Equal scores were secondarily ordered by SHA-256 of a frozen
seed and physical-cell identity. This guarantees deterministic computation but cannot turn a constant score
into an informative scientific ranking.

## S7. H1 and H2 detailed results

H1 asked whether the selected joint score ranked absolute log error within each landmark–held-out-family–
model-seed unit. All 20 units had exactly one unique joint-score value. In contrast, the outcome errors had
substantial variation: the 83-event MATR p50 units had 77 unique errors, for example. Spearman correlation
was therefore undefined because the score, not the error, was constant. No undefined value was imputed,
no unit was removed, and no H1 bootstrap was performed.

At p50, ambiguity-only, domain-only, uncertainty-only and joint methods all had the same median-seed
campaign-macro AURC, 0.557151, and the same ordering. Their risk comparison is driven by the fixed identity
tie-break and should be labelled non-identifiable rather than shown as evidence of four equally effective
scientific scores.

At p100, uncertainty-only had median-seed campaign-macro AURC 0.650031, while joint scoring had
0.678304. The joint-minus-uncertainty AURC difference was +0.028273. At requested 80% coverage, the
corresponding risks were 0.632790 and 0.678591, a joint-minus-uncertainty difference of +0.045801. Positive
differences favour uncertainty-only. The paired cell bootstrap intervals were [-0.021074, 0.094435] for
AURC difference and [0.010680, 0.085025] for 80%-risk difference.

Transferred source thresholds were also operationally degenerate. At p50, ambiguity, uncertainty and joint
thresholds gave 100% campaign-macro eligible coverage, whereas the domain threshold gave 0%. At p100,
ambiguity gave 100%, domain and joint gave 0%, and uncertainty gave only approximately 3.7%–6.1% across
model seeds. No threshold was moved after the result to force nominal coverage.

H2 was evaluated only as development evidence. No confirmatory support was evaluated, and no untouched
holdout outcome was consumed.

## S8. Prediction intervals

For source cross-fitted absolute log residuals \(a_{(1)}\le\cdots\le a_{(m)}\), the nominal 90% radius was
the ordered value at rank

\[
j=\min\{m,\lceil(m+1)0.9\rceil\}.
\]

The interval was symmetric on the log scale around the target prediction. Mean campaign-macro empirical
coverage was 0.627515 at p50 and 0.525503 at p100; mean log widths were 1.470529 and 1.175928. At p50,
held-out MATR coverage was 0.939759 across all five model seeds, whereas held-out ISU-ILCC coverage was
0.315271. This asymmetry shows that width calibrated in one family did not transport to the other.

These are observed-event complete-case coverages. They are neither coverage estimates over all at-risk
cells nor finite-sample distribution-free guarantees under arbitrary family shift.

## S9. Frozen-prefix perturbation results

Eight scenarios were evaluated: the unperturbed baseline; independent relative-retention noise with
standard deviation 0.0025, 0.005 or 0.01; deletion of 5%, 10% or 20% of internal prefix cycles followed by
the frozen reconstruction rule; and 0.005 noise combined with 10% internal missingness. Models,
hyperparameters, source training data, physical-cell cohorts, score weights, thresholds and intervals were
not reselected. Five model seeds by five perturbation seeds produced 25 units per family–landmark–scenario.
The frozen truth-free prediction file contained 152,000 rows, with no invalid reconstructed prefix.

**Table S6. Mean change from the unperturbed baseline.**

| Landmark | Scenario | MALE delta | AURC delta | Interval-coverage delta |
|---:|---|---:|---:|---:|
| 50 | Noise 0.0025 | -0.00265 | -0.00413 | +0.00312 |
| 50 | Noise 0.005 | -0.00467 | -0.00097 | +0.00460 |
| 50 | Noise 0.01 | +0.00706 | +0.00769 | -0.00148 |
| 50 | Missing 5% | +0.00006 | +0.00017 | 0.00000 |
| 50 | Missing 10% | +0.00111 | +0.00176 | +0.00049 |
| 50 | Missing 20% | +0.00214 | +0.00231 | +0.00099 |
| 50 | Noise 0.005 + missing 10% | +0.00156 | +0.00299 | -0.00219 |
| 100 | Noise 0.0025 | +0.00251 | +0.00181 | -0.00923 |
| 100 | Noise 0.005 | -0.00143 | -0.00011 | -0.00450 |
| 100 | Noise 0.01 | +0.00164 | +0.00402 | -0.01419 |
| 100 | Missing 5% | +0.00033 | +0.00051 | 0.00000 |
| 100 | Missing 10% | +0.00078 | +0.00070 | -0.00164 |
| 100 | Missing 20% | +0.00287 | +0.00292 | -0.00615 |
| 100 | Noise 0.005 + missing 10% | +0.00095 | -0.00043 | -0.00290 |

The only justified interpretation is that average metrics changed little under these small frozen
perturbations. The baseline errors were already high, intervals under-covered and risk scores saturated.
Small deltas can therefore describe a pipeline that is stably poor; they do not establish reliability.

## S10. Post-result decision-stability audit

For seven non-baseline scenarios, two landmarks, two held-out families, five model seeds and five
perturbation seeds, the analysis compared the accepted set with its aligned unperturbed baseline. This gave
700 comparison units. Minimum accepted-set Jaccard was 1.0 and maximum cell-level flip rate was 0.0.

Every one of the 700 baseline and perturbed joint-risk vectors was constant. Risk-rank Spearman
correlation was therefore not estimable in 700/700 units. Reapplying the same identity hash selected the
same nominal 80% of cells. Consequently, perfect set overlap was a reproducible tie-breaking artefact, not
evidence that cell-specific risk remained stable.

Future selective-prediction protocols should apply outcome-free identifiability gates before opening
holdout outcomes. At minimum these should report unique-score fraction, maximum tie proportion, effective
ranking support, actual source-threshold acceptance, non-trivial rejection, accepted-set stability and a
predeclared fallback. Outcome-aware evaluation should then require gain over random rejection,
no rejection and uncertainty-only baselines, including worst-family performance.

## S11. Preserved failed attempts

**H1/H2 A1.** The formal LODO output existed, but the analysis stopped before producing H1/H2 because
default CSV float parsing did not reproduce a canonical in-memory digest. Exact round-trip parsing of the
unchanged file recovered the registered digest. LODO predictions were not regenerated.

**H1/H2 A2.** The program generated label-free risk scores, joined development outcomes and detected
constant joint scores in all 20 H1 units. It stopped rather than coercing undefined correlations. V6 then
recorded the non-estimable result and allowed only the independently frozen H2 question to continue.

**Robustness A1.** A 152,000-row truth-free prediction table and manifest were frozen, but the original
terminal session ended before a persisted metric report. The interruption's exact external cause was not
invented. Later work could only continue from the same frozen prediction hash.

**Robustness A2.** Scoring stopped before any metric because a validation index used physical-cell ID where
landmark was queried. V7 corrected only the index definition; V8 linked the old prediction-generation lock
to the new scoring lock.

**Week 16 stability A1.** Calculations reached memory, but writing the first output failed at the Windows
path-length limit. No metric file was written. A shorter new output directory was used in A2 without
altering inputs or computation.

These records are not evidence of good predictive performance. They demonstrate that failure and repair
boundaries were retained rather than overwritten.

## S12. Reproducibility inventory and exclusions

The Week 19 release policy is fail-closed. Explicitly allowlisted manuscript, protocol, aggregate result,
figure-data, source-code, test and environment files are hashed into a candidate inventory. The builder
rejects allowlist patterns that match nothing and paths containing forbidden markers for sealed holdouts,
individual outcomes, individual predictions, large models, archives, virtual environments, temporary
directories, competition outputs or personal deliverables.

The current lightweight candidate does not redistribute raw public battery data or individual-level derived
tables. It supports audit of manuscript claims, plotted aggregates, code and provenance. Full end-to-end
recomputation requires reacquisition of source data under the original providers' terms and a separate
clean-environment test. No repository revision or DOI is claimed until an actual public archive is made.

## S13. Prospective protocol requirements

The present negative result motivates, but does not itself validate, an identifiability-first method. A new
prospective protocol should contain at least five independently traced source families: at least three for
development and at least two untouched outer holdouts. p100 should be the prespecified primary landmark and
p50 a secondary analysis with a declared multiplicity rule. Source-level outer testing must be separated
from inner model and selective-configuration selection.

Right-censoring should become a primary or co-primary evaluation target, with prespecified censoring
assumptions and metrics such as time-dependent discrimination and calibration, integrated prediction error
or another proper survival-distribution score. Complete-case MALE can remain a sensitivity analysis but
must not stand in for the full at-risk population.

Battery-specific and modern baselines should be included only when their input requirements and official
implementations can be honoured: Severson \(\Delta Q(V)\), BatteryLife/CyclePatch, BatLiNet, retrieval,
domain generalization or adaptation with explicitly separate zero-shot and few-shot settings, foundation
models where reproducible, and multiple survival baselines. All should use compatible endpoints, outer
splits and tuning budgets, or else be marked not fairly comparable.

Any redesigned score or result-driven method must receive a new protocol version and be evaluated on data
not used to diagnose the present saturation. Until then, the defensible contribution is a two-source
exploratory development audit of failure modes, not a general battery-lifetime benchmark or a validated
high-accuracy predictor.
