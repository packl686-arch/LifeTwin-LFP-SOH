# Evidence-first early-cycle lifetime prediction under source and observation-process shift

## Interim evidence manuscript (supplementary governance layer; not the final Q1 efficacy paper)

**Final paper target:** a positive, falsifiable SCI JCR Q1 predictive-efficacy study.
This document is an interim evidence/audit layer only. Its governance findings must
not substitute for comparable multi-family model results, strong baselines, or unseen
validation. The forward efficacy target is specified in
`reproducibility/LIFETWIN_SCI_Q1_EFFICACY_TARGET_R1_20260827.md`.

**Version:** 0.1  
**Evidence cut-off:** 27 August 2026  
**Evidence role:** current-generation evidence synthesis with a historical exploratory
benchmark retained as a clearly labelled secondary layer  
**Current scientific state:** corrected analysis-eligible comparable development families
0; model-ready development families 0; interval holdout families 0; no current V2
LODO, external validation, or Tongji individual-truth score

### Abstract

Early-cycle battery-lifetime prediction is often evaluated after randomly splitting cells
from one laboratory or after replacing censored lifetimes with extrapolated labels. Such
evaluations can hide failures caused by source identity, chemistry, laboratory procedure,
measurement cadence, and observation-dependent follow-up. We developed LifeTwin as an
evidence-first pipeline that separates prefix information from future labels, preserves
right and interval censoring, audits physical-cell identity, and refuses a selective
decision when its score is not identifiable.

The evidence is reported in two generations. A historical V1 complete-case audit used
two public development families (MATR A123 fast-charge and ISU-ILCC). It found constant
joint risk scores in all primary units, poor transfer of source-calibrated intervals,
and tie-driven accepted-set stability. This layer is retained as historical exploratory
evidence and is not the current endpoint definition. The current A35R1/A44R2 route
re-derived observation-defined capacity-threshold crossing intervals for three
development families: MATR (134 at risk, 83 interval events, 51 right-censored), ISU
(189, 174, 15), and Michigan (40, 40, 0). Their measurement classes, coordinate
systems, inspection densities, and censoring processes were not shown to be
interchangeable; the current comparable and model-ready counts therefore remain zero.

The D-drive history has two distinct layers. `FastCharge` (MATR A123 fast-charge,
27,946,112,408 bytes) and `ISU_ILCC_Figshare_v2_raw` (11,137,495,369 bytes) entered
the authorized historical V1 MATR+ISU complete-case development training/LODO
release; this is not current V2 training. Under the current A44R2 state, no D-drive
source is model-ready. Newer D-drive objects were used only in bounded ways. A NASA ordinary-ageing diagnostic
kept raw-operation, discharge-observation, and official-cycle coordinates separate:
34 cells produced only eight observation-index risk entries, four first crossings, and
four right-censored records; no physical cycle-100 interpretation was claimed. A
processed Stanford-181 capacity-only sensitivity retained 181 observation-defined
events but did not establish a physical cycle axis or cross-source comparability.
Farasis A56R6 is the first new candidate with a grouped-RPT numerical support flow:
123 total, 117 at risk, 58 interval events, and 59 right-censored. A57 then audited the
raw Parquet representation without exporting capacity or lifetime values: all 123
members lacked an official cycle field, one had an RPT raw-order reversal, all 123 had
step reversals, and four schema variants were observed (13/30/37/43). The coordinate
decision is therefore EFC/time or observation-order only; physical-cycle mapping,
planned inspection schedule and cross-source measurement comparability remain
unestablished. Farasis contributes zero current model-ready or comparable increment.
Neither A56R6 nor A57 increased any scientific source count. A47R13 was retained after a
same-repository read-only validator found six unexplained inner-selection nulls. The
post-result A47R14 correction produced four finite source-within source--model units and
two structured NA units, but these remain cell-wise internal diagnostics rather than
cross-source performance. A synthetic schedule experiment and a read-only coarsening
of released development endpoints further showed that inspection spacing changes
interval probability mass and delayed-entry geometry. Neither result established a
common physical schedule or increased any scientific evidence grade.

The resulting contribution of this interim layer is a reproducible evidence boundary,
not an accuracy claim. It is not the final paper contribution:
source-family separation, observation-aware interval likelihood, score-identifiability
gates, and explicit refusal are necessary before a genuinely unseen battery family can
be scored. LifeTwin's internal sufficiency target---not a universal journal rule---remains
at least four comparable development families, a truly unseen holdout, fair strong
baselines, and source-level uncertainty results under one frozen estimand.

**Keywords:** battery lifetime; early-cycle prediction; interval censoring; delayed
entry; source shift; selective prediction; reproducibility; refusal

