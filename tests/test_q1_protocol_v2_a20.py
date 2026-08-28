import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a20 import (
    A20_JSON,
    ProtocolA20ValidationError,
    validate_a20_payload,
    validate_protocol_a20,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A20_JSON).read_text(encoding="utf-8"))


def test_a20_protocol_validates() -> None:
    result = validate_protocol_a20(ROOT)
    assert result["assertions"]["A19_failure_immutable"]
    assert result["assertions"]["maximum_candidates"] == 3


def test_a20_rejects_four_candidates() -> None:
    payload = copy.deepcopy(_payload())
    payload["external_HTML_contract"]["maximum_candidate_count"] = 4
    with pytest.raises(ProtocolA20ValidationError, match="scalar"):
        validate_a20_payload(payload)


def test_a20_rejects_archive_permission() -> None:
    payload = copy.deepcopy(_payload())
    payload["external_HTML_contract"]["allowed_reads"].append("fetch archive")
    with pytest.raises(ProtocolA20ValidationError, match="allowed reads"):
        validate_a20_payload(payload)


def test_a20_rejects_missing_forbidden() -> None:
    payload = copy.deepcopy(_payload())
    payload["external_HTML_contract"]["forbidden_reads_or_outputs"].pop()
    with pytest.raises(ProtocolA20ValidationError, match="forbidden"):
        validate_a20_payload(payload)
