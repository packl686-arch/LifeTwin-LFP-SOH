# A54 synthetic inspection-schedule result index

A54/A1 completed as a data-independent mechanism diagnostic. It did not read
project battery data or Tongji, did not train a model, and does not change the
current A44R2 scientific state (`comparable=0`, `model-ready=0`, interval
holdout `=0`).

Using the same known exponential survival law and the same 1,000 latent event
times, the dense step-1 schedule produced a mean true-model interval NLL of
`6.468923484548353`; the sparse step-100 schedule produced
`2.097514332174104`. The difference, sparse minus dense, was
`-4.371409152374248`. This lower sparse-schedule NLL is mechanical interval
probability-mass accumulation, not better degradation prediction.

After the dense labels were coarsened to the same predeclared step-100
schedule, every interval/censor label matched the directly sparse observation
and the NLL difference was exactly `0.0`. Therefore raw interval NLL may only
be compared across sources after a common, scientifically meaningful time and
inspection scale has been established.

The read-only validator passed, including three negative tamper tests. This is
synthetic mechanism evidence only: it does not establish CAR, measurement
comparability, real-source performance, LODO, holdout validity, or Q1
readiness.
