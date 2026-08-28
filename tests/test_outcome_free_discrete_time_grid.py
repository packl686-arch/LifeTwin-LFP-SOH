from __future__ import annotations

import copy
import inspect
import json
from pathlib import Path

import numpy as np
import pytest

from lifetwin.experiments.outcome_free_discrete_time_grid import (
    CANONICAL_GRID_PAYLOAD_SHA256,
    GRID_CANDIDATE_CANONICAL_SHA256,
    GRID_CANDIDATE_PATH,
    GRID_CANDIDATE_RAW_SHA256,
    OutcomeFreeGridError,
    build_outcome_free_grid,
    coordinate_index,
    validate_grid_candidate,
    validate_grid_candidate_payload,
)


ROOT = Path(__file__).resolve().parents[1]


def _payload() -> dict[str, object]:
    return json.loads((ROOT / GRID_CANDIDATE_PATH).read_text(encoding="utf-8"))


def test_grid_is_fixed_and_hash_locked_without_outcome_arguments() -> None:
    assert list(inspect.signature(build_outcome_free_grid).parameters) == []
    result = build_outcome_free_grid()
    assert len(result.bin_end_grid) == 10_000
    assert result.bin_end_grid[0] == 1.0
    assert result.bin_end_grid[-1] == 10_000.0
    assert np.diff(result.bin_end_grid).min() == 1.0
    assert result.bin_end_grid.flags.writeable is False
    assert result.canonical_sha256 == CANONICAL_GRID_PAYLOAD_SHA256


def test_outer_endpoint_perturbations_cannot_change_grid_hash() -> None:
    synthetic_outer_endpoints = [
        {"E": 0, "L": 4, "R": 9, "max_followup": 9},
        {"E": 500, "L": 9999, "R": 10000, "max_followup": 10000},
        {"E": 0, "L": 1, "R": 2, "max_followup": 999999999},
    ]
    hashes = []
    for endpoint_values_that_are_deliberately_not_passed in synthetic_outer_endpoints:
        assert endpoint_values_that_are_deliberately_not_passed
        hashes.append(build_outcome_free_grid().canonical_sha256)
    assert hashes == [CANONICAL_GRID_PAYLOAD_SHA256] * 3


@pytest.mark.parametrize(
    ("value", "allow_zero", "expected"),
    [(0, True, 0), (1, False, 1), (100, False, 100), (10_000, False, 10_000)],
)
def test_exact_grid_coordinates_are_accepted(
    value: object, allow_zero: bool, expected: int
) -> None:
    assert coordinate_index(value, allow_zero=allow_zero) == expected


@pytest.mark.parametrize(
    ("value", "allow_zero"),
    [
        (True, True),
        (False, False),
        (None, True),
        (float("nan"), True),
        (float("inf"), True),
        (-1, True),
        (0, False),
        (1.25, False),
        (10_001, False),
    ],
)
def test_off_grid_coordinates_fail_closed(value: object, allow_zero: bool) -> None:
    with pytest.raises(OutcomeFreeGridError):
        coordinate_index(value, allow_zero=allow_zero)


def test_candidate_validates_without_model_or_endpoint_access() -> None:
    raw = (ROOT / GRID_CANDIDATE_PATH).read_bytes()
    assert GRID_CANDIDATE_RAW_SHA256
    assert GRID_CANDIDATE_CANONICAL_SHA256
    assert raw
    assert validate_grid_candidate(ROOT) == {
        "grid_candidate_id": (
            "LIFETWIN_V2_OUTCOME_FREE_DISCRETE_TIME_GRID_CANDIDATE_20260825"
        ),
        "validation_status": "candidate_validated_not_effective",
        "bin_count": 10_000,
        "first_bin_end": 1,
        "last_bin_end": 10_000,
        "canonical_grid_payload_sha256": CANONICAL_GRID_PAYLOAD_SHA256,
        "endpoint_or_source_file_read": False,
        "training_or_scoring_authorized": False,
    }


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("fixed_grid_contract", "last_bin_end", 9999),
        ("fixed_grid_contract", "data_adaptive_extension_forbidden", False),
        (
            "off_grid_and_tail_contract",
            "silent_rounding_floor_ceiling_clipping_or_tail_collapse_forbidden",
            False,
        ),
        (
            "nested_selection_firewall",
            "outer_or_holdout_endpoint_values_may_select_grid_step_horizon_or_tail_rule",
            True,
        ),
        (
            "nested_selection_firewall",
            "all_discrete_time_candidates_and_comparators_use_exact_same_grid_hash",
            False,
        ),
        ("claim_boundary", "current_corrected_model_ready_development_family_count", 1),
    ],
)
def test_decision_bearing_mutations_fail_closed(
    section: str, key: str, value: object
) -> None:
    payload = copy.deepcopy(_payload())
    payload[section][key] = value  # type: ignore[index]
    with pytest.raises(OutcomeFreeGridError):
        validate_grid_candidate_payload(payload)


def test_extra_top_level_permission_fails_closed() -> None:
    payload = copy.deepcopy(_payload())
    payload["training_authorized"] = True
    with pytest.raises(OutcomeFreeGridError):
        validate_grid_candidate_payload(payload)
