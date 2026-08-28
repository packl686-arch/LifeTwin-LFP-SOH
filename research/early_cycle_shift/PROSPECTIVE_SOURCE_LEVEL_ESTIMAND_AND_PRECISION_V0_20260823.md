# Prospective Source-Level Estimand and Precision Sensitivity V0

**Date:** 2026-08-23  
**Status:** prospective design draft; not a frozen new protocol  
**Canonical successful output:** `week20_outputs/source_level_precision_v1_a3/`  
**Evidence role:** planning sensitivity only; not empirical model evidence

## 1. The question in plain language

The current study has only two development source families. Five random seeds do not turn those two laboratories into five independent worlds. The next study therefore needs to ask a source-level question:

> If the method were moved to another independently collected battery source family, how much better or worse would it be than a prespecified comparator on average?

The simulation estimates how uncertain that average remains when only 2, 3, 5, 8, or 10 independent holdout source families are available.

## 2. Prospective estimand

For source family \(j\), let

\[
d_j = M_{j,\mathrm{candidate}} - M_{j,\mathrm{comparator}},
\]

where \(M\) is a prespecified source-family metric such as AURC or risk at 80% coverage. Negative \(d_j\) favours the candidate. The target estimand is

\[
\Delta = E_{j \sim \mathcal{P}_{\mathrm{source}}}(d_j),
\]

the mean difference over a declared population of independent source families. It is not a cell-level estimand and cannot be estimated by treating cells or seeds as independent source replicates.

The future protocol must declare the target source population, primary comparator, primary landmark, primary metric, multiplicity control, and what makes two families independent before outcomes are opened.

## 3. Simulation model

This planning exercise used 20,000 deterministic Monte Carlo replicates per scenario (master seed 20260823):

\[
\theta_j \sim N(\Delta, \tau^2), \qquad
\widehat d_j \sim N(\theta_j, 0.02^2).
\]

- \(\tau\), the between-family standard deviation, was 0.02, 0.05, 0.10, or 0.20.
- The illustrative within-family standard error was fixed at 0.02.
- True mean differences were 0, -0.03, and -0.05.
- Independent holdout-family counts were 2, 3, 5, 8, and 10.
- Each replicate used a two-sided 95% source-level Student-\(t\) interval with \(n_{\mathrm{family}}-1\) degrees of freedom.

These values are scenarios, not estimates from the two current campaigns. The model is intentionally simple and must not be described as a formal sample-size calculation until realistic heterogeneity and within-family errors are estimated from additional eligible sources.

## 4. Main sensitivity result

For a true improvement \(\Delta=-0.03\), the mean 95% interval half-width and the probability that the whole interval lies below zero were:

| Between-family SD | Holdout families | Mean 95% half-width | P(interval entirely below 0) |
|---:|---:|---:|---:|
| 0.05 | 2 | 0.386 | 0.058 |
| 0.05 | 5 | 0.063 | 0.158 |
| 0.05 | 10 | 0.038 | 0.344 |
| 0.10 | 2 | 0.722 | 0.043 |
| 0.10 | 5 | 0.119 | 0.077 |
| 0.10 | 10 | 0.071 | 0.130 |
| 0.20 | 2 | 1.432 | 0.030 |
| 0.20 | 5 | 0.235 | 0.044 |
| 0.20 | 10 | 0.140 | 0.062 |

The very wide two-family interval is a consequence of both heterogeneity and the \(t\) critical value with one degree of freedom. This is exactly why cell bootstrap intervals within the present two campaigns cannot be reinterpreted as source-population inference.

When between-family SD was only 0.02, five holdout families gave a mean half-width near 0.033 and an approximately 0.44 probability of declaring a -0.03 benefit; ten families raised that probability to about 0.85. With SD 0.10 or 0.20, even ten holdout families remained weak for an effect of -0.03.

## 5. Design conclusion

The earlier rule of at least five total families (at least three development and two untouched holdouts) is a **workflow floor**, not evidence that source-level inference will be precise. Two untouched holdouts protect against reusing all development sources, but they ordinarily provide a very wide source-level interval.

The next protocol should therefore:

1. use source family as the outer independent unit;
2. reserve all model and rejection-rule selection for inner development families;
3. prespecify \(p=100\) as primary and \(p=50\) as secondary;
4. perform a blinded design update after obtaining source-level variance estimates, without using holdout outcomes;
5. report each family result, the source-level mean, a source-level interval, and leave-one-family sensitivity;
6. avoid claiming population benefit if the interval is wide even when the cell-level sample is large.

## 6. Reproducibility and boundaries

The canonical A3 package contains 60 scenario rows, a JSON summary, a PNG/SVG/PDF heatmap, and a hash manifest. Attempt A1 failed at GUI figure export. A2 produced correct numerical artifacts, but its SVG/PDF embedded dynamic document metadata and therefore failed byte-for-byte package determinism. A3 fixed only those metadata fields; a second build reproduced all 6/6 file hashes. These attempts remain recorded rather than overwritten.

A3 used no battery-level input at all. It did not open a new family or read Tongji input, outcomes, or scores, and it does not change the scientific evidence grade of the current two-source study.

The Q1 scientific gate therefore remains open. It can pass only after a new prospective protocol is frozen and real independent-family experiments, censoring-aware primary metrics, and fair strong baselines are completed.
