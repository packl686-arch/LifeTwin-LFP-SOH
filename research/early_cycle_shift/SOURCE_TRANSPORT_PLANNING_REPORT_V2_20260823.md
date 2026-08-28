# Source-level transport and nested-selection planning report V2

**Date:** 2026-08-23  
**Status:** completed deterministic planning simulation; not empirical battery
evidence  
**Canonical output:**
`q1_v2_outputs/source_transport_planning_v2_a1/`  
**Manifest SHA-256:**
`b9e6dfdb7ad1ce37813ad2b6943a5bdb1023a7cb202b60835047b5e00b1ef07c`

## Plain-language finding

Having several datasets is necessary, but it does not automatically make a
claim about a future laboratory precise. A method can look better on average
and still be harmful for an important minority of source families. Model
selection on only a few development families can also choose the wrong method
and make its inner score look much better than its true transport performance.

This planning simulation therefore evaluates six quantities together: mean
family effect, probability of benefit, probability of clinically relevant harm,
90th-percentile effect, worst observed family, and a prediction interval for a
new family. It also separates inner development selection from fresh outer-
family evaluation.

## Representative transport scenario

The illustrative effect is candidate minus comparator with a true family mean
of -0.03 nats, between-family SD 0.05, unequal within-family SE averaging 0.02,
and normal family effects. Negative values favour the candidate.

| Independent evaluation families | Mean 95% CI half-width | Mean upper end of new-family PI | Mean 95% upper bound for harmful-family probability | P(all population-success rules pass) |
|---:|---:|---:|---:|---:|
| 5 | 0.0658 | 0.1122 | 0.3956 | 0.000 |
| 8 | 0.0450 | 0.0894 | 0.3099 | 0.000 |
| 20 | 0.0259 | 0.0761 | 0.2088 | 0.111 |

In this scenario the underlying benefit probability is about 0.726, but the
underlying probability of a family effect worse than +0.05 is still about
0.055. Even 20 families often cannot establish the deliberately strict
population-success rule. This does not mean that 20 is a universal required
sample size. It means that the current 7--8-family publication target is a
workflow and replication target, not permission to make a precise universal
deployment claim.

Heavy-tailed, positively skewed, rare-harm-mixture, unequal-SE, and four-
comparison scenarios are retained in the machine-readable table. Prediction-
interval coverage deteriorates under distribution misspecification, which is
why the final analysis must show distributional sensitivities rather than one
normal random-effects number.

## Nested-selection finding

With four candidate methods having true mean effects -0.03, -0.02, -0.01, and
0.00; four development families; between-family SD 0.05; and within-family SE
0.02, the inner loop selected the truly best candidate in only 45.97% of 10,000
planning replicates. Its selected inner estimate was optimistic by -0.02498
nats on average. A fresh five-family outer evaluation was approximately
unbiased (mean error +0.00010), but its 95% interval lay wholly below zero in
only 11.53% of replicates.

The implication is methodological: the project must evaluate the *whole frozen
selection procedure* on fresh outer families. Reusing the inner winner's score
would substantially overstate performance. Prespecifying p100 and one primary
comparator is more valuable than searching a larger configuration grid.

## Reproducibility and evidence boundary

The generator produced 128 transport scenarios and 32 nested-selection
scenarios. Three targeted tests passed. A second build outside the repository
reproduced all four canonical files byte for byte, including the manifest.

No battery row or new numeric source outcome was read. Tongji input, individual
truth, and score stayed closed. The simulation is design planning only; it does
not raise the evidence grade of V1 or authorize V2 training.