## 1. Introduction

Battery lifetime information is useful for cell design, accelerated testing, warranty
planning, and storage deployment. The target event is nevertheless slow: a threshold
crossing may occur hundreds of cycles after the first usable measurements. Early-cycle
models therefore estimate a future capacity-threshold crossing from a short prefix.
The canonical Delta-Q(V) representation showed that informative early degradation
features can be extracted before an obvious capacity drop [Severson2019DataDriven],
while later work has emphasized interpretable statistical learning [Attia2021Statistical]
and varying-usage adaptation [Li2024VaryingUsage].

The central validity problem is not only prediction error. A new laboratory can change
chemistry, cell construction, protocol, temperature, state-of-charge window, reference
capacity, measurement cadence, preprocessing, and the mechanism by which follow-up
stops. A random cell split leaves much of that context on both sides of the split. A
complete source-family holdout is stricter, but it is interpretable only when source
identity, measurement construct, coordinate, censoring, and target exposure are all
explicit.

LifeTwin is designed around that boundary. It keeps an outcome-free prefix table
physically separate from a later endpoint table, uses source-family and physical-cell
identity as independence units, represents an observed threshold crossing as an interval
when inspections are sparse, and conditions interval likelihood on confirmed entry when
the first post-landmark inspection is the first available evidence of survival. It also
checks whether a risk score has enough distinct values to support a ranking. If the
score is constant or the requested endpoint is not identifiable, the pipeline reports
diagnostic failure or refuses to issue a deployment decision.

This manuscript has an unusual but deliberate structure. The historical V1 layer is
reported because it documents what was actually learned before the endpoint redesign.
The current A35R1/A44R2 layer is the governing scientific state. It records which public
sources can support an observation-defined endpoint and why none is yet comparable
enough for a pooled or leave-one-family-out efficacy claim. Post-result source-within
diagnostics and the D-drive audits are reported as bounded evidence, never as external
validation.

### Related work and comparator boundary

The direct-comparator matrix is maintained in
research/early_cycle_shift/manuscript/DIRECT_COMPETITOR_MATRIX_V2_20260826.csv,
with citation links in
research/early_cycle_shift/manuscript/DIRECT_COMPETITOR_CITATION_MAP_V2_20260826.csv.
It includes the Severson Delta-Q(V) battery-specific representation [Severson2019DataDriven],
BatteryML's open benchmark platform [Zhang2024BatteryML], the BatteryLife/CyclePatch
benchmark [Tan2025BatteryLife], BatLiNet [Zhang2025BatLiNet], retrieval priors
[Zou2026Retrieval], conformal intervals [Liu2026BatteryConformal], meta-learning
[Zhang2026MetaLearning], foundation-model cross-dataset forecasting
[Zhang2026FoundationCrossDataset], discovery learning [Zhang2026DiscoveryLearning],
and selective-regression/rejection methods [Zaoui2020RegressionReject;
Noskov2024SelectiveNonparametric; Feng2025ReliableTimeSeries]. The Joule analysis of
electrochemical predictability also motivates an explicit evidence boundary
[Attia2026Limits]. These works are broader or stronger than the current evidence
package in at least one dimension. The present manuscript therefore makes no claim of
state-of-the-art accuracy. Its only defensible distinction is an explicitly reported
failure boundary: source and measurement eligibility, interval-censoring assumptions,
score identifiability, and refusal are checked before a result is promoted.

Table 0 makes the comparison boundary explicit. “Not executed” means that the current
repository has not produced a fair, same-endpoint, same-budget head-to-head result;
it is not evidence that the comparator is inferior. The machine-readable companion
matrix is `DIRECT_COMPETITOR_MATRIX_V2_20260826.csv`; Zou's targeted XJTU confirmation
and Liu's within-MATR conformal study are deliberately separate rows.

**Table 0. Direct comparator matrix and execution boundary.**

