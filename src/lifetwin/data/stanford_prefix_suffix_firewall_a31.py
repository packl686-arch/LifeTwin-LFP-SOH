"""Stanford A31 prefix/suffix firewall built on the locked A30 parser.

The prefix ledger and feature release use only root prefix metadata and sequence
positions 1..100.  Endpoint and suffix QC are computed separately and cannot
remove or mutate a prefix row.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from statistics import median
from typing import Callable
from zipfile import BadZipFile, ZipFile

from lifetwin.data.interval_endpoint_left_truncation_a30 import (
    CapacityObservationA30,
    IntervalEndpointA30,
    aggregate_endpoint_flow_a30,
    derive_interval_endpoint_a30,
)
from lifetwin.data.stanford_numeric_interval_a30 import (
    COORDINATE_CLASS_A30,
    ENDPOINT_VARIANTS_A30,
    EXPECTED_MEMBER_COUNT_A30,
    EXPECTED_NOMINAL_CAPACITY_AH,
    MEASUREMENT_CLASS_A30,
    NOMINAL_TOLERANCE_AH,
    StanfordNumericIntervalA30Error,
    _anonymous_hash,
    _container,
    _cycle_capacity_and_number,
    _exact_nonnegative_integer,
    _exact_real,
    _linear_quantile,
    _prefix_features,
    _ratio_bin,
    parse_pickle_numeric_stream_a30,
    validate_endpoint_row_a30,
    validate_prefix_row_a30,
)


EXPECTED_MEMBER_COUNT_A31 = EXPECTED_MEMBER_COUNT_A30
SOURCE_FAMILY_ID_A31 = "STANFORD_PROCESSED_SELECTED_181"
EVIDENCE_ROLE_A31 = (
    "development_only_processed_selected_cohort_prefix_suffix_firewall"
)
PREFIX_LEDGER_ALLOWED_FIELDS_A31 = frozenset(
    {
        "anonymous_cell_hash",
        "source_family_id",
        "coordinate_class",
        "intended_member",
        "prefix_eligible",
        "prefix_terminal_reason",
    }
)
PREFIX_TERMINAL_REASON_PRIORITY_A31 = (
    "root_prefix_metadata_QC_fail",
    "fewer_than_100_processed_sequence_records",
    "positions_1_to_100_QC_fail",
    "positions_1_to_10_reference_incomplete",
    "eligible",
)


class StanfordPrefixSuffixA31Error(ValueError):
    """Raised when the A31 firewall or audit fails closed."""


@dataclass(frozen=True)
class _MemberA31:
    anonymous_cell_hash: str
    prefix_eligible: bool
    prefix_terminal_reason: str
    prefix_failure_codes: tuple[str, ...]
    prefix_ledger_row: dict[str, object]
    prefix_row: dict[str, object] | None
    endpoint_semantic_qc_pass: bool
    endpoint_failure_codes: tuple[str, ...]
    endpoint_row: dict[str, object]
    endpoint_outcomes: tuple[IntervalEndpointA30, ...]
    already_spent_cycles: int | None
    capacity_ratio_bin_counts: dict[str, int]
    cycle_number_duplicate_count: int
    cycle_number_decrease_count: int
    cycle_number_forward_gap_count: int


def canonical_prefix_release_bytes_a31(
    prefix_rows: list[dict[str, object]],
) -> bytes:
    """Return deterministic bytes used by the suffix-invariance contract."""

    ordered = sorted(prefix_rows, key=lambda row: str(row["anonymous_cell_hash"]))
    return b"".join(
        (
            json.dumps(
                row,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
        for row in ordered
    )


def validate_prefix_ledger_row_a31(row: dict[str, object]) -> None:
    if set(row) != PREFIX_LEDGER_ALLOWED_FIELDS_A31:
        raise StanfordPrefixSuffixA31Error("prefix ledger fields drifted")
    anonymous = row.get("anonymous_cell_hash")
    if not isinstance(anonymous, str) or len(anonymous) != 64:
        raise StanfordPrefixSuffixA31Error("prefix ledger anonymous hash is invalid")
    if row.get("intended_member") is not True:
        raise StanfordPrefixSuffixA31Error("prefix ledger lost ITT membership")
    eligible = row.get("prefix_eligible")
    reason = row.get("prefix_terminal_reason")
    if not isinstance(eligible, bool) or reason not in PREFIX_TERMINAL_REASON_PRIORITY_A31:
        raise StanfordPrefixSuffixA31Error("prefix ledger status is invalid")
    if eligible != (reason == "eligible"):
        raise StanfordPrefixSuffixA31Error("prefix eligibility and reason disagree")
    forbidden = (
        "event",
        "censor",
        "followup",
        "endpoint",
        "right_bound",
        "left_bound",
    )
    if any(fragment in key.casefold() for key in row for fragment in forbidden):
        raise StanfordPrefixSuffixA31Error("future field leaked into prefix ledger")


def _cycle_sequence_diagnostics(cycle_numbers: list[int]) -> tuple[int, int, int]:
    duplicates = len(cycle_numbers) - len(set(cycle_numbers))
    decreases = sum(
        right < left for left, right in zip(cycle_numbers, cycle_numbers[1:])
    )
    gaps = sum(
        right - left > 1 for left, right in zip(cycle_numbers, cycle_numbers[1:])
    )
    return duplicates, decreases, gaps


def _evaluate_member_a31(parsed: object) -> _MemberA31:
    root = _container(parsed.root, parsed.containers, kind="dict")
    raw_cell_id = root.mapping.get("cell_id")
    if not isinstance(raw_cell_id, str) or not raw_cell_id.strip():
        raise StanfordPrefixSuffixA31Error("cell_id is not a nonempty string")
    anonymous = _anonymous_hash(raw_cell_id)

    root_failures: set[str] = set()
    nominal = _exact_real(root.mapping.get("nominal_capacity_in_Ah"))
    if nominal is None or abs(nominal - EXPECTED_NOMINAL_CAPACITY_AH) > NOMINAL_TOLERANCE_AH:
        root_failures.add("nominal_capacity_Ah::mismatch_or_invalid")
    already_spent = _exact_nonnegative_integer(
        root.mapping.get("already_spent_cycles")
    )
    if already_spent is None:
        root_failures.add("already_spent_cycles::missing_or_invalid")
    cycle_data_value = root.mapping.get("cycle_data")
    try:
        cycle_data = _container(cycle_data_value, parsed.containers, kind="list")
    except (StanfordNumericIntervalA30Error, AttributeError) as exc:
        raise StanfordPrefixSuffixA31Error(
            "cycle_data is not a list reference"
        ) from exc
    if cycle_data.sequence_numeric.item_count or cycle_data.sequence_noncontainer_nonnumeric_count:
        raise StanfordPrefixSuffixA31Error("cycle_data contains a nonmapping element")
    if not cycle_data.sequence_refs:
        raise StanfordPrefixSuffixA31Error("cycle_data is empty")

    prefix_failures = set(root_failures)
    prefix_capacities: list[float] = []
    prefix_cycle_numbers: list[int] = []
    if len(cycle_data.sequence_refs) >= 100:
        for record_id in cycle_data.sequence_refs[:100]:
            capacity, cycle_number, failures, _diagnostics = (
                _cycle_capacity_and_number(
                    type(parsed.root)(record_id), parsed.containers
                )
            )
            prefix_failures.update(failures)
            if capacity is not None:
                prefix_capacities.append(capacity)
            if cycle_number is not None:
                prefix_cycle_numbers.append(cycle_number)
        if len(prefix_capacities) != 100:
            prefix_failures.add("positions_1_to_100_capacity_incomplete")
        if len(prefix_cycle_numbers) != 100:
            prefix_failures.add("positions_1_to_100_cycle_number_incomplete")
        prefix_duplicates, prefix_decreases, _prefix_gaps = (
            _cycle_sequence_diagnostics(prefix_cycle_numbers)
        )
        if prefix_duplicates:
            prefix_failures.add("positions_1_to_100_cycle_number::duplicate")
        if prefix_decreases:
            prefix_failures.add("positions_1_to_100_cycle_number::decrease")

    reference_complete = len(prefix_capacities) >= 10 and not prefix_failures
    if root_failures:
        prefix_reason = "root_prefix_metadata_QC_fail"
    elif len(cycle_data.sequence_refs) < 100:
        prefix_reason = "fewer_than_100_processed_sequence_records"
    elif prefix_failures:
        prefix_reason = "positions_1_to_100_QC_fail"
    elif not reference_complete:
        prefix_reason = "positions_1_to_10_reference_incomplete"
    else:
        prefix_reason = "eligible"
    prefix_eligible = prefix_reason == "eligible"
    prefix_row: dict[str, object] | None = None
    if prefix_eligible:
        reference = float(median(prefix_capacities[:10]))
        normalized = [value / reference for value in prefix_capacities[:100]]
        prefix_row = {
            "anonymous_cell_hash": anonymous,
            "source_family_id": SOURCE_FAMILY_ID_A31,
            "evidence_role": EVIDENCE_ROLE_A31,
            "coordinate_class": COORDINATE_CLASS_A30,
            "landmark_position": 100,
            "reference_capacity_Ah": reference,
            "normalized_capacity_positions_1_to_100": normalized,
            "frozen_early_features": _prefix_features(normalized),
        }
        validate_prefix_row_a30(prefix_row)
    prefix_ledger_row = {
        "anonymous_cell_hash": anonymous,
        "source_family_id": SOURCE_FAMILY_ID_A31,
        "coordinate_class": COORDINATE_CLASS_A30,
        "intended_member": True,
        "prefix_eligible": prefix_eligible,
        "prefix_terminal_reason": prefix_reason,
    }
    validate_prefix_ledger_row_a31(prefix_ledger_row)

    endpoint_failures = set(root_failures)
    capacities: list[float] = []
    cycle_numbers: list[int] = []
    ratio_bins: Counter[str] = Counter()
    for record_id in cycle_data.sequence_refs:
        capacity, cycle_number, failures, diagnostics = _cycle_capacity_and_number(
            type(parsed.root)(record_id), parsed.containers
        )
        endpoint_failures.update(failures)
        if capacity is not None:
            capacities.append(capacity)
            ratio_bins[_ratio_bin(capacity / EXPECTED_NOMINAL_CAPACITY_AH)] += 1
        if cycle_number is not None:
            cycle_numbers.append(cycle_number)
        if diagnostics["capacity_ratio_above_2"]:
            endpoint_failures.add("capacity_unit_scale_ratio_above_2")
    if len(capacities) != len(cycle_data.sequence_refs):
        endpoint_failures.add("one_or_more_cycle_capacities_invalid")
    if len(cycle_numbers) != len(cycle_data.sequence_refs):
        endpoint_failures.add("one_or_more_cycle_numbers_invalid")
    duplicates, decreases, gaps = _cycle_sequence_diagnostics(cycle_numbers)
    if duplicates:
        endpoint_failures.add("cycle_number::duplicate")
    if decreases:
        endpoint_failures.add("cycle_number::decrease")
    endpoint_semantic_pass = not endpoint_failures
    endpoint_reference_complete = endpoint_semantic_pass and len(capacities) >= 10
    endpoint_reference = (
        float(median(capacities[:10])) if endpoint_reference_complete else None
    )
    observations = (
        [
            CapacityObservationA30(index, capacity)
            for index, capacity in enumerate(capacities, start=1)
        ]
        if endpoint_semantic_pass
        else []
    )
    outcomes: list[IntervalEndpointA30] = []
    for endpoint_id, threshold, persistence, reference_kind in ENDPOINT_VARIANTS_A30:
        if reference_kind == "primary":
            variant_reference_complete = endpoint_reference_complete
            variant_reference = endpoint_reference
        else:
            variant_reference_complete = endpoint_semantic_pass
            variant_reference = (
                EXPECTED_NOMINAL_CAPACITY_AH if endpoint_semantic_pass else None
            )
        outcomes.append(
            derive_interval_endpoint_a30(
                observations,
                endpoint_id=endpoint_id,
                semantic_qc_pass=endpoint_semantic_pass,
                reference_complete=variant_reference_complete,
                reference_capacity_Ah=variant_reference,
                landmark_coordinate=100,
                threshold_fraction=threshold,
                persistence_required=persistence,
            )
        )
    endpoint_row = {
        "anonymous_cell_hash": anonymous,
        "source_family_id": SOURCE_FAMILY_ID_A31,
        "evidence_role": EVIDENCE_ROLE_A31,
        "coordinate_class": COORDINATE_CLASS_A30,
        "measurement_class": MEASUREMENT_CLASS_A30,
        "endpoint_variants": [outcome.to_dict() for outcome in outcomes],
    }
    validate_endpoint_row_a30(endpoint_row)
    return _MemberA31(
        anonymous_cell_hash=anonymous,
        prefix_eligible=prefix_eligible,
        prefix_terminal_reason=prefix_reason,
        prefix_failure_codes=tuple(sorted(prefix_failures)),
        prefix_ledger_row=prefix_ledger_row,
        prefix_row=prefix_row,
        endpoint_semantic_qc_pass=endpoint_semantic_pass,
        endpoint_failure_codes=tuple(sorted(endpoint_failures)),
        endpoint_row=endpoint_row,
        endpoint_outcomes=tuple(outcomes),
        already_spent_cycles=already_spent,
        capacity_ratio_bin_counts=dict(sorted(ratio_bins.items())),
        cycle_number_duplicate_count=duplicates,
        cycle_number_decrease_count=decreases,
        cycle_number_forward_gap_count=gaps,
    )


def _aggregate_members_a31(members: list[_MemberA31]) -> dict[str, object]:
    prefix_reasons = Counter(member.prefix_terminal_reason for member in members)
    prefix_failures: Counter[str] = Counter()
    endpoint_failures: Counter[str] = Counter()
    ratio_bins: Counter[str] = Counter()
    already_spent_valid: list[int] = []
    duplicates = decreases = gaps = 0
    for member in members:
        prefix_failures.update(member.prefix_failure_codes)
        endpoint_failures.update(member.endpoint_failure_codes)
        ratio_bins.update(member.capacity_ratio_bin_counts)
        if member.already_spent_cycles is not None:
            already_spent_valid.append(member.already_spent_cycles)
        duplicates += member.cycle_number_duplicate_count
        decreases += member.cycle_number_decrease_count
        gaps += member.cycle_number_forward_gap_count
    flows: dict[str, object] = {}
    for index, (endpoint_id, *_rest) in enumerate(ENDPOINT_VARIANTS_A30):
        flows[endpoint_id] = aggregate_endpoint_flow_a30(
            member.endpoint_outcomes[index] for member in members
        )
    primary = flows[ENDPOINT_VARIANTS_A30[0][0]]
    endpoint_gate_pass = all(member.endpoint_semantic_qc_pass for member in members)
    conservation_pass = all(
        flow["total_terminal_reason_equation_passed"]
        and flow["at_risk_event_censor_equation_passed"]
        and flow["stage_denominators_nonincreasing"]
        for flow in flows.values()
    )
    support_pass = bool(
        endpoint_gate_pass
        and conservation_pass
        and primary["terminal_reason_counts"]["at_risk"] >= 25
        and primary["interval_event"] >= 25
    )
    unique_already = sorted(set(already_spent_valid))
    return {
        "computation_status": "completed",
        "expected_member_count": EXPECTED_MEMBER_COUNT_A31,
        "completed_member_count": len(members),
        "prefix_qualification_ledger_row_count": len(members),
        "prefix_feature_eligible_member_count": sum(
            member.prefix_eligible for member in members
        ),
        "prefix_terminal_reason_counts": {
            reason: prefix_reasons.get(reason, 0)
            for reason in PREFIX_TERMINAL_REASON_PRIORITY_A31
        },
        "prefix_failure_code_counts": dict(sorted(prefix_failures.items())),
        "endpoint_semantic_QC_pass_member_count": sum(
            member.endpoint_semantic_qc_pass for member in members
        ),
        "endpoint_semantic_QC_failure_member_count": sum(
            not member.endpoint_semantic_qc_pass for member in members
        ),
        "endpoint_failure_code_counts": dict(sorted(endpoint_failures.items())),
        "prefix_eligibility_uses_post_position_100_information": False,
        "A30_prefix_release_model_eligible": False,
        "variant_flows": flows,
        "all_variant_flow_conservation_passed": conservation_pass,
        "scientific_support_gate_status": "passed" if support_pass else "failed",
        "support_qualified_provisional_development_increment": int(support_pass),
        "measurement_comparability_status": "not_evaluated_blocked",
        "analysis_eligible_comparable_development_increment": 0,
        "holdout_family_increment": 0,
        "already_spent_cycles_aggregate": {
            "member_count": len(members),
            "valid_count": len(already_spent_valid),
            "invalid_count": len(members) - len(already_spent_valid),
            "zero_count": sum(value == 0 for value in already_spent_valid),
            "nonzero_count": sum(value != 0 for value in already_spent_valid),
            "unique_value_count": len(unique_already),
            "minimum": min(already_spent_valid) if already_spent_valid else None,
            "median": float(median(already_spent_valid))
            if already_spent_valid
            else None,
            "maximum": max(already_spent_valid) if already_spent_valid else None,
            "q10": _linear_quantile(already_spent_valid, 0.10),
            "q90": _linear_quantile(already_spent_valid, 0.90),
            "individual_values_exported": False,
            "main_coordinate_shifted": False,
        },
        "stored_cycle_number_diagnostics": {
            "duplicate_count": duplicates,
            "decrease_count": decreases,
            "forward_gap_count": gaps,
            "used_to_sort_fill_renumber_or_shift": False,
        },
        "capacity_over_nominal_ratio_bin_cycle_counts": {
            name: ratio_bins.get(name, 0)
            for name in (
                "[0,0.5)",
                "[0.5,1.25]",
                "(1.25,2.0]",
                "(2.0,infinity)",
            )
        },
        "pickle_reconstruction_or_object_deserialization_executed": False,
        "training_or_model_selection_performed": False,
        "tests_or_hashes_equal_scientific_support": False,
    }


def audit_stanford_prefix_suffix_firewall_a31(
    archive_path: str | Path,
    *,
    expected_member_count: int = EXPECTED_MEMBER_COUNT_A31,
    progress_callback: Callable[[int, int, bool], None] | None = None,
) -> dict[str, object]:
    """Audit the frozen cohort with logically independent prefix and endpoint QC."""

    members: list[_MemberA31] = []
    aggregate_opcodes: Counter[str] = Counter()
    protocols: Counter[str] = Counter()
    with ZipFile(Path(archive_path), "r") as archive:
        infos = sorted(
            [
                info
                for info in archive.infolist()
                if not info.is_dir()
                and PurePosixPath(info.filename).suffix.casefold() == ".pkl"
            ],
            key=lambda info: info.filename.casefold(),
        )
        if len(infos) != expected_member_count:
            raise StanfordPrefixSuffixA31Error(
                "Pickle member count differs from frozen cohort"
            )
        for ordinal, info in enumerate(infos, start=1):
            try:
                with archive.open(info, "r") as stream:
                    parsed = parse_pickle_numeric_stream_a30(stream)
                    trailing = stream.read()
                    if trailing:
                        raise StanfordPrefixSuffixA31Error(
                            "Pickle member contains trailing bytes after STOP"
                        )
                member = _evaluate_member_a31(parsed)
            except (
                BadZipFile,
                EOFError,
                OSError,
                StanfordNumericIntervalA30Error,
                StanfordPrefixSuffixA31Error,
            ):
                if progress_callback is not None:
                    progress_callback(ordinal, len(infos), False)
                raise
            members.append(member)
            aggregate_opcodes.update(parsed.opcode_counts)
            protocols[str(parsed.protocol)] += 1
            if progress_callback is not None:
                progress_callback(ordinal, len(infos), True)
    anonymous = [member.anonymous_cell_hash for member in members]
    if len(anonymous) != len(set(anonymous)):
        raise StanfordPrefixSuffixA31Error("anonymous member hashes are not unique")
    prefix_ledger_rows = [member.prefix_ledger_row for member in members]
    prefix_rows = [member.prefix_row for member in members if member.prefix_row]
    endpoint_rows = [member.endpoint_row for member in members]
    prefix_bytes = canonical_prefix_release_bytes_a31(prefix_rows)
    aggregate = _aggregate_members_a31(members)
    aggregate["pickle_protocol_counts"] = dict(sorted(protocols.items()))
    aggregate["aggregate_opcode_name_counts"] = dict(sorted(aggregate_opcodes.items()))
    aggregate["prefix_release_sha256"] = hashlib.sha256(prefix_bytes).hexdigest()
    aggregate["sorted_prefix_member_hashes_sha256"] = hashlib.sha256(
        "\n".join(
            sorted(str(row["anonymous_cell_hash"]) for row in prefix_rows)
        ).encode("utf-8")
    ).hexdigest()
    return {
        "aggregate": aggregate,
        "prefix_qualification_ledger_rows": prefix_ledger_rows,
        "prefix_rows": prefix_rows,
        "endpoint_rows": endpoint_rows,
        "raw_member_paths_or_cell_ids_exported": False,
        "prefix_and_endpoint_outputs_physically_separate_required": True,
    }
