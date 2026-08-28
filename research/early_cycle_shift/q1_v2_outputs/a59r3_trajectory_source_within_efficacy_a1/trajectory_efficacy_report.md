# A59R3 trajectory diagnostic (complete prefixes only)

A59R3 is a post-result development-only source-within-family diagnostic. Incomplete prefixes are explicit outcome-free exclusions; no source, comparable, model-ready, holdout, pooled, LODO, or external-validation claim is permitted.

| Source | Prefix total | Complete prefix | Incomplete excluded | Fit rows | Events | Censored | Trajectory NLL | Early10 NLL | Intercept NLL | Trajectory−Intercept |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MATR_A123_FASTCHARGE | 135 | 134 | 1 | 134 | 83 | 51 | 4.25133560093 | 4.37091815959 | 4.89225267136 | -0.640917070429 |
| MICHIGAN_BATTERY_LAB_NMC | 40 | 40 | 0 | 40 | 40 | 0 | 5.67903821399 | 5.72077471477 | 5.59118905377 | 0.0878491602228 |
| UCONN_ISU_ILCC_AGING | 251 | 247 | 4 | 189 | 174 | 15 | 2.24649104801 | 2.27455597963 | 3.06800431854 | -0.821513270537 |

Negative delta NLL favours trajectory only within a source and endpoint release. Absolute NLL values cannot be ranked across sources because observation schedules and measurement constructions differ.

Scientific increments remain source=0, comparable=0, model-ready=0, holdout=0; current pointer remains A44R2.