| Work | Main endpoint / censoring | Adaptation and split | UQ / rejection | Current LifeTwin status |
|---|---|---|---|---|
| Severson Delta-Q(V) [Severson2019DataDriven] | Point cycle-life; no censoring-aware primary task | Fixed cell split within one A123/MATR family | No main reject evaluation | Planned battery-specific baseline; not executed under A35R1 |
| BatteryLife/CyclePatch [Tan2025BatteryLife] | Mostly 80% SOH; some extrapolated labels | Broad multi-dataset cell/condition splits; zero- and labelled-target settings | Point metrics; no verified interval/reject main task | Processed benchmark only; not an independent family or fair current result |
| BatLiNet [Zhang2025BatLiNet] | Point cycle-life across ageing conditions | Cross-condition/chemistry transfer with labelled target cells | No verified censoring-aware risk--coverage main result | Strong comparator; rights/configuration and endpoint harmonization pending |
| Meta-learning [Zhang2026MetaLearning] | Point lifetime across three datasets | Unseen operating-condition adaptation | No verified LifeTwin-style refusal result | Publisher-level comparator; exact split/target exposure not pinned |
| Foundation cross-dataset [Zhang2026FoundationCrossDataset] | Point forecast | Zero-shot and 10--30% prefix adaptation across public datasets | No verified censoring-aware refusal result | Publisher-level comparator; not fairly executed |
| Discovery learning [Zhang2026DiscoveryLearning] | Point cycle-life from minimal experiments | Zero-shot/active design with 123 industrial pouch cells and public data/code | No current abstention comparison | Broader prospective scope; protocol not reproduced here |
| Retrieval priors [Zou2026Retrieval] | Point EOL with analogue-trajectory percentile bands | Historical-cell retrieval plus targeted XJTU compatibility confirmation | Percentile bands; not an interval-censoring or source-family-LODO test | External targeted confirmation is acknowledged; not a same-estimand head-to-head |
| Conformal battery intervals [Liu2026BatteryConformal] | Point observed 80%-threshold lifetime; no censoring-aware objective reported | Cell-isolated calibration within the Severson/MATR family | Conformal intervals; no source-family holdout | Within-family uncertainty precedent; not a same-estimand head-to-head |
| Selective regression [Zaoui2020RegressionReject; Noskov2024SelectiveNonparametric; Feng2025ReliableTimeSeries] | General regression/forecasting, not interval survival | Assumption-specific splits | Reject option or novelty/ambiguity scores | Conceptual precedents; battery interval implementation remains future work |

## 2. Questions and estimands

The historical question was whether a selective early-cycle pipeline transported between
two complete source families. Its primary point metrics used observed threshold events
and therefore excluded right-censored rows.

The current question is narrower and prior to model efficacy:

> Can a source family provide a reproducible, observation-defined capacity-threshold
> crossing interval with a known entry rule, a defensible measurement construct, and a
> traceable identity boundary?

For a current observation-defined endpoint, the event is \(L<T\le R\), where \(L\) is
the last observed coordinate above the frozen threshold and \(R\) is the first observed
coordinate at or below it. A cell without a crossing is right-censored at \(C\), with
\(T>C\). For an exact or confirmed delayed entry \(E\), event and censoring
contributions are

\[
\log\{S(L)-S(R)\}-\log S(E),\qquad
\log S(C)-\log S(E).
\]

The current estimand is **not** a physical L80 unless a source supplies a defensible
mapping from its recorded coordinate and capacity measurement to physical cycle life.
MATR, ISU, and Michigan currently use source-specific observation coordinates and
measurement processes. Consequently, their source-specific results are not combined
into a common NLL ranking.

## 3. Evidence generations and data roles

### 3.1 Historical V1 layer

The historical layer used two development families, MATR A123 fast-charge
(LFP/graphite) and ISU-ILCC (NMC/graphite), under a complete-case endpoint. It had two
source folds and reused those folds for selection and description. Its main findings were:

* the joint ambiguity--domain--uncertainty score was constant in all 20 primary
  landmark--family--seed units, so H1 was not estimable;
* at 100 cycles, the joint score was worse than uncertainty-only for the reported
  selective-risk comparison;
* source-calibrated nominal 90% intervals under-covered the held-out family; and
* perfect accepted-set Jaccard stability was caused by constant scores plus deterministic
  tie-breaking.

These results are labelled V1_HISTORICAL_EXPLORATORY, two-source, complete-case, and
superseded for current endpoint claims. They are not used to assert that the A35R1
interval route is effective.

### 3.2 Current support audits

Table 1 reports the current-generation source-specific support computations. Passing the
support count gate is not the same as passing the measurement-comparability or
model-ready gate.

**Table 1. Current support evidence.**

| Source family | Chemistry | At risk | Interval events | Right censored | Measurement/coordinate status | Current model role |
|---|---|---:|---:|---:|---|---|
| MATR A123 fast-charge | LFP/graphite | 134 | 83 | 51 | dense observation coordinate; schedule/CAR not established | support-only |
| UCONN ISU-ILCC ageing | NMC/graphite | 189 | 174 | 15 | sparse RPT and delayed entry; schedule/CAR not established | support-only |
| Michigan Battery Lab | NMC | 40 | 40 | 0 | dense processed coordinate; schedule/CAR not established | support-only |
| **Current total** | mixed | — | — | — | classes not interchangeable | **comparable=0; model-ready=0** |

