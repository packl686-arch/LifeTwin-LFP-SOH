from pathlib import Path

from lifetwin.experiments.nasa_a42_crosswalk import RUN_BASENAME, _crosswalk_metadata
from lifetwin.experiments.q1_protocol_v2_a42r1_candidate import PROTOCOL, validate_a42r1_file


def test_a42_crosswalk_keeps_campaigns_separate_and_zero_science_increment() -> None:
    value = _crosswalk_metadata(Path(r"D:/LFPData"))
    assert [item["campaign_id"] for item in value["campaigns"]] == ["NASA_AMES_RANDOM_WALK", "NASA_AMES_ORDINARY_AGEING"]
    assert value["campaigns"][0]["candidate_cell_id_count"] == 28
    assert value["campaigns"][1]["candidate_cell_id_count"] == 34
    assert value["raw_payload_opened"] is False
    assert value["model_ready_family_increment"] == 0


def test_a42_crosswalk_output_contract_name_is_stable() -> None:
    assert RUN_BASENAME == "nasa_a42r1a1"
    validate_a42r1_file(Path("."))
    assert PROTOCOL.name.startswith("PROTOCOL_V2_1_AMENDMENT_A42R1")
