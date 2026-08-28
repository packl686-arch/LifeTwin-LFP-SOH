# A46 source-within-family interval diagnostic

This is a development-only, source-within-family diagnostic. It is not pooled, LODO, holdout, external-validation, model-ready, or Q1 evidence.

| source family | at risk | interval events | right censored | delayed entry | model NLL | intercept-only NLL | delta |
|---|---:|---:|---:|---:|---:|---:|---:|
| MATR_A123_FASTCHARGE | 134 | 83 | 51 | 0 | 4.349943 | 4.907922 | -0.557979 |
| UCONN_ISU_ILCC_AGING | 189 | 174 | 15 | 181 | 2.283550 | 3.076755 | -0.793206 |
| MICHIGAN_BATTERY_LAB_NMC | 40 | 40 | 0 | 0 | 5.625940 | 5.528450 | 0.097490 |

Interpretation: negative delta means lower (better) outer interval NLL than the intercept-only comparator within that source family. The source-specific inspection process and measurement constructs remain non-interchangeable under A44R2; no pooled claim is authorized.

Feature rows use positions 1–10 only. Endpoint rows are primary_80 A35R1 development-only outputs. Every input file hash is recorded in aggregate_diagnostic.json.
