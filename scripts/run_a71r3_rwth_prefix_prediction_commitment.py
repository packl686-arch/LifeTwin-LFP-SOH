"""Run A71R3 with the frozen 2-A AhStep capacity route."""

from __future__ import annotations

from pathlib import Path

from lifetwin.experiments import a71r3_rwth_prefix_prediction_commitment as r3
from scripts import run_a71r2_rwth_prefix_prediction_commitment as base


base.r2 = r3
base.PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A71R3_RWTH_PREFIX_PREDICTION_COMMITMENT_20260828.json"
)
base.LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A71R3_RWTH_PREFIX_PREDICTION_COMMITMENT_IMPLEMENTATION_LOCK_20260828.json"
)


if __name__ == "__main__":
    raise SystemExit(base.main())
