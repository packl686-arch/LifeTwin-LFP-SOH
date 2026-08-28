# A51R1 source-within OOF uncertainty addendum

Status: **completed exploratory diagnostic; post-result; no current-state effect**.

This addendum re-aggregates the already frozen paired OOF rows from A47R14. It
does not refit a model, access D:/LFPData or Tongji, create a holdout, or rank
different source families. Because campaign/protocol/batch identifiers are not
available in the parent OOF rows, the uncertainty interval is a physical-cell
bootstrap and is explicitly a source-within diagnostic rather than a claim of
independent cluster-level generalisation.

The estimand is `delta_nll = model_nll - baseline_nll`, where negative values
favour the model. NLLs are row-pooled over the same paired OOF cells. The 95%
interval is the linear-percentile interval from 2,000 bootstrap replicates with
seed 20260826. Non-complete parent units remain structured NA and are not
ranked.

| Source / model | OOF cells | Model NLL | Baseline NLL | Delta NLL (95% cell-bootstrap CI) | Model-better fraction |
|---|---:|---:|---:|---:|---:|
| MATR / lognormal | 0 | NA (parent finite-metric audit failure) | NA | NA | NA |
| MATR / Weibull | 134 | 4.3946 | 4.9407 | -0.5461 [-0.7811, -0.2222] | 0.1567 |
| ISU / lognormal | 189 | 2.2752 | 3.0657 | -0.7905 [-0.9338, -0.6370] | 0.1005 |
| ISU / Weibull | 189 | 2.2747 | 3.0311 | -0.7564 [-0.8760, -0.6317] | 0.1217 |
| Michigan / lognormal | 40 | 5.7951 | 5.6219 | 0.1732 [0.0425, 0.3388] | 0.5750 |
| Michigan / Weibull | 0 | NA (parent no finite inner NLL) | NA | NA | NA |

These intervals describe the paired OOF rows within each already exposed source
and model unit. They are not cross-source rankings: the A49 observation-process
audit found different coordinate and inspection mechanisms (including sparse
ISU RPT intervals), and the current A44R2 state therefore remains
`current_comparable=0`, `model_ready=0`, `interval_holdout=0`. The addendum
does not change any source-family count or training authorization.

The earlier A51 directory is retained as an immutable superseded engineering
attempt because its first protocol had an incorrect sign description for the
`model_better_fraction` field. A51R1 is the canonical interpretation for this
addendum.
