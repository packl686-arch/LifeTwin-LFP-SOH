# Interval-survival implementation lock V2.1 A4

This lock implements the A4 latent-L80 estimand before any SDU/XJTU archive
member, numeric endpoint, or V2 prediction was opened. The two raw archives had
finished byte transport and passed official size/MD5 checks; only their opaque
bytes and whole-file hashes were known.

For an interval event `(L, R]`, the score is `-log(S(L)-S(R))`. For a
right-censored row at `L`, it is `-log(S(L))`. A survival curve that rises from
`L` to `R`, an event without a finite `R`, or a right-censored row carrying an
`R` fails closed. Zero probability mass is clipped at `1e-12` only so the score
is finite, and every such clip is counted.

The output always reports event/right-censor counts and the mean, median, 90th
percentile, and maximum event-interval width. These diagnostics are necessary
because a wide inspection interval contains less timing information even when
its likelihood is mathematically valid.

The prior exact first-recorded lock remains immutable and is now the secondary
operational endpoint implementation. This new lock permits interval endpoint
recertification to begin, but it does not permit model training, holdout
prediction, or holdout scoring.