MATR and Michigan have interval width one on their recorded observation coordinate,
whereas ISU has a sparse-RPT interval-width median of approximately 118 cycles, a
90th percentile of approximately 357, and a maximum of 741 in the current audit. The
current files do not establish planned schedules or a coarsening-at-random inspection
mechanism. Equal weighting of these families would therefore mix observation-process
precision with predictive performance.

### 3.3 D-drive data boundary and use

The D-drive inventory was not ignored, but each new object was assigned an explicit role.

The historical V1 development release did use two D-drive objects: FastCharge/MATR
and ISU_ILCC_Figshare_v2_raw/ISU. Its package manifests report 134 and 243 p100
analysis rows, with 83/51 and 203/40 observed-event/right-censored counts,
respectively. Those complete-case numbers are labelled `V1_HISTORICAL_EXPLORATORY`
and are superseded for current endpoint claims; they must not be described as “no
D-drive data ever entered training.”

* D:\LFPData\5. Battery Data Set was used in the NASA ordinary-ageing
  observation-sequence diagnostic. Random-walk and ordinary-ageing campaigns remain one
  NASA_AMES_18650 family and are not counted twice.
* The ordinary-ageing diagnostic audited 34 de-duplicated cells. It found 34 total
  records, 8 observation-index risk entries, 4 first crossings (3 confirmed low, with
  one later recovery, and 1 with no next valid observation), and 4 right-censored
  records. The remaining 26 were reference-incomplete, landmark-unavailable, or
  already failed before the diagnostic index. The coordinate is not physical cycle 100.
* D:\LFPData Stanford processed data were used in A50R1/A50R2 as a bounded
  processed-cohort sensitivity. A50R2 retained 181 capacity-only observation-defined
  events and zero right-censored rows. It does not establish a physical cycle axis,
  common measurement construct, or an independent holdout.
* Farasis A56R6/A57 are the most advanced new candidate route but remain support-only:
  A56R6 supplies the grouped-RPT flow above, while A57 shows that the raw Parquet has
  no official cycle field in 123/123 members and no established planned schedule.
  CALCE, Stanford formation, and other D-drive candidates remain excluded, failed, or
  not evaluated under their respective immutable protocols. A directory, byte hash, or
  file count is not a source-family or model-ready increment.
* A52R1/A53R2 then screened five root MATLAB representations with SciPy and
  MATLAB header-only readers. The headers expose two `batch` structs (47 and 2
  entries) and eleven condition-named `table` variables, but no physical-cell,
  row, capacity, endpoint, or follow-up count. A subsequent lineage erratum
  links these exact named files to the existing `MATR_A123_FASTCHARGE` family;
  they are therefore not five new candidates and add zero current evidence.
  The metadata chain is indexed in `reproducibility/A53R2_RESULT_INDEX_20260826.json`
  and `reproducibility/D_LFPDATA_LINEAGE_ERRATUM_R1_20260827.json`. A53R3 is a
  non-current forward engineering candidate that fails closed on empty MATLAB
  metadata and broadens identity/timeout regression coverage; it has not
  re-read the files.

### 3.4 Process-sealed holdout

Tongji remains a process-sealed internal holdout with aggregate qualification exposure.
Individual labels and scores were not opened. It is not external, blinded, or
independent validation. The interval-holdout count is zero.

## 4. Current audit methods

### 4.1 Identity, prefix, and endpoint separation

Every current input row must carry an exact source-family identity and an anonymous
physical-cell key. Prefix rows may contain only positions 1--100 and outcome-free
transformations. Endpoint rows are joined only through a controlled anonymous key.
Duplicate, orphan, missing, or cross-source keys are contract failures, not silent
exclusions.

### 4.2 Observation-defined interval construction

The endpoint constructor records reference-window validity, landmark availability,
pre-landmark crossing, exact or delayed entry, post-entry event, and right censoring as
mutually exclusive flow states. A crossing bracket that straddles a landmark cannot be
placed in the ordinary post-landmark risk set. If entry is confirmed only at a later
inspection, the survival likelihood is conditioned on S(E). Inspection gaps are
reported as part of the observation process, not treated as predictive features.

### 4.3 Source-within diagnostic and metric-contract audit

A47R13 used source-within, cell-wise nested folds and interval-AFT diagnostics after a
chain of post-result engineering corrections. It is not a preregistered confirmation,
LODO result, external validation, or current model-ready computation.

