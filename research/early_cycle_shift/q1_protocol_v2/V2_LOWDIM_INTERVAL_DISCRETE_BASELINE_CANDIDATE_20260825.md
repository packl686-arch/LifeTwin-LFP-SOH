# LifeTwin V2 low-dimensional interval-discrete baseline candidate

**Created:** 2026-08-25 02:38:24 CST  
**Status:** forward candidate for synthetic validation only; not effective and
not an endpoint, model-performance, strong-baseline, or JCR-Q1 result.

## Why this forward candidate exists

The earlier
`V2_OUTCOME_FREE_DISCRETE_TIME_GRID_CANDIDATE_20260825` remains unchanged. Its
coordinates 1 through 10,000 now have one deliberately narrow interpretation:
they are the **outcome-free coordinate support** on which `E/L/R/C` can be
represented. They do not justify estimating 10,000 independent baseline
hazard intercepts. The existing one-alpha-per-coordinate engineering model is
therefore not eligible for the future primary analysis under this candidate.

This correction was written before any corrected V2 endpoint family became
model-ready and before any V2 model, strong baseline, holdout prediction, or
score existed. No real endpoint row was read to select the basis.

## Frozen low-dimensional baseline

The candidate uses eight piecewise-constant logit-hazard parameters with
outcome-free segment ends at 50, 100, 200, 400, 800, 1,600, 3,200, and 10,000
remaining observation-coordinate units. At most four prefix covariates are
permitted, so the total fitted parameter count cannot exceed 12. The basis
hash is
`69aff4db8244fbe321e5763d0f3cc5dbed12721eca1aa952a265056d9559e0ec`.
Changing outer-family or holdout event, censoring, entry, or maximum-follow-up
coordinates cannot alter these segments or this hash.

The baseline carries a first-difference (random-walk) penalty plus a small
centered ridge. The only smoothness candidates are 0.01, 0.1, and 1.0. A future
effective runner may choose among them only within inner training source
families. Outer-family endpoints and process-sealed holdouts cannot choose the
penalty. This file does not authorize that selection or any real-data fit.

## Statistical contract

Delayed entry is retained exactly. An interval event contributes
`[S(L)-S(R)]/S(E)` and a right-censored observation contributes `S(C)/S(E)`.
Source families receive equal total training weight; a source identifier is
never a predictor. All primary candidate/comparator pairs would have to share
the same coordinate support and outer rows.

The implementation has fixed limits of 512 rows, four features, 12 total
parameters, five deterministic starts, 500 optimizer iterations and 2,000
function evaluations per start. Its diagnostic reports the penalized Hessian,
unpenalized information rank, effective degrees of freedom, events per
effective degree of freedom, boundary hits, and between-start prediction
agreement. A positive penalized Hessian is explicitly not presented as proof
that the unpenalized data likelihood is fully identifiable.

## Synthetic validation and evidence boundary

Only generated fixtures at sample sizes 40, 135, and 251 may be used now. They
must cover parameter/prediction recovery, differing delayed-entry schedules,
no-event tail segments, fixed-basis hash invariance, numerical information
diagnostics, multiple-start agreement, and parameter boundaries. The code
requires the literal evidence role `synthetic_validation_only` and fails closed
for any other role.

Passing those tests would show only that the proposed low-dimensional
engineering baseline behaves coherently on controlled examples. It would not
establish battery-science validity, cross-source comparability, model
performance, or holdout confirmation. Corrected model-ready development
families and interval holdouts both remain zero; JCR Q1 readiness has not been
reached.
