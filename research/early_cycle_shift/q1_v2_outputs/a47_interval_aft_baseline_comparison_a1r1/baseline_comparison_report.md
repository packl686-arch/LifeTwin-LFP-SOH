# A47 interval AFT baseline comparison

Development-only, source-within-family diagnostic; not pooled, LODO, holdout, model-ready, or Q1 evidence.

|source|model NLL|intercept NLL|delta|
|---|---:|---:|---:|
|MATR_A123_FASTCHARGE|lognormal 4.352526|4.907922|-0.555395|
|MATR_A123_FASTCHARGE|weibull 4.310582|4.956182|-0.645600|
|UCONN_ISU_ILCC_AGING|lognormal 2.283550|3.076755|-0.793205|
|UCONN_ISU_ILCC_AGING|weibull 2.322508|3.038795|-0.716287|
|MICHIGAN_BATTERY_LAB_NMC|lognormal 5.625962|5.528449|0.097513|
|MICHIGAN_BATTERY_LAB_NMC|weibull 5.703178|5.404184|0.298994|

Negative delta means lower outer interval NLL within that source family. A44R2 blocks cross-source pooling because measurement and inspection constructs are not interchangeable.