The raw A47R13 aggregate was checked by a separate read-only automated validator in the same repository, without changing it. The validator
requires finite selected penalties, all inner candidate NLLs, all OOF log-probabilities,
paired model--baseline deltas, and exact source identity. It also requires an explicit
reason for any NA model. This audit found unexplained JSON nulls in six MATR/lognormal
inner-selection cells while the parent source--model was marked complete. The raw result
is therefore retained but not used as clean numerical evidence.

A47R14 is the appended post-result correction. Before its run, the implementation was
bound to the protocol, test, environment, and all direct/transitive runner dependencies;
raw prefix and endpoint records were required to carry the exact source-family identity.
The finite-metric gate now inspects every declared initialization objective and gradient,
every inner candidate NLL, every OOF model/baseline log-probability, and each aggregate
NLL/delta. The R14 output records MATR/lognormal as structured NA because the same six
inner NLL cells are not finite, retains finite source-within diagnostics for MATR/weibull,
ISU/lognormal, ISU/weibull, and Michigan/lognormal, and records Michigan/weibull as NA
for its predeclared no-finite-inner-NLL failure. These values are within-family paired
OOF diagnostics only; they are not cross-source rankings or model-ready evidence.

### 4.4 Observation-process mechanism sensitivity

A54 used no project data. It observed the same deterministic exponential latent-lifetime
cohort on a step-1 and step-100 schedule, scored both under the true survival model, and
verified that coarsening dense labels exactly reproduced direct sparse-grid labels. The
step-100 raw interval NLL was mechanically lower because a wider interval contains more
probability mass; this is not improved degradation prediction.

A55R2 then applied the same fixed step-100 rule separately to the already released MATR,
ISU and Michigan development endpoints. The coordinate remained each source's own
numeric remaining-time scale. A55R2 did not read raw capacity, prefix features or Tongji,
and did not fit or score a model. Its purpose was to quantify interval-width and delayed-
entry geometry changes without claiming a common physical inspection schedule.

## 5. Results

### 5.1 Current state is a scientific no-go, not a missing file

The current source gate is a set of unique family IDs, not a count of attempts:

| Quantity | Current value | Meaning |
|---|---:|---|
| Unique support-qualified families | 4 | MATR, ISU, Michigan, SDU; support only |
| Current comparable development families | 0 | A44R2 blocked interchangeability |
| Corrected model-ready development families | 0 | no frozen pooled/LODO input |
| Interval holdout families | 0 | Tongji individual truth not opened |
| Current V2 LODO / strong-baseline score | none | not executed under a valid current lock |

Repeated A35R1/MATR/ISU/Michigan runs are attempts on the same family IDs and do not
create independent data families.

### 5.2 D-drive diagnostic findings

The NASA ordinary-ageing flow is explicitly a diagnostic:

\[
34\ \text{total}\rightarrow 8\ \text{observation-index risk entries}
\rightarrow 4\ \text{first crossings}+4\ \text{right censored}.
\]

Among the four first crossings, three were confirmed low at the next valid observation
(one later recovered) and one had no next valid observation. The last category is
persistence-unconfirmed, not a biological claim of non-persistence. Reference
incompleteness and missing landmark observations account for the remaining 26 cells.

The Stanford processed-181 capacity-only sensitivity has a different limitation:
181/181 were retained as observation-defined events and 0/181 were right-censored, but
the processed coordinate is not demonstrated to be physical cycle number. The run
therefore contributes zero current support, comparable, model-ready, or holdout
increment.

### 5.3 A47R13 metric-audit result

The separate read-only automated validator outcome is failed_contract, not zero
performance and not a scientific gate failure. It is a validator in the same repository,
not an external or third-party independent review. The null inner NLL is a
serialization/metric-contract defect.
It prevents clean interpretation of the otherwise source-within OOF numbers. All
A47R7--A47R13 attempts remain in the version lineage, and A47R13 remains a
post-result exploratory diagnostic.

### 5.4 A47R14 finite-metric correction

A47R14 is a forward, post-result correction and is not a preregistered efficacy
experiment. Its complete output is bound to a new run ID and keeps the current A44R2
state unchanged. The source-by-model statuses are:

| Source | Lognormal interval AFT | Weibull interval AFT | Interpretation |
|---|---|---|---|
| MATR | NA: six unexplained inner-NLL cells | complete, ΔNLL = −0.5461 | source-within diagnostic; no clean paired lognormal result |
| ISU | complete, ΔNLL = −0.7905 | complete, ΔNLL = −0.7564 | source-within diagnostic only |
| Michigan | complete, ΔNLL = +0.1732 | NA: no finite inner NLL | source-within diagnostic only |

