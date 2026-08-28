import json

from lifetwin.experiments.q1_protocol_v2_a41_candidate import PROTOCOL, validate_a41_payload


def test_a41_candidate_is_metadata_only_and_deduplicates_nasa_family() -> None:
    payload = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    validate_a41_payload(payload)
    assert payload["source_family_id"] == "NASA_AMES_18650"
    assert payload["qualification_boundary"]["support_gate_evaluated"] is False
    assert payload["qualification_boundary"]["model_ready_family_increment"] == 0


def test_a41_rejects_payload_access_drift() -> None:
    payload = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    payload["allowed_access"]["capacity_values_endpoints_or_life_labels"] = True
    try:
        validate_a41_payload(payload)
    except ValueError:
        return
    raise AssertionError("A41 accepted forbidden payload access")
