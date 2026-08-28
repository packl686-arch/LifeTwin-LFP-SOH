# V2.1 A5 claim ladder and planning-simulation erratum

This forward version preserves the A4 ladder and corrects its timing record.
At the A4 freeze, the existing transport output contained **128 scenarios**
with family counts **5, 8, 10, and 20** plus **32 nested-selection
scenarios**. The A4 sentence mentioning 30 and 40 families was therefore a
forward plan, not a description of the files then present.

On 2026-08-24, a new, non-overwriting planning-only extension added **64
transport scenarios** with family counts **30 and 40**. The original output
and its manifest remain unchanged. Across the two transport files, the current
planning grid now has **192 scenarios** with family counts
`{5, 8, 10, 20, 30, 40}`; the separate nested-selection grid remains 32.

- Original manifest SHA-256: `b9e6dfdb7ad1ce37813ad2b6943a5bdb1023a7cb202b60835047b5e00b1ef07c`
- 30/40 extension manifest SHA-256: `8a1da2e9b65cf53ab773be51cd2daa0d9ba08803897fbf124d532e17e5302d0b`

Neither file reads battery rows or changes the empirical evidence grade.

| Level | Minimum evidence | Permitted claim | Forbidden claim |
|---|---|---|---|
| 0: implementation | Fewer than 4 interval-recertified development + 2 process-sealed internal holdouts | Protocol, code, qualification, and planning evidence only | Battery prediction effectiveness or transport |
| 1: exploratory multisource | 4+2 passes, but fewer than 7 total eligible families or sensitivities disagree | Exploratory performance within the observed registry | General future-source benefit, external blind validation |
| 2: bounded registry confirmation | 7–8 eligible families, nested source-level selection, at least 2 one-time internal holdouts, interval/measurement/IPCW sensitivities direction-consistent, harm gates pass | Confirmation bounded to the frozen finite registry and endpoint classes | Random-sample inference to all laboratories or chemistries |
| 3: future-source transport | Additional independent families beyond the minimum, useful new-family prediction interval, low harmful-family probability, strong-baseline and multiplicity gates pass | Carefully delimited transport to the prespecified eligible-source population | Universal battery-life prediction |

Seven or eight families remain only a workflow replication target. Even the
20/30/40-family simulations are illustrative design planning under explicit
assumptions; they are not observed battery evidence and do not, by themselves,
identify a future-source population.