The finite values are reported only within each source and endpoint construction. The
R14 result does not establish a common time scale, common measurement construct, source-
family transport, external validation, or a selective deployment benefit. Its canonical
boundary and audit files, rather than the reused writer's historical R9 schema label,
govern interpretation.

### 5.5 A51R5 conditional OOF uncertainty diagnostic

A51R5 applies a physical-cell bootstrap to already exposed, frozen OOF prediction rows.
It is a conditional fixed-OOF-row uncertainty interval: the outer folds, fitted models,
feature processing, source membership, and model selection are treated as fixed. It does
not resample source families, refit the algorithm, account for campaign/protocol/batch
clusters, or evaluate a new holdout. The canonical index and bundle audit report this
boundary and bind the parent input and payload hashes. Therefore these intervals are not
algorithmic performance confidence intervals, cross-source guarantees, or significance
evidence; they are supplementary diagnostics only.

### 5.6 Why no cross-source performance table is reported

A44R1/A44R2 found that the current three support families differ in coordinate,
measurement, inspection, and delayed-entry structure. In particular, an interval of
width 1 and an interval of width 118 are not equal information objects. A pooled NLL,
Brier score, or risk--coverage curve would therefore have no single current
estimand. Reporting a ranking would be more misleading than reporting no ranking.

### 5.7 Observation-process sensitivity result

The A54 true-model NLL was 6.4689 on the step-1 schedule and 2.0975 on the
step-100 schedule, a difference of -4.3714 caused by interval probability-mass
accumulation. Coarsened-dense and directly observed step-100 labels had identical NLL.
This synthetic result demonstrates a scoring mechanism; it is not a battery efficacy
result.

For the released development endpoints, the median event interval changed from 1 to 100
on MATR, from 118 to 200 on ISU, and from 1 to 100 on Michigan. One of 189 ISU at-risk
rows had no step-100 grid visit after delayed entry and therefore remained in the raw ITT
flow but was explicitly coarsening-nonevaluable; four ISU event intervals changed to the
`L<E<R` delayed-entry branch. These are within-source numeric sensitivities. They do not
make observation order, raw-cycle RPT coordinates and processed-cycle coordinates
physically exchangeable.

## 6. Discussion

The current evidence changes the scientific question from “which model wins?” to “what
must be true before a model comparison is meaningful?” Three requirements are
non-negotiable.

First, the event must be defined against a measurement and coordinate that can be
explained. The current endpoint is an observation-defined capacity-threshold crossing.
It should not be relabelled as physical L80 when RPT cadence, routine discharge,
reference capacity, or cycle coordinate differs.

Second, sparse inspection creates delayed entry and information about the observation
process. Conditioning on survival until a first post-landmark RPT requires an S(E)
term. A source-family equal weight cannot repair a biased risk set or an informative
inspection schedule.

Third, a selective risk score must be identifiable before it is evaluated. The
historical constant-score finding demonstrates why deterministic tie-breaking is not
evidence of stable risk ordering. The A47R13 finite-metric audit demonstrates the
complementary requirement that numerical non-estimability be explicit rather than
silently serialized as null.

These requirements also explain the limited interpretation of the D-drive data. The
NASA directory supplied useful, outcome-aware diagnostics while remaining one
prior-exposed family. The Stanford processed archive supplied a sensitivity to a
capacity-only parsing rule, not a new physical LFP validation cohort. File count and
byte custody establish provenance; they do not establish measurement equivalence or
external validity.

### 6.1 Planned efficacy benchmark

The next efficacy study should be a new, forward-frozen protocol rather than a
reselection of the current source roles. It should contain at least four comparable
development families and two truly unseen holdouts (the 4+2 design gate). Before any
endpoint or holdout result is read, it should lock:

1. source-level estimand and measurement/coordinate harmonization;
2. exact prefix feature columns, transformations, and missing-value behavior;
3. delayed-entry interval likelihood and a mathematically valid interval-censored
   survival baseline;
4. group-aware nested splits at the highest identifiable campaign/protocol/batch level;
5. a common, outcome-free time grid or a source-specific model with a declared
   aggregation rule;
6. strong battery baselines, including the Severson Delta-Q(V) representation,
   BatteryLife/CyclePatch, BatLiNet where execution rights permit, and survival
   baselines under the same endpoint;
7. family-level uncertainty intervals, worst-family harm, and a predeclared
   rejection-cost matrix; and
8. a rule that every non-estimable source--model unit is reported as NA with a
   failure stage, rather than filtered from a favorable summary.

Until these conditions are met, the correct output is a bounded development audit and
not a claim of algorithmic superiority.

## 7. Limitations

