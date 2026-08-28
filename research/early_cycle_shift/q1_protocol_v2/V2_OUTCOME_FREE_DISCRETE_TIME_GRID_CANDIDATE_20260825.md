# LifeTwin V2 outcome-free discrete-time grid candidate

**Created:** 2026-08-25 02:10:44 CST  
**Status:** candidate locked before any V2 model fit; not yet effective and not
an endpoint, model, or performance result.

This contract prevents an outer development family or a process-sealed holdout
from choosing the discrete-time grid through its event times or maximum
follow-up. The grid is determined only by protocol constants: integer remaining
observation-coordinate bin ends from 1 through 10,000 after the p100 landmark.
Zero is the entry boundary, not a bin end. Its canonical payload SHA-256 is
`85f1f90be046454e18b31f61b1041c0d8c538de4d6994b7a2188827727d5ba14`.

The coordinate is intentionally called a **harmonized observation coordinate**,
not a universally equivalent physical cycle. The grid cannot be used until the
separate measurement-construct gate establishes a common estimand or an
explicit source-specific observation model. Delayed-entry coordinates remain
part of every row, with `0 <= E <= L < R` for an interval event and
`0 <= E <= C` for a right-censored row.

Non-finite, Boolean, negative, non-integer, or greater-than-10,000 coordinates
fail closed. They are never rounded, clipped, folded into a data-dependent tail,
or used to expand the grid after results are seen. If an outer family is
off-grid, its primary paired model comparison is not reported under this
contract; that is an engineering compatibility failure, not evidence of model
underperformance or a battery-science conclusion.

Every discrete-time candidate and comparator must use the identical grid hash.
Continuous-time AFT models may retain exact coordinates, but a primary paired
comparison is permitted only on the same grid-eligible outer family and the
same rows. Changing outer `E/L/R/C` values or maximum follow-up cannot change
the grid bytes or hash.

This candidate authorizes no training, hyperparameter selection, prediction,
holdout access, or scoring. Corrected model-ready development families and
interval holdouts both remain zero, and JCR Q1 readiness has not been reached.
