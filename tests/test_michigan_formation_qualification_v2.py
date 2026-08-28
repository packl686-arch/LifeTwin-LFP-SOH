from __future__ import annotations

import math
from pathlib import Path
import pickle

import pytest

from lifetwin.data.michigan_formation_qualification_v2 import (
    MichiganFormationQualificationError,
    derive_cell_qualification,
    published_cycle_capacity,
    safe_load_exact_builtin_pickle,
    validate_michigan_formation_rule,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_DIR = ROOT / "research" / "early_cycle_shift" / "q1_protocol_v2"


def test_frozen_michigan_rule_keeps_development_and_training_boundaries() -> None:
    receipt = validate_michigan_formation_rule(PROTOCOL_DIR)
    assert receipt["assertions"]["pre_numeric_rule"] is True
    assert receipt["assertions"]["prior_aggregate_exposure_disclosed"] is True
    assert receipt["assertions"]["michigan_development_only"] is True
    assert receipt["assertions"]["stored_cycle_coordinate_preserved"] is True
    assert receipt["assertions"]["p100_25_25_gate_unchanged"] is True
    assert receipt["assertions"]["training_still_no_go"] is True


def test_format2_capacity_uses_maximum_without_repair() -> None:
    result = published_cycle_capacity([0.0, 1.0, 2.2, 2.1])
    assert result["eligible"] is True
    assert math.isclose(result["capacity_ah"], 2.2)
    assert published_cycle_capacity([0.0, float("nan")])["reason"] == "nonfinite_value"
    assert published_cycle_capacity([0.0, -0.1, 2.0])["reason"] == "negative_value"
    assert published_cycle_capacity([0.0, 3.1])["reason"] == "capacity_above_frozen_maximum"


def test_builtin_pickle_gate_rejects_global_constructor_payload() -> None:
    payload = pickle.dumps(complex(1.0, 2.0), protocol=4)
    with pytest.raises(MichiganFormationQualificationError, match="unsafe Pickle opcode"):
        safe_load_exact_builtin_pickle(payload)


def test_out_of_order_stored_cycles_are_not_sorted_or_renumbered() -> None:
    rule = {
        "source_family_id": "MICHIGAN_BATTERY_LAB_NMC",
        "campaign_id": "MICH_FORMATION_PROTOCOL_40",
        "capacity_observation": {
            "minimum_samples": 2,
            "maximum_capacity_ah_inclusive": 3.0,
        },
    }
    payload = {
        "cell_id": "MICH_BLForm1_pouch_NMC_45C_0-100_1-1C_a",
        "nominal_capacity_in_Ah": 2.36,
        "cycle_data": [
            {"cycle_number": 2, "discharge_capacity_in_Ah": [0.0, 2.0]},
            {"cycle_number": 1, "discharge_capacity_in_Ah": [0.0, 2.0]},
        ],
    }
    result = derive_cell_qualification(
        payload,
        "MICH/MICH_BLForm1_pouch_NMC_45C_0-100_1-1C_a.pkl",
        rule,
    )
    row = result["cell_row"]
    assert row["coordinate_eligible"] is False
    assert row["coordinate_reason"] == "cycle_number_not_strictly_increasing"
    assert row["qualifying_capacity_observations"] == 0