The current study has no valid model-ready source family under its corrected
measurement-comparability gate. The historical V1 layer has only two source families,
confounds chemistry with source, and uses a complete-case primary point metric. The
current support audits do not establish planned inspection schedules or
coarsening-at-random. The D-drive NASA and Stanford objects are prior-exposed
development diagnostics, not independent holdouts. The A47R13 OOF diagnostics fail a
critical finite-metric audit. These are limitations of evidence, not reasons to invent a
positive result.

## 8. Conclusions

LifeTwin currently provides an auditable answer to when early-cycle lifetime prediction
should not be promoted to a cross-source claim. The corrected source audits show that
MATR, ISU, and Michigan can support source-specific observation-defined interval
descriptions, but their measurement and inspection processes are not yet interchangeable.
D:\LFPData FastCharge/MATR and ISU raw entered historical V1 development training/LODO;
later D-drive access was bounded to NASA and Stanford diagnostics, without creating a
new comparable family or holdout. A47R13 provides a useful source-within diagnostic
only after its null inner NLL is treated as a contract failure.

The project therefore has a reproducible negative boundary, not a Q1-ready efficacy
result. The historical V1 D-drive training layer and later bounded diagnostics are
separate evidence generations; neither makes the current V2 route model-ready. The
next decisive evidence is a forward-frozen, measurement-comparable
multi-family benchmark with valid interval-censored baselines, nested source-level
evaluation, uncertainty and refusal costs, and an actually unseen holdout.

## Data and code availability

The current evidence map is
research/early_cycle_shift/reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json.
The current comparator matrix is
research/early_cycle_shift/manuscript/DIRECT_COMPETITOR_MATRIX_V2_20260826.csv.
The current state remains A44R2 and is resolved through the source, execution, research,
and protocol pointers under research/early_cycle_shift/q1_v2_outputs/. The D-drive
boundary and historical-use correction are documented in the append-only current files
research/early_cycle_shift/reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R5_20260827.md,
research/early_cycle_shift/reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V3_20260827.md,
and the root-file lineage erratum
research/early_cycle_shift/reproducibility/D_LFPDATA_LINEAGE_ERRATUM_R1_20260827.md
(earlier D_LFPDATA boundary files remain historical context).
A56R6 and A57 are indexed by
research/early_cycle_shift/reproducibility/FARASIS_A56_A56R6_RESULT_INDEX_20260827.json
and research/early_cycle_shift/reproducibility/FARASIS_A57_RESULT_INDEX_20260827.json;
these are bounded support/coordinate audits, not current efficacy results.
A47R13's raw output is immutable; its canonical interpretation and finite-metric audit
are in research/early_cycle_shift/reproducibility/A47R13_CANONICAL_DIAGNOSTIC_REPORT_20260826.md
and research/early_cycle_shift/reproducibility/A47R13_NUMERIC_RESULT_AUDIT_20260826.md;
metric interpretation is governed by
research/early_cycle_shift/reproducibility/A47R13_RESULT_BOUNDARY_ERRATUM_20260826.json.
The appended A47R14 source-within correction is indexed by
research/early_cycle_shift/reproducibility/A47R14_RESULT_INDEX_20260826.json, with its
finite-metric audit and boundary notice in the same reproducibility directory. A47R14
does not supersede the A44R2 current state and is not a cross-source performance claim.
The A51R5 conditional fixed-OOF-row bootstrap diagnostic is indexed by
research/early_cycle_shift/reproducibility/A51R5_RESULT_INDEX_R3_20260826.json; it is
supplementary source-within uncertainty only and does not change current evidence.
The 2026-08-26 robustness replay is an append-only failed reproduction, not a new
result; its current interpretation pointer is
`reproducibility/FORMAL_ROBUSTNESS_REPLAY_FAILURE_CURRENT_POINTER.json`.
The immutable 2026-08-23 `robustness_v1` payload was not overwritten, and the
legacy same-directory CLI target is now deprecated/fail-fast.
The current explanatory addendum is
research/early_cycle_shift/reproducibility/POST_A44R2_DIAGNOSTIC_EVIDENCE_ADDENDUM_R5_20260827.md/.json;
earlier addenda remain immutable historical layers. A54 is indexed by
research/early_cycle_shift/reproducibility/A54_SYNTHETIC_INSPECTION_SCHEDULE_RESULT_INDEX_20260827.json,
and A55R2 by
research/early_cycle_shift/reproducibility/A55R2_SOURCE_SPECIFIC_COARSENING_RESULT_INDEX_20260827.json.
Raw public data, private custody material, individual endpoint rows, and Tongji truth
are not redistributed. The current release-candidate pointer is
`reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json`; its locally archived R4
manifest has verified byte/path and ZIP-member integrity, while clean-clone replay
remains `not_run`. The candidate is not published and a citable archive DOI is still
required before submission.

