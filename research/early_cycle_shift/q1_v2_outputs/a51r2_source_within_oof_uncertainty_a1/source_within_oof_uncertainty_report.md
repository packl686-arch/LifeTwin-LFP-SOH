# A51R2 source-within OOF uncertainty addendum

Status: **completed exploratory diagnostic; post-result; no current-state effect**.

This addendum re-aggregates already frozen paired OOF rows from A47R14. It does not refit a model, access D:/LFPData or Tongji, create a holdout, or rank different source families. Because campaign/protocol/batch identifiers are not available in the parent OOF rows, the uncertainty interval is a physical-cell bootstrap and is explicitly a source-within diagnostic rather than a claim of independent cluster-level generalisation.

The estimand is `delta_nll = model_nll - baseline_nll`; negative values favour the model. NLLs are row-pooled over the same paired OOF cells. The 95% interval is the linear-percentile interval from 2,000 bootstrap replicates with seed 20260826. Non-complete parent units remain structured NA and are not ranked.

| Source / model | OOF cells | Model NLL | Baseline NLL | Delta NLL (95% cell-bootstrap CI) | Model-better fraction |
|---|---:|---:|---:|---:|---:|
| MATR / lognormal | 0 | NA (critical metric is not finite: folds[1].model.inner_nll_by_penalty['1.0']) | NA | NA | NA |
| MATR / weibull | 134 | 4.3945837815 | 4.9407173192 | -0.5461335377 [-0.7811313255, -0.2222427267] | 0.8432835821 |
| UCONN_ISU_ILCC_AGINGlognormal | 189 | 2.2752003385 | 3.0656671677 | -0.7904668291 [-0.9337699353, -0.6369973721] | 0.8941798942 |
| UCONN_ISU_ILCC_AGINGweibull | 189 | 2.2746823091 | 3.0310815768 | -0.7563992677 [-0.8759571517, -0.6316877107] | 0.8730158730 |
| MICHIGAN_BATTERY_LAB_NMClognormal | 40 | 5.7950903292 | 5.6219160770 | 0.1731742522 [0.0425221976, 0.3387584826] | 0.4250000000 |
| MICHIGAN_BATTERY_LAB_NMCweibull | 0 | NA (A47R7ContractError: no finite inner NLL) | NA | NA | NA |

These intervals describe paired OOF rows within each already exposed source and model unit. They are not cross-source rankings: the A49 observation-process audit found different coordinate and inspection mechanisms (including sparse ISU RPT intervals), and the current A44R2 state therefore remains `current_comparable=0`, `model_ready=0`, `interval_holdout=0`. The addendum does not change any source-family count or training authorization.

A51R2 is the canonical interpretation. A51 and A51R1 are retained as immutable superseded attempts; A51R1's human-readable report had a direction-label mismatch, while the underlying parent OOF rows were unchanged.
