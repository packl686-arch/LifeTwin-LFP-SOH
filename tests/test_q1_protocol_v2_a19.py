import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a19 import (
    A19_JSON,
    ProtocolA19ValidationError,
    validate_a19_payload,
    validate_protocol_a19,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A19_JSON).read_text(encoding="utf-8"))


def test_a19_protocol_validates() -> None:
    result = validate_protocol_a19(ROOT)
    assert result["assertions"]["exact_one_DOI_link"]
    assert result["assertions"]["PDF_or_supplement_access_authorized"] is False


def test_a19_rejects_pdf_permission() -> None:
    payload = copy.deepcopy(_payload())
    payload["publication_lineage_contract"]["allowed_reads"].append("fetch PDF")
    with pytest.raises(ProtocolA19ValidationError, match="allowed reads"):
        validate_a19_payload(payload)


def test_a19_rejects_missing_forbidden() -> None:
    payload = copy.deepcopy(_payload())
    payload["publication_lineage_contract"]["forbidden_reads_or_outputs"].pop()
    with pytest.raises(ProtocolA19ValidationError, match="forbidden"):
        validate_a19_payload(payload)


def test_a19_rejects_more_than_one_doi() -> None:
    payload = copy.deepcopy(_payload())
    payload["publication_lineage_contract"]["DOI_link_count_must_equal"] = 2
    with pytest.raises(ProtocolA19ValidationError, match="scalar"):
        validate_a19_payload(payload)


def test_a19_rejects_training() -> None:
    payload = copy.deepcopy(_payload())
    payload["training_authorized"] = True
    with pytest.raises(ProtocolA19ValidationError, match="authorization"):
        validate_a19_payload(payload)
