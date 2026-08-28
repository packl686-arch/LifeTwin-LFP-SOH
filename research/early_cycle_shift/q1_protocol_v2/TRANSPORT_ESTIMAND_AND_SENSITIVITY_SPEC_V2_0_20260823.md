# Source transport estimand and sensitivity specification V2.0

**Timing:** design clarification written after the V1 two-source result and
Michigan development qualification, but before XJTU or Stanford numeric outcome
access and before any V2 model training.  
**Role:** prospective design and planning sensitivity; it is not a retrospective
upgrade of V1 evidence and not a battery experiment result.

## Why an average is insufficient

Let `d_j` be the p100 right-censored log-loss difference for source family `j`,
candidate minus prespecified comparator. Negative values favour the candidate.
An average below zero can coexist with serious harm in a subset of laboratories.
Deployment therefore needs a distribution of family effects, not only one mean.

## Frozen estimand map

| Quantity | Estimand population | Estimator and interval | Decision use |
|---|---|---|---|
| Mean family effect | finite frozen registry of protocol-eligible public families | unweighted family mean; source-level interval | average benefit |
| Benefit probability | observed registry; broader future sources only as sensitivity | empirical fraction plus hierarchical normal, Student-t, skewed, and contamination sensitivities | consistency |
| Harm probability | same, with harm defined as `d_j > +0.05` nats | empirical count with Jeffreys upper bound plus distributional sensitivity | deployment protection |
| 90th-percentile effect | same | empirical quantile and leave-one-family sensitivity | bad-tail performance |
| Worst observed effect | observed registry only | exact maximum | prevents averaging away harm |
| New-family prediction interval | explicitly declared transport-sensitivity population | random-effects prediction interval under normal, heavy-tail, skew, rare-harm, and unequal-SE scenarios | uncertainty for a new family |

The public datasets are a convenience registry, not a probability sample from
all future laboratories. Accordingly, the finite-registry estimands are primary.
Any superpopulation statement is labelled a transport sensitivity and lists the
assumed family-effect distribution.

## Selection and multiplicity

Model, hyperparameter, score, and threshold selection occurs only inside the
development-family loop. The selected procedure is evaluated on fresh outer
families. Inner scores are never reused as outer evidence. Planning simulations
must report the probability of selecting the truly best candidate, inner
selection optimism, and fresh-outer estimation error.

The p100 candidate-versus-prespecified-comparator contrast is the single primary
test. If four contrasts are promoted to confirmatory status, a Bonferroni/Holm
sensitivity is reported; exploratory matrices remain descriptive. Seeds are
algorithmic repetitions, never source-family replicates.

## Population-success rule

A general source-population success claim requires all of the following:

1. the mean-effect interval is wholly favourable;
2. the upper end of the new-family prediction interval is at most +0.05 nats;
3. the 95% upper bound for harmful-family probability is below 0.10; and
4. no primary holdout has an observed effect above +0.05 nats.

Failure or imprecision of any item is retained. The source-count or harm
threshold is not relaxed after seeing results. Passing the workflow minimum of
four development and two holdout families does not guarantee that these
population quantities will be precise.

## Planning scenarios

`scripts/simulate_source_transport_estimands_v2.py` evaluates 5, 8, 10, and 20
independent evaluation families; between-family SD 0.05 and 0.10; normal,
Student-t(3), positive-skew, and rare-harm-mixture effects; equal and unequal
within-family standard errors; a single primary test and a four-comparison
multiplicity sensitivity. A separate nested-selection simulation uses fresh
outer families after selecting among four candidates on development families.

Every output is labelled planning-only. The simulation reads no battery row,
does not open Tongji input or truth, and cannot improve the study's empirical
evidence grade.

