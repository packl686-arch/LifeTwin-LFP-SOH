# Source-dependent reversals limit transferable early-life battery ranking: identifiability-gated issuance across heterogeneous ageing tests

## Document status

**Article type:** Original research article skeleton—not a completed manuscript  
**Primary target:** *Journal of Energy Storage* (JES)  
**Conditional backup:** *Energy and AI*  
**Evidence cut-off:** 28 August 2026  
**Evidence generation:** A64, A65--A67, A71R3--A74  
**Writing boundary:** preserve every source, comparator, metric disadvantage, null stratum, and failed holdout; no efficacy “flip” is authorized.

## Locked article proposition

The frozen single early-life ranking predictor did not transfer consistently across source families. A model may therefore be issued only when three separate conditions are satisfied:

1. the pair outcome is identifiable under the declared inspection/interval process;
2. the score passes an explicit source-support and rejection rule; and
3. predictions have been committed before target truth is opened.

This is a predictor- and benchmark-specific empirical claim, not a theorem that all battery ranking models are non-transferable. It is also not a claim of leading predictive accuracy, physical-cycle L80 prediction, external validation, or blinded validation.

## Title package

### Primary JES title

**Source-dependent reversals limit transferable early-life battery ranking: identifiability-gated issuance across heterogeneous ageing tests**

### Short running title

**When to issue early-life battery rankings**

### Energy and AI backup title—use only if later prospective method evidence exists

**Identifiability-gated selective ranking under battery source shift with prediction-before-truth commitments**

The backup title must not be used merely to make the present engineering evaluation sound more algorithmically novel.

## Highlights

- One frozen ranking score reversed relative to a direct capacity baseline across battery source families.
- MATR favored the pooled score, Farasis favored direct position-5, ISU was nearly tied, and Michigan was rejected.
- RWTH was highly predictable, but the pooled score did not show clear general value beyond direct position-5.
- Identifiability gating prevents overlapping interval outcomes from being converted into artificial labels.
- Prediction-before-truth commitments separate prospective issuance from post-result model selection.

## Graphical abstract storyboard

Use a left-to-right engineering decision diagram, not an algorithm trophy graphic:

`heterogeneous ageing-test sources` → `source-specific prefix and interval truth` → `same-pair predictor comparison` → `identifiability gate` → `support/rejection gate` → `sealed commitment` → `issue / reject`.

Below the comparison block, show the empirical reversal strip:

- Farasis: `direct_pos5 > pooled`;
- MATR: `pooled > direct_pos5`;
- Michigan: `reject`;
- ISU: `near tie`;
- RWTH: `accuracy tie; +0.0023 AUC; worse log loss/Brier`.

The graphic must not use crowns, “winner”, SOTA arrows, or a single pooled performance bar.

## Abstract skeleton

### Background / engineering problem

Early battery-life models are commonly compared after pooling cells or treating one inspection coordinate as interchangeable across laboratories. For storage testing, the operational question is stricter: when can a ranking derived from early capacity checks be issued for a new source, and when must the system refuse because the outcome or source support is not identifiable?

### Methods

We evaluated a frozen family-equal pairwise logistic score, an identical unselective pooled-logistic score, a direct fifth-capacity comparator, and a random forest on identical pair identities. Four public development families contributed source-specific observation-defined threshold-crossing intervals. The primary score used only five early capacity checks. Outcomes were scored only when interval or censoring bounds identified the pair order. A confidence/support gate could reject issuance. Tongji and RWTH were opened only after their respective prediction commitments; they used successive frozen model generations and are not treated as a same-model head-to-head. A post-result attribution analysis retained all four development sources, eight fixed margins, and all predeclared difficulty strata.

### Results

The same predictor changed role by source. At margin 0.10, direct position-5 was better on Farasis (accuracy 0.8404 vs 0.7833; AUC 0.9092 vs 0.7421), whereas the pooled score was better on MATR (accuracy 0.9844 vs 0.1973; AUC 0.9960 vs 0.1237). ISU was nearly tied, and Michigan produced no issued pairs. On the prospective process-sealed RWTH internal holdout, both primary and direct position-5 achieved accuracy 0.9536 on the same 603 identifiable accepted pairs. Primary AUC was 0.9872 versus 0.9849, but primary log loss was worse (0.2173 vs 0.2052) and its Brier score was worse (0.0588 vs 0.0565). No predeclared RWTH stratum with at least 25 pairs showed simultaneous accuracy and AUC gains. The primary and pooled-logistic probabilities were identical by construction; their procedural difference was rejection, not scoring.

