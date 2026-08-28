from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from lifetwin.experiments.q1_protocol_v2_a30 import (
    A30_JSON,
    CANONICAL_ARCHIVE,
    ProtocolA30ValidationError,
    validate_a30_payload,
    validate_protocol_a30,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict:
    return json.loads((ROOT / A30_JSON).read_text(encoding="utf-8"))


def test_a30_current_protocol_validates() -> None:
    result = validate_protocol_a30(ROOT)
    assert result["assertions"]["canonical_archive_path"] == CANONICAL_ARCHIVE
    assert result["assertions"]["fallback_archive_selection_allowed"] is False


@pytest.mark.parametrize(
    ("section", "key", "mutated"),
    [
        (
            "archive_identity_correction",
            "canonical_archive_path",
            "D:/wrong.zip",
        ),
        ("archive_identity_correction", "canonical_archive_size_bytes", 1),
        ("archive_identity_correction", "canonical_archive_sha256", "0" * 64),
        (
            "archive_identity_correction",
            "fallback_search_or_alternate_archive_selection_allowed",
            True,
        ),
        (
            "archive_identity_correction",
            "execution_must_recompute_size_and_sha256_before_member_access",
            False,
        ),
        ("A29_inheritance_and_run_boundary", "A29_run_id_may_be_executed", True),
        ("A29_inheritance_and_run_boundary", "training_authorized", True),
        (
            "A29_inheritance_and_run_boundary",
            "Tongji_individual_truth_or_scoring_authorized",
            True,
        ),
    ],
)
def test_a30_critical_mutations_fail(
    section: str, key: str, mutated: object
) -> None:
    payload = copy.deepcopy(_payload())
    payload[section][key] = mutated
    with pytest.raises(ProtocolA30ValidationError):
        validate_a30_payload(payload)


def test_a30_declared_path_size_contradiction_cannot_be_erased() -> None:
    payload = copy.deepcopy(_payload())
    payload["known_at_freeze"]["A27_declared_path_current_file_size_bytes"] = (
        6_534_047_028
    )
    with pytest.raises(ProtocolA30ValidationError):
        validate_a30_payload(payload)
