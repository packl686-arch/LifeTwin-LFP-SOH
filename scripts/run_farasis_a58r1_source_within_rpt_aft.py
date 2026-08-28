from __future__ import annotations

from pathlib import Path

import run_farasis_a58_source_within_rpt_aft as implementation


implementation.RUN_ID = "FARASIS_A58R1_SOURCE_WITHIN_RPT_AFT_A1_20260827"
implementation.RUN_BASENAME = "farasis_a58r1_source_within_rpt_aft_a1"

implementation.LOCK_PATH = Path(__file__).resolve().parents[1] / "research/early_cycle_shift/q1_protocol_v2/FARASIS_A58R1_SOURCE_WITHIN_RPT_AFT_IMPLEMENTATION_LOCK_20260827.json"


if __name__ == "__main__":
    raise SystemExit(implementation.main())