### Conclusion

A highly predictable holdout did not establish transferable model superiority. The engineering contribution is an issuance framework that separates outcome identifiability, source support, explicit rejection, and prediction-before-truth commitment. This framework exposed source-dependent reversals that pooled averages would hide and defines when an early-life battery ranking may be signed rather than when a single model should always be trusted.

### Keywords

battery ageing; energy-storage testing; early-life ranking; source shift; selective prediction; interval censoring; rejection; reproducible evaluation

## 1. Introduction—paragraph-level skeleton

### Paragraph 1: storage-testing decision

- Start with the cost and duration of cell ageing tests.
- Define the engineering decision as prioritizing, screening, or continuing tests—not forecasting a universal 25-year number.
- Explain why a wrong confident ranking can misallocate test channels or terminate the wrong cell campaign.

### Paragraph 2: current modelling convention

- Summarize early-life feature work, including ΔQ(V), statistical learning, BatteryLife/CyclePatch, BatLiNet, survival models, and selective/conformal prediction.
- State explicitly which comparators can and cannot be reproduced under the same five-check input.
- Do not imply that literature methods lacked external confirmation where they reported one.

### Paragraph 3: overlooked measurement process

- Explain that a “cycle” or capacity check can mean dense discharge summaries, sparse RPTs, processed cycle coordinates, or test-session ordinals.
- Explain interval-censored pair truth in plain engineering language.
- Motivate identifiability as a release condition, not a statistical footnote.

### Paragraph 4: gap

- The gap is not “accuracy is too low.”
- The gap is that pooled evaluation can hide predictor reversals, incompatible observation clocks, and result-after-truth selection.
- Existing work is not declared inferior; the task/evidence boundary is different.

### Paragraph 5: study contribution

State three contributions only:

1. a source-family-isolated, same-pair comparison that reveals predictor reversals;
2. an identifiability/support gate that determines issuance or rejection; and
3. a prediction-before-truth commitment demonstrated by one failed and one passed process-sealed internal holdout sequence.

Do not list hashes, amendment counts, parser tests, or download engineering as scientific contributions.

## 2. Study design and estimand

### 2.1 Research questions

- **RQ1—transfer:** Does the frozen ranking score retain its direction and incremental value relative to direct position-5 across source families?
- **RQ2—identifiability:** Which pairs have an observable order under interval/censoring bounds, and which must remain unscored?
- **RQ3—issuance:** How do confidence/support gates change coverage, risk, and the decision to issue?
- **RQ4—prospective discipline:** Does committing predictions before truth prevent target-driven reselection, even when the holdout fails?

### 2.2 Estimand

- Target: source-specific pairwise order of observation-defined threshold crossing.
- Event representation: `(L,R]`; right-censoring representation: `C`.
- Pair truth exists only when the frozen bounds order the two cells.
- Time units remain source-specific; no pooled absolute-L80 or physical-cycle claim.

### 2.3 Evidence roles

- Development: Farasis, MATR, Michigan, ISU.
- Consumed failed process-sealed internal holdout: Tongji.
- Scored passed process-sealed internal holdout: RWTH.
- Tongji and RWTH used different frozen model generations; report their procedural contrast, not a direct same-model efficacy contrast.
- No existing source is described as a fresh external holdout.

## 3. Data and storage-test measurement processes

### 3.1 Required Table 1—source construct map

Columns:

| Source family | Chemistry | Physical cells | Capacity measurement class | Prefix coordinate | Endpoint coordinate | Event / censor flow | Inspection pattern | Evidence role |
|---|---|---:|---|---|---|---|---|---|

Requirements:

- Preserve Farasis RPT ordinal terminology.
- Distinguish dense observation order from sparse RPT/raw-cycle mapping.
- Mark planned inspection provenance/CAR as unresolved where applicable.
- Separate model-development eligibility from physical-L80 comparability.