## Evidence labels used in this manuscript

* **Verified fact:** directly reproduced from a frozen machine-readable artifact.
* **Exploratory result:** a post-result or source-within diagnostic with its role stated.
* **Inference:** a mechanism suggested by the evidence, not experimentally identified.
* **Future validation:** a proposed enterprise or holdout route, not a completed feature.

## References

1. Severson, K. A. et al. Data-driven prediction of battery cycle life before capacity degradation. *Nature Energy* 4, 383--391 (2019). DOI: [10.1038/s41560-019-0356-8](https://doi.org/10.1038/s41560-019-0356-8).
2. Attia, P. M., Severson, K. A. & Witmer, J. D. Statistical Learning for Accurate and Interpretable Battery Lifetime Prediction. *J. Electrochem. Soc.* 168, 090547 (2021). DOI: [10.1149/1945-7111/ac2704](https://doi.org/10.1149/1945-7111/ac2704).
3. Li, T. et al. Predicting battery lifetime under varying usage conditions from early aging data. *Cell Reports Physical Science* 5, 101891 (2024). DOI: [10.1016/j.xcrp.2024.101891](https://doi.org/10.1016/j.xcrp.2024.101891).
4. Zhang, H. et al. BatteryML: An Open-source Platform for Machine Learning on Battery Degradation. *ICLR* (2024). [arXiv:2310.14714](https://arxiv.org/abs/2310.14714).
5. Tan, R. et al. BatteryLife: A Comprehensive Dataset and Benchmark for Battery Life Prediction. *KDD* (2025), 5789--5800. DOI: [10.1145/3711896.3737372](https://doi.org/10.1145/3711896.3737372).
6. Zhang, H. et al. Battery lifetime prediction across diverse ageing conditions with inter-cell deep learning. *Nature Machine Intelligence* 7, 270--277 (2025). DOI: [10.1038/s42256-024-00972-x](https://doi.org/10.1038/s42256-024-00972-x).
7. Zou, Y., Zhang, Y. & Lv, K. Retrieval-Augmented Degradation Priors for Data-Efficient Early Lithium-Ion Battery Lifetime Prediction. *Batteries* 12, 284 (2026). DOI: [10.3390/batteries12080284](https://doi.org/10.3390/batteries12080284).
8. Liu, M. et al. Toward Reliable Battery Life Prediction: A Hybrid Data-Driven Framework with Uncertainty Quantification. *Energy Engineering* 123(8), 15 (2026). DOI: [10.32604/ee.2026.074783](https://doi.org/10.32604/ee.2026.074783).
9. Zhang, Y. et al. A meta-learning framework for battery lifetime prediction across unseen operating conditions. *Energy Storage Materials* 90, 105296 (2026). DOI: [10.1016/j.ensm.2026.105296](https://doi.org/10.1016/j.ensm.2026.105296).
10. Zhang, L. et al. Cross-dataset battery life forecasting with time-series foundation models: From zero-shot to prefix-adapted. *Energy and AI* 25, 100771 (2026). DOI: [10.1016/j.egyai.2026.100771](https://doi.org/10.1016/j.egyai.2026.100771).
11. Zhang, J. et al. Discovery learning predicts battery cycle life from minimal experiments. *Nature* 650, 110--115 (2026). DOI: [10.1038/s41586-025-09951-7](https://doi.org/10.1038/s41586-025-09951-7).
12. Attia, P. M., Weng, A. & Chueh, W. C. Limits of electrochemical data for predicting battery lifetime and failure. *Joule* 10, 102423 (2026). DOI: [10.1016/j.joule.2026.102423](https://doi.org/10.1016/j.joule.2026.102423).
13. Zaoui, A., Denis, C. & Hebiri, M. Regression with reject option and application to kNN. *NeurIPS* 33 (2020).
14. Noskov, F., Fishkov, A. & Panov, M. Selective Nonparametric Regression via Testing. *ACML* 222, 1023--1038 (2024).
15. Feng, N. et al. Towards Reliable Time Series Forecasting under Future Uncertainty: Ambiguity and Novelty Rejection Mechanisms. arXiv:2503.19656 (2025). Preprint; final publication status is not assumed.

Full BibTeX records and DOI links are maintained in
research/early_cycle_shift/literature/references.bib. The direct-comparator citation
map is in research/early_cycle_shift/manuscript/DIRECT_COMPETITOR_CITATION_MAP_V2_20260826.csv.
No competitor row is used to imply a quantitative head-to-head result that was not
executed under the current lock.
