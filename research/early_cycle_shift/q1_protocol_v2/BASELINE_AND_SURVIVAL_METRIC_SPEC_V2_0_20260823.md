# Baseline and survival-metric specification V2.0

## 1. Common prediction target

For landmark `p`, retain only cells still at risk at cycle `p`. Let `T` be the
first *observed* qualifying capacity measurement after `p` at or below 80% of the
cell's reference capacity, and let `C` be the last observed qualifying capacity
cycle when no event is observed. The model receives `(Y, delta)`, where
`Y=min(T,C)` and `delta=1[T<=C]`, only for development labels.

Reference capacity is the median of qualifying capacity observations at cycles
1--10, using at least one raw observation and no interpolation. A source with no
compatible pre-landmark reference measurement is excluded before outcome scoring.
Routine capacity and RPT capacity are recorded as different endpoint measurement
classes and reported separately in sensitivity analyses.

Primary landmark: p100. Secondary landmark: p50.

## 2. Primary censoring-aware score

All primary models must output a conditional survival distribution for remaining
cycles `R=T-p`. The primary cell loss is the discrete-time right-censored log
loss on bins learned using development outcomes only:

`loss = -[delta*log(h_b) + sum_{k<b}log(1-h_k) +
          (1-delta)*log(1-h_b)]`,

with the equivalent cumulative-survival form used in code. Probabilities are
clipped only at a frozen numerical epsilon of `1e-12`. Lower is better.

The primary family metric is mean right-censored log loss. The primary source
estimand is the unweighted mean, across independent held-out families, of the
paired candidate-minus-comparator family loss. Cells, protocols, and random seeds
are not treated as independent source replicates.

## 3. Secondary survival scores

- IPCW integrated Brier score over a family-specific support interval selected by
  the frozen rule `G_hat(t)>=0.10` and the 80th percentile of observed follow-up.
- Uno's censoring-adjusted concordance at the same support limit.
- Calibration intercept/slope and observed-versus-predicted event probability at
  development-defined horizons.
- Complete-case MALE only as a sensitivity analysis, never as the primary table.

The integrated Brier score is retained because it is interpretable and widely
used, but it is not described as universally proper under censoring. The
right-censored log score is the primary distributional score.

## 4. Core common-feature baselines

Every method uses the same outer source-family split, endpoint, prefix, and inner
selection budget.

1. Development pooled survival baseline with no target labels.
2. Elastic-net Cox proportional hazards.
3. Weibull AFT.
4. Log-normal AFT.
5. Random survival forest.
6. Gradient-boosted discrete-time survival model.
7. Ridge, Elastic Net, RF, and HGB point models wrapped by a residual survival
   distribution fitted inside inner development folds.
8. Source-normalized empirical-risk minimization.
9. CORAL domain alignment and GroupDRO as two prespecified domain-generalization
   baselines.

If an official implementation cannot run in the locked environment, the method
is marked `not fairly executable`; an approximation may be reported only under a
new descriptive name.

## 5. Rich-curve compatibility track

- Severson `Delta-Q(V)` using the published voltage-overlap definition only when
  cycles and voltage grids are compatible.
- BatteryLife/CyclePatch using the official repository and a pinned release.
- BatLiNet using the official implementation and its required inter-cell inputs.

These methods are compared only on a prespecified compatible-source subset. A
missing field is not silently imputed to make a named method appear runnable.
The common-feature track remains the all-source benchmark.

## 6. Selective-prediction policies

At primary 80% nominal coverage and secondary 90% coverage, compare:

- no rejection;
- matched-coverage random rejection;
- uncertainty-only;
- covariate-support distance;
- ensemble disagreement;
- equal-weight rank-normalized joint score;
- identifiability-gated routing.

The routed policy uses joint score only if it passes all outcome-free gates;
otherwise it falls back in the fixed order uncertainty, support, ensemble, then
no selective decision. Transported source thresholds are primary. Target
unlabelled batch-ranking is a separately labelled secondary scenario.

## 7. Outcome-free identifiability gates

For every scorer, family, landmark, and seed:

- at least `max(10, ceil(0.10*n))` unique score values;
- largest tie group at most 50% of eligible cells;
- effective tie-support fraction at least 0.10;
- transported-threshold target coverage in `[0.65, 0.95]` for the 80% target;
- rejection rate strictly in `[0.05, 0.35]`;
- median cross-seed accepted-set Jaccard at least 0.70;
- median cell decision-flip rate at most 0.20;
- median defined rank correlation across seeds at least 0.60.

An undefined rank statistic is a failure, not zero and not success.

## 8. Outcome-aware evidence gates

At matched coverage, a selective method can be called useful only if:

- mean held-out-family right-censored log loss improves over random rejection by
  at least 0.01 nats per accepted cell;
- mean accepted-set log loss improves over no rejection by at least 0.01 nats;
- the source-level interval for the primary candidate-minus-comparator contrast
  does not cross zero; and
- no eligible primary holdout family has a prespecified catastrophic degradation
  above +0.05 nats.

If the family count is too small for a useful interval, report the effect and
uncertainty without a population-success claim.

