# LifeTwin V2 low-dimensional interval-discrete candidate R1

**Created:** 2026-08-25 02:54:00 CST  
**Status:** forward synthetic-validation candidate only; not effective, not a
real-data model lock, and not scientific or JCR-Q1 evidence.

## Forward correction of v0.1

The 02:38:24 v0.1 candidate is preserved byte-for-byte. Independent synthetic
counterexamples showed that its `identifiability_gate_passed` flag could be
true when a constant predictor or two collinear predictors made the
unpenalized information matrix rank deficient. It could also return survival
predictions through coordinate 10,000 when the training rows stopped at
coordinate 100 and seven baseline segments were supported only by the
penalty. Stable optimizer starts and a positive penalized Hessian did not turn
those data-unidentified directions into empirical evidence.

Accordingly, v0.1 is **rejected for promotion to an identifiable baseline**.
It is not deleted or rewritten. R1 formally limits this discrete-time method
to an engineering sensitivity. The future primary survival models remain
interval Weibull AFT and interval log-normal AFT.

## R1 hard gates

R1 retains the outcome-free eight-segment basis and delayed-entry likelihood
`[S(L)-S(R)]/S(E)` (or `S(C)/S(E)` for right censoring), but adds these gates:

1. At least two source families are required and receive equal total weight.
2. Every feature must have weighted variance of at least `1e-8`; the weighted,
   centered feature design must have full column rank and condition number no
   greater than `1e8`.
3. Each of the eight fixed baseline segments must have at least one at-risk
   row, one exposure unit, and one overlapping interval event. These are
   diagnostic minima, not evidence of strong statistical power.
4. The unpenalized information rank must equal the total number of baseline
   and feature parameters. The pre-existing penalized Hessian, boundary, and
   multi-start prediction checks must also pass.
5. A failed gate publishes no fitted/predictable R1 state. Prediction beyond
   empirically estimable training support fails closed.

The per-segment event count is explicitly an **interval-overlap count**, not an
exact event attribution when an interval spans more than one segment. The
full-rank information check remains necessary to prevent those overlaps from
creating a false support claim.

## Validation and evidence boundary

R1 adds recovery checks at synthetic sample sizes 40 and 135 plus negative
tests for constant features, collinear features, and unsupported tail
segments. The v0.1 lineage hashes and the unchanged A35R1-locked
`interval_discrete_time.py` are checked separately.

No real endpoint row is read by this candidate. Passing synthetic tests would
show only coherent fail-closed engineering behavior. It would not authorize
training, change the current zero corrected model-ready families or zero
interval holdouts, establish a strong baseline, or reach JCR Q1 readiness.