### 3.2 Data flow and exclusions

Required Figure 1:

`source inventory → physical-cell deduplication → prefix eligibility → at-risk/entry assessment → event/censor interval → identifiable pairs → accepted pairs → committed predictions → truth score`.

Every denominator must be visible. Missing reference, pre-landmark event, no follow-up, right censoring, interval overlap, and rejection must not be merged into one “excluded” box.

### 3.3 Storage-testing interpretation

- Interpret the source as a test campaign, not merely a data table.
- Explain how inspection cadence changes label precision.
- Explain why an issuance rule is a quality-control decision for test planning.
- Avoid claims about online BESS operation; current evidence is cell-test data.

## 4. Models, comparators, and issuance protocol

### 4.1 Frozen primary score

- Nine features from the first five valid normalized capacity checks.
- Family-equal pairwise logistic fit.
- State that the primary probability is the pooled-logistic probability.
- The primary *procedure* adds rejection/issuance; it does not add a second scoring model.

### 4.2 Fair comparators

- `direct_pos5`: normalized fifth capacity only; fair because it uses the same prefix horizon and same pair truth.
- pooled logistic: identical score without the issuance interpretation.
- random forest: same nine inputs, same development role, frozen before RWTH truth.
- Literature comparators must be labelled “executed”, “not executable under available fields”, or “not yet executed”; names alone are not comparisons.

The manuscript must never call `direct_pos5` weak, unfair, naive in a dismissive sense, or insufficient merely because it performs well.

### 4.3 Identifiability gate

- Give event-event, event-censor, censor-event, overlap, and censor-censor rules.
- State strict/non-strict boundary conventions.
- Report unidentifiable pairs, not artificial midpoint labels.

### 4.4 Source-support and rejection gate

- Frozen rule: `|p-0.5| ≥ margin` plus source-family issuance conditions.
- Disclose that A66 margin 0.10 was selected after development results were observed.
- A74 sensitivity margins: 0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40.
- Margin sensitivity is descriptive post-result attribution, not a new validation.

### 4.5 Prediction-before-truth commitment

- Diagram the sequence `fit/freeze → target prefix → commit all pair scores → open permitted later endpoint records → score`.
- Preserve timestamps for A71R3/A72R2.
- State that process sealing is internal procedural evidence, not institutional blinding.

### 4.6 Metrics and paired analysis

- Accuracy, AUC, log loss, Brier score, accepted coverage.
- All model comparisons use exactly the same accepted, truth-identifiable pairs.
- Pairwise rows are not treated as independent physical cells for inferential claims.
- A73 intervals remain conditional fixed-prediction cell-cluster bootstrap intervals.

## 5. Results—locked order

### 5.1 Eligibility and identifiability before performance

Required results:

- Source-level at-risk/event/censor counts.
- RWTH: 48 cells, 1,128 committed pairs, 818 accepted at 0.10, 603 accepted and identifiable, 215 accepted but unidentifiable.
- No performance table appears before these denominators.

### 5.2 Core empirical result: source reversal

Required Table 2—copy from A74 without macro pooling:

| Source | Accepted / identifiable | Primary acc | Direct acc | Δ acc | Primary AUC | Direct AUC | Δ AUC | Issuance interpretation |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Farasis | 2,418 / 3,329 | 0.7833 | 0.8404 | -0.0571 | 0.7421 | 0.9092 | -0.1672 | Direct better |
| MATR | 5,387 / 7,024 | 0.9844 | 0.1973 | +0.7871 | 0.9960 | 0.1237 | +0.8723 | Pooled score better |
| Michigan | 0 / 777 | NA | NA | NA | NA | NA | NA | Reject at 0.10 |
| ISU | 6,397 / 14,813 | 0.8493 | 0.8473 | +0.0020 | 0.8964 | 0.8891 | +0.0073 | Near tie |
| RWTH | 603 / 749 | 0.9536 | 0.9536 | 0.0000 | 0.9872 | 0.9849 | +0.0023 | No clear general value-add |

Required Figure 2:

- A source-by-comparator difference plot centered at zero.
- Show accuracy, AUC, log-loss and Brier directions separately.
- Do not average across sources in the main panel.
- Farasis must remain visible and equally weighted in the narrative.

Locked interpretation: the predictor's incremental value reverses by source. A single pooled summary would conceal the reversal.

### 5.3 RWTH same-pair score—not a superiority table

Required Table 3:

| Model | Accuracy | AUC | Log loss | Brier | n |
|---|---:|---:|---:|---:|---:|
| Primary / pooled logistic | 0.9536 | 0.9872 | 0.2173 | 0.0588 | 603 |
| Direct position-5 | 0.9536 | 0.9849 | 0.2052 | 0.0565 | 603 |
| Random forest | 0.9519 | 0.9798 | 0.2717 | 0.0687 | 603 |

Required prose:

- Accuracy tied direct position-5.
- Primary AUC was 0.0023 higher.
- Primary log loss and Brier score were worse.
- A73 paired AUC interval crossed zero.
- Machine conclusion: `no_clear_general_holdout_value_add_over_direct_pos5`.

### 5.4 Margin and difficulty sensitivity

Required Figure 3:

- x-axis: all eight frozen margins;
- panels: coverage, accuracy, AUC, log loss/Brier where defined;
- paired lines: primary and direct position-5;
- visually flag margin 0.10 as result-informed development choice.

Required text:

- no n≥25 predeclared stratum had simultaneous primary accuracy and AUC gains;
- low-confidence `[0.00,0.05)` favored direct position-5;
- `[0.10,0.20)` tied in accuracy and favored primary only in AUC;
- all RWTH event intervals had width one, so width stratification was degenerate.

### 5.5 Two sealed outcomes: failure and passage

Required Figure 4—procedural contrast only:

- Tongji A63→A64: committed then failed;
- RWTH A67→A71R3→A72R2: committed then passed task gate;
- clearly label “different frozen model generations; not a head-to-head model comparison”.

Required conclusions:

- Chemistry mixture is unresolved for Tongji.
- Observation/endpoint mismatch and unsupported prefix transfer are plausible, non-causal mechanisms.
- Tongji remains consumed; no sign reversal or rescoring.
- RWTH passage proves task predictability under its source-specific observation process, not universal model transfer.

## 6. Discussion—locked argument order

### 6.1 What transferred: the ranking task, not consistent predictor advantage

- RWTH shows that five early capacity checks can support accurate pair ordering.
- A74 shows that the pooled predictor did not add consistent value over the direct fifth check.
- Separate task feasibility from model incremental value in every paragraph.

### 6.2 Why source reversals matter for storage testing

- A source family combines chemistry, protocol, measurement class, cadence, reference rule, and coordinate.
- A sign or performance reversal is an engineering release risk.
- Test planning should require source-level evidence rather than cell-pooled accuracy.

### 6.3 Issuance as a test-quality decision

- Identifiability gate: can the later pair order be determined?
- Support gate: does the early score lie in a source-supported region?
- Commitment gate: was the decision fixed before truth?
- Output is `issue` or `reject`, not a forced prediction for every pair.

### 6.4 Why this is not a model-superiority paper

- Primary equals pooled logistic in score.
- Direct position-5 is competitive and sometimes better.
- Probability metrics on RWTH favor direct position-5.
- RF is a same-input nonlinear comparator, not proof against all nonlinear methods.
- Literature methods not run under identical inputs cannot be ranked.

### 6.5 Generalizability and limitations

- Only one passed process-sealed internal holdout; no external/blinded validation.
- Tongji and RWTH use different model generations.
- Source measurement clocks remain non-interchangeable.
- A66 margin 0.10 and A74 are result-informed.
- Pair rows share cells and are not independent observations.
- Chemistry-specific causal attribution is unavailable.
- Current data are cell-test data, not online stationary-storage operation.

### 6.6 Prospective next tests

- Pre-frozen feature/family-weight/interval-rule ablations.
- Group-aware evaluation if campaign/protocol groups are recoverable.
- Fair execution of field-compatible ΔQ(V), survival/AFT, BatteryLife/CyclePatch and BatLiNet comparators.
- A truly new source assigned to a holdout role before any byte access.

