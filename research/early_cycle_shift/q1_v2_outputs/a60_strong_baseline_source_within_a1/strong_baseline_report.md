# A60 strong survival-baseline source-within diagnostic

Post-result, development-only diagnostic. Log-normal and Weibull interval AFT results are comparable only within each source and endpoint release; no pooled, LODO, holdout, external-validation, or current model-ready claim is allowed.

| Source | Rows | Events | Censored | Distribution | Trajectory NLL | Early10 NLL | Intercept NLL | Trajectory−Early10 | Trajectory−Intercept |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MATR_A123_FASTCHARGE | 134 | 83 | 51 | lognormal | 4.25133560093 | 4.37091815959 | 4.89225267136 | -0.119582558661 | -0.640917070429 |
| MATR_A123_FASTCHARGE | 134 | 83 | 51 | weibull | 4.69962155379 | 4.31326519788 | 4.94654967024 | 0.386356355901 | -0.246928116455 |
| MICHIGAN_BATTERY_LAB_NMC | 40 | 40 | 0 | lognormal | 5.67903821399 | 5.72077471477 | 5.59118905377 | -0.0417365007737 | 0.0878491602228 |
| MICHIGAN_BATTERY_LAB_NMC | 40 | 40 | 0 | weibull | 5.59657980515 | 5.66649242847 | 5.44667238477 | -0.0699126233217 | 0.149907420372 |
| UCONN_ISU_ILCC_AGING | 189 | 174 | 15 | lognormal | 2.24649104801 | 2.27455597963 | 3.06800431854 | -0.0280649316207 | -0.821513270537 |
| UCONN_ISU_ILCC_AGING | 189 | 174 | 15 | weibull | 2.26053380527 | 2.25768295654 | 3.03392628101 | 0.00285084873656 | -0.773392475736 |

Negative delta NLL favours the trajectory model within a source. Absolute NLL values are not cross-source rankings.

Scientific increments remain source=0, comparable=0, model-ready=0, holdout=0; current pointer remains A44R2.
