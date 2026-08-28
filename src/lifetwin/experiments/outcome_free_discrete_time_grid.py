"""Outcome-free fixed grid candidate for future V2 discrete-time models.

The grid is built from protocol constants only.  This module deliberately has
no endpoint, family, split, or follow-up argument, so outer outcomes cannot
change the returned bytes or hash.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import numpy as np


GRID_CANDIDATE_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "V2_OUTCOME_FREE_DISCRETE_TIME_GRID_CANDIDATE_20260825.json"
)
GRID_CANDIDATE_ID = (
    "LIFETWIN_V2_OUTCOME_FREE_DISCRETE_TIME_GRID_CANDIDATE_20260825"
)
FIRST_BIN_END = 1
LAST_BIN_END = 10_000
GRID_STEP = 1
BIN_COUNT = 10_000
CANONICAL_GRID_PAYLOAD_SHA256 = (
    "85f1f90be046454e18b31f61b1041c0d8c538de4d6994b7a2188827727d5ba14"
)
GRID_CANDIDATE_RAW_SHA256 = (
    "c8f1807f6fa1efe0501b59f8a25025d5c4bbc167ee03adef9800c2ebd2643fc1"
)
GRID_CANDIDATE_CANONICAL_SHA256 = (
    "097f76e4a1e4ff8ab333cb7bf5ae8d6657a56add8bb201f9e9a75bf91f967275"
)


class OutcomeFreeGridError(ValueError):
    """Raised when the fixed candidate grid or a coordinate is invalid."""


@dataclass(frozen=True)
class OutcomeFreeGrid:
    """A fixed grid plus its endpoint-independent canonical hash."""

    bin_end_grid: np.ndarray
    canonical_sha256: str


def _canonical_grid_bytes(grid: np.ndarray) -> bytes:
    payload = {"bin_end_grid": [int(value) for value in grid.tolist()]}
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def build_outcome_free_grid() -> OutcomeFreeGrid:
    """Build the fixed 1..10000 grid without accepting outcome inputs."""

    grid = np.arange(FIRST_BIN_END, LAST_BIN_END + GRID_STEP, GRID_STEP, dtype=float)
    digest = hashlib.sha256(_canonical_grid_bytes(grid)).hexdigest()
    if len(grid) != BIN_COUNT or digest != CANONICAL_GRID_PAYLOAD_SHA256:
        raise OutcomeFreeGridError("The fixed grid constants or canonical hash drifted")
    grid.setflags(write=False)
    return OutcomeFreeGrid(bin_end_grid=grid, canonical_sha256=digest)


def coordinate_index(value: object, *, allow_zero: bool) -> int:
    """Return the exact grid index, failing closed instead of rounding."""

    if isinstance(value, (bool, np.bool_)):
        raise OutcomeFreeGridError("Boolean coordinates are forbidden")
    try:
        coordinate = float(value)
    except (TypeError, ValueError) as error:
        raise OutcomeFreeGridError("Coordinates must be numeric") from error
    if not math.isfinite(coordinate):
        raise OutcomeFreeGridError("Coordinates must be finite")
    if coordinate != math.floor(coordinate):
        raise OutcomeFreeGridError("Coordinates must be exact integers")
    integer = int(coordinate)
    if integer == 0 and allow_zero:
        return 0
    if integer < FIRST_BIN_END or integer > LAST_BIN_END:
        raise OutcomeFreeGridError("Coordinate lies outside the fixed grid")
    return integer


def validate_grid_candidate_payload(payload: Mapping[str, Any]) -> None:
    """Validate the decision-bearing fields of the non-effective candidate."""

    if set(payload) != {
        "schema_version",
        "grid_candidate_id",
        "created_at",
        "status",
        "classification",
        "timing_and_access_boundary",
        "estimand_and_coordinate_contract",
        "fixed_grid_contract",
        "off_grid_and_tail_contract",
        "nested_selection_firewall",
        "claim_boundary",
    }:
        raise OutcomeFreeGridError("Candidate top-level schema drifted")
    if payload.get("grid_candidate_id") != GRID_CANDIDATE_ID:
        raise OutcomeFreeGridError("Candidate ID drifted")
    if payload.get("schema_version") != (
        "lifetwin.v2.outcome_free_discrete_time_grid_candidate.v0.1"
    ):
        raise OutcomeFreeGridError("Candidate schema version drifted")
    if payload.get("created_at") != "2026-08-25T02:10:44+08:00":
        raise OutcomeFreeGridError("Candidate creation time drifted")
    if payload.get("status") != "candidate_locked_before_any_V2_model_fit_not_yet_effective":
        raise OutcomeFreeGridError("Candidate status drifted")
    if payload.get("classification") != (
        "outcome_free_model_engineering_contract_not_endpoint_model_or_"
        "performance_evidence"
    ):
        raise OutcomeFreeGridError("Candidate classification drifted")

    timing = payload["timing_and_access_boundary"]
    if not isinstance(timing, Mapping) or timing != {
        "created_before_any_V2_model_fit_or_hyperparameter_selection": True,
        "created_before_any_corrected_outer_family_endpoint_is_model_ready": True,
        "outer_family_endpoint_rows_or_max_followup_read_to_choose_grid": False,
        "holdout_input_truth_or_score_accessed": False,
        "Tongji_or_RWTH_accessed": False,
        "grid_candidate_authorizes_training_or_scoring": False,
    }:
        raise OutcomeFreeGridError("Timing or access boundary drifted")

    estimand = payload["estimand_and_coordinate_contract"]
    expected_estimand = {
        "landmark": 100,
        "time_origin": "remaining_observation_coordinate_after_p100",
        "coordinate_unit": "one_harmonized_integer_observation_coordinate_unit",
        "physical_cycle_equivalence_claimed": False,
        "measurement_construct_harmonization_gate_required_before_use": True,
        "entry_event_and_censor_coordinates": [
            "entry_remaining_E",
            "event_left_remaining_L",
            "event_right_remaining_R",
            "right_censor_remaining_C",
        ],
        "valid_event_order": "0<=E<=L<R",
        "valid_right_censor_order": "0<=E<=C",
        "delayed_entry_conditioning_retained": True,
    }
    if not isinstance(estimand, Mapping) or estimand != expected_estimand:
        raise OutcomeFreeGridError("Estimand or coordinate contract drifted")

    grid = payload["fixed_grid_contract"]
    expected_grid = {
        "construction_inputs": "protocol_constants_only",
        "first_bin_end": FIRST_BIN_END,
        "last_bin_end": LAST_BIN_END,
        "step": GRID_STEP,
        "bin_count": BIN_COUNT,
        "zero_is_entry_boundary_not_a_bin_end": True,
        "canonical_grid_payload_sha256": CANONICAL_GRID_PAYLOAD_SHA256,
        "canonical_hash_payload": (
            "canonical_JSON_of_object_with_bin_end_grid_equal_integer_list_1_"
            "through_10000"
        ),
        "data_adaptive_extension_forbidden": True,
        "outer_or_holdout_endpoint_dependent_grid_forbidden": True,
        "per_family_grid_forbidden_for_primary_comparison": True,
    }
    if not isinstance(grid, Mapping) or grid != expected_grid:
        raise OutcomeFreeGridError("Grid contract drifted")

    tail = payload["off_grid_and_tail_contract"]
    expected_tail = {
        "boolean_nonfinite_negative_or_noninteger_coordinate_action": (
            "fail_closed_before_fit_or_score"
        ),
        "coordinate_above_10000_action": (
            "fail_closed_for_that_outer_family_primary_model_comparison"
        ),
        "silent_rounding_floor_ceiling_clipping_or_tail_collapse_forbidden": True,
        "data_dependent_right_tail_overflow_bin_forbidden": True,
        "post_result_grid_extension_under_same_protocol_forbidden": True,
        "continuous_time_AFT_may_use_exact_coordinates_but_primary_paired_"
        "comparison_requires_the_same_grid_eligible_outer_family": True,
        "off_grid_failure_is_not_model_underperformance_or_battery_science_result": True,
    }
    if not isinstance(tail, Mapping) or tail != expected_tail:
        raise OutcomeFreeGridError("Off-grid or tail contract drifted")

    firewall = payload["nested_selection_firewall"]
    expected_firewall = {
        "grid_hash_fixed_before_outer_endpoint_access": True,
        "perturbing_outer_E_L_R_C_or_max_followup_must_not_change_grid_hash": True,
        "outer_or_holdout_endpoint_values_may_select_grid_step_horizon_or_tail_rule": False,
        "inner_training_may_select_grid": False,
        "all_discrete_time_candidates_and_comparators_use_exact_same_grid_hash": True,
        "all_primary_candidate_comparator_pairs_use_same_outer_family_rows": True,
    }
    if not isinstance(firewall, Mapping) or firewall != expected_firewall:
        raise OutcomeFreeGridError("Nested-selection firewall drifted")

    claims = payload["claim_boundary"]
    if not isinstance(claims, Mapping) or claims != {
        "candidate_is_effective_protocol": False,
        "candidate_is_implementation_lock": False,
        "candidate_is_model_result": False,
        "candidate_changes_current_model_ready_or_holdout_counts": False,
        "current_corrected_model_ready_development_family_count": 0,
        "current_interval_holdout_family_count": 0,
        "JCR_Q1_readiness_reached": False,
    }:
        raise OutcomeFreeGridError("Claim boundary drifted")


def validate_grid_candidate(workspace_root: Path) -> dict[str, object]:
    """Validate the candidate without reading any endpoint or source file."""

    path = workspace_root.resolve() / GRID_CANDIDATE_PATH
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != GRID_CANDIDATE_RAW_SHA256:
        raise OutcomeFreeGridError("Candidate raw bytes drifted")
    payload = json.loads(raw.decode("utf-8"))
    canonical = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    if hashlib.sha256(canonical).hexdigest() != GRID_CANDIDATE_CANONICAL_SHA256:
        raise OutcomeFreeGridError("Candidate canonical payload drifted")
    validate_grid_candidate_payload(payload)
    grid = build_outcome_free_grid()
    return {
        "grid_candidate_id": GRID_CANDIDATE_ID,
        "validation_status": "candidate_validated_not_effective",
        "bin_count": len(grid.bin_end_grid),
        "first_bin_end": int(grid.bin_end_grid[0]),
        "last_bin_end": int(grid.bin_end_grid[-1]),
        "canonical_grid_payload_sha256": grid.canonical_sha256,
        "endpoint_or_source_file_read": False,
        "training_or_scoring_authorized": False,
    }