These are future experiments, not promises that current results will become favorable.

## 7. Conclusion skeleton

The concluding paragraph must contain all four ideas:

1. a single frozen predictor showed source-dependent reversals;
2. RWTH was predictable but did not demonstrate clear general value beyond direct position-5;
3. identifiability, rejection, and sealed commitment define when a ranking may be issued; and
4. the result is an engineering evaluation boundary, not model superiority or universal physical-L80 validation.

Prohibited ending: any universal assertion that LifeTwin is better than existing methods.  
Preferred ending: “For heterogeneous battery ageing tests, the central deployment question is not which single score wins after pooling, but whether the source, outcome, and pre-truth evidence justify issuing the ranking at all.”

## 8. Declarations and reproducibility skeleton

### Data availability

- List each public source and licence separately.
- Do not redistribute restricted/custody-only archives.
- Distinguish historical V1 use from current pairwise development.

### Code availability

- Bind A74 same-pair rows, protocol, semantic validator, and manuscript table generator.
- Provide a clean-extract replay command before submission.
- State that hashes support byte identity, not scientific validity.

### Competing interests / funding / author contributions / AI assistance

- Complete from verified project records only.
- Disclose generative-AI assistance according to the journal policy current on the submission date.

## Required tables and figures inventory

| ID | Purpose | Evidence source | Main / supplement | Completion gate |
|---|---|---|---|---|
| Fig. 1 | ITT-to-issued data flow | A65--A74 | Main | All denominators conserve |
| Fig. 2 | Source reversal plot | A74 same-pair source rows | Main | Farasis retained; no macro winner |
| Fig. 3 | Margin risk/coverage and paired metrics | A74 eight-margin rows | Main | 0.10 flagged post-result |
| Fig. 4 | Tongji failure vs RWTH passage chronology | A63/A64/A67/A71R3/A72R2 | Main | Different models labelled |
| Table 1 | Source measurement/coordinate map | A44/A49/A67 | Main | No physical-clock equivalence claim |
| Table 2 | A74 source reversal | A74 | Main | Same pairs for all models |
| Table 3 | RWTH four-metric comparison | A72R2/A74 | Main | Log loss/Brier disadvantages present |
| Table S1 | All margin rows | A74 | Supplement | Eight rows, no selection |
| Table S2 | All difficulty/relation strata | A74 | Supplement | Empty/one-class strata retained |
| Table S3 | Failure and supersession lineage | frozen result indices | Supplement | No failed run hidden |

## Journal routing notes—not manuscript text

### Primary: Journal of Energy Storage

Packaging emphasis:

- battery ageing-test design and evaluation;
- measurement-process-aware comparison;
- test-channel issuance/rejection decisions;
- modelling used to improve the reliability of storage testing, not generic AI benchmarking.

This matches the journal's stated interest in energy-storage modelling/analysis and in testing, test procedures, evaluation, and lessons learned. Energy storage must remain the central scientific contribution, not a generic ML example.

Scope reference checked 28 August 2026: `https://shop.elsevier.com/journals/journal-of-energy-storage/2352-152X`.

### Backup: Energy and AI

Use only if later work produces a prospectively frozen, generalizable AI-method contribution—such as a demonstrated identifiability-aware learning objective or selective-risk improvement across new source families. The current source-reversal and issuance evidence alone is better packaged as battery-test engineering for JES.

Live scope reference to recheck before submission: `https://www.sciencedirect.com/journal/energy-and-ai/about/aims-and-scope`.

### Submission-day checks

- Verify JCR quartile from the university WoS/JCR portal on the actual submission date.
- Recheck each journal's live guide for authors, AI-use disclosure, data policy, word limits, highlights, and graphical-abstract requirements.
- Do not write a quartile or impact-factor number into the manuscript.

## Full-writing entry gate

Do not begin full prose until the user approves this skeleton. Approval must cover:

1. title and central claim;
2. A74 source-reversal table as the core empirical result;
3. RWTH no-clear-general-value-add wording;
4. direct position-5 as a fair baseline;
5. the JES engineering package and Energy and AI backup boundary; and
6. the locked figure/table order.
