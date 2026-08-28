from __future__ import annotations

import freeze_farasis_a58_source_within_rpt_aft as freeze


freeze.RUN_ID = "FARASIS_A58R1_SOURCE_WITHIN_RPT_AFT_A1_20260827"
freeze.LOCK = freeze.Path("research/early_cycle_shift/q1_protocol_v2/FARASIS_A58R1_SOURCE_WITHIN_RPT_AFT_IMPLEMENTATION_LOCK_20260827.json")
freeze.FILES = {
    **freeze.FILES,
    "protocol": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A58R1_FARASIS_SOURCE_WITHIN_RPT_AFT_20260827.json",
    "runner_script": "scripts/run_farasis_a58r1_source_within_rpt_aft.py",
    "freezer": "scripts/freeze_farasis_a58r1_source_within_rpt_aft.py",
}


if __name__ == "__main__":
    raise SystemExit(freeze.main())
