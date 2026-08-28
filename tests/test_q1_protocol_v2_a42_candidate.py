import json

from lifetwin.experiments.q1_protocol_v2_a42_candidate import PROTOCOL, validate_a42_payload


def test_a42_keeps_random_walk_and_ageing_separate_and_chemistry_unknown() -> None:
    payload = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    validate_a42_payload(payload)
    assert [item["campaign_id"] for item in payload["campaigns"]] == ["NASA_AMES_RANDOM_WALK", "NASA_AMES_ORDINARY_AGEING"]
    assert payload["scientific_gate"]["model_ready_family_increment"] == 0


def test_a42_rejects_post_landmark_reference_rule_drift() -> None:
    payload = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    payload["reference_rule"]["post_landmark_reference_forbidden"] = False
    try:
        validate_a42_payload(payload)
    except ValueError:
        return
    raise AssertionError("A42 accepted post-landmark reference observations")
