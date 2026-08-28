# A5 interval-evaluation status vocabulary lock

The A4 numerical likelihood remains unchanged: interval events use
`S(L)-S(R)` and right censoring uses `S(L)`. A4's historical return field
`status="passed"` is preserved only for exact reproduction of that dated lock.

All A5 and later evaluations use
`src/lifetwin/evaluation/interval_survival_a5.py`, which returns
`computation_status="completed"` and no ambiguous top-level `status`.
Scientific/support gates are assigned by the experiment aggregator, never by
the numerical metric function. This lock does not authorize training or
holdout scoring.
