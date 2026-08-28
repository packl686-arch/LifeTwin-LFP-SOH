"""Run the A72R2 short-path append-only endpoint/score reconstruction."""

from __future__ import annotations

from pathlib import Path

from scripts import run_a72_rwth_endpoint_qualification_score as base


base.PROTOCOL_ID = (
    "LIFETWIN_Q1_V2_1_A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_20260828"
)
base.RUN_ID = "A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_A1_20260828"
base.RUN_BASENAME = "rwth_a72r2"
base.PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_20260828.json"
)
base.LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_IMPLEMENTATION_LOCK_20260828.json"
)


if __name__ == "__main__":
    raise SystemExit(base.main())
