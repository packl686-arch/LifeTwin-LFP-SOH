"""Candidate-only Michigan adapter for the prospective A35R1 recertification.

The module is deliberately free of protocol-state mutation and real source
paths.  It converts a previously released, development-only Michigan visit
table into two disjoint artifacts:

* a position-1-through-100 prefix record that cannot depend on suffix values;
* four independently derived interval endpoint rows for the full 40-cell ITT
  population.

It is not an execution authorization.  A production runner must validate a
future A35R1 effective chain and implementation lock before opening either
Michigan input file.
"""

from __future__ import annotations

import csv
from collections import Counter
from dataclasses import dataclass
import hashlib
import hmac
import json
from math import isfinite
from pathlib import Path
from statistics import median
from typing import Any, Iterable, Mapping, Sequence
import unicodedata

from lifetwin.data.multi_source_left_truncation import (
    DENSE_EXACT_P100,
    STANDARD_VARIANTS,
    CapacityObservation,
    LeftTruncatedEndpoint,
    aggregate_standard_variant_flows,
    derive_standard_variants,
)


SOURCE_FAMILY_ID = "MICHIGAN_BATTERY_LAB_NMC"
RUN_ID = "MICHIGAN_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1"
RUN_BASENAME = "m35r1a1"
LANDMARK_COORDINATE = 100
EVENT_SEARCH_START_COORDINATE = 11
EXPECTED_ITT_CELL_COUNT = 40
EXPECTED_VARIANT_IDS = tuple(name for name, _threshold, _flag in STANDARD_VARIANTS)
MEASUREMENT_CLASS = "BatteryLife_v11_published_standardized_discharge_capacity"
COORDINATE_CLASS = (
    "BatteryLife_v11_published_standardized_post_cleaning_cycle_coordinate"
)

# Frozen from ``published_cycle_capacity`` in the pre-existing Michigan
# qualification producer.  It is a mutually exclusive producer taxonomy, not
# an inference from the Michigan CSV values.
CAPACITY_REASON_EXPECTED_ELIGIBILITY = {
    "qualified": True,
    "array_conversion_failed": False,
    "fewer_than_minimum_samples": False,
    "nonfinite_value": False,
    "negative_value": False,
    "nonpositive_capacity": False,
    "capacity_above_frozen_maximum": False,
}
CAPACITY_METADATA_FAILURE_CLASSIFICATIONS = frozenset(
    {
        "capacity_reason_unknown_or_malformed",
        "capacity_eligible_token_invalid",
        "capacity_eligible_reason_inconsistent",
    }
)

REQUIRED_CAPACITY_COLUMNS = frozenset(
    {
        "cell_id",
        "stored_cycle_number",
        "capacity_eligible",
        "capacity_reason",
        "published_capacity_ah",
        "sample_count",
    }
)
REQUIRED_CELL_COLUMNS = frozenset({"cell_id"})

PREFIX_FORBIDDEN_KEYS = frozenset(
    {
        "at_risk",
        "censor_type",
        "entry_absolute_coordinate",
        "entry_mode",
        "entry_remaining_coordinate",
        "event_interval_width",
        "event_observed",
        "first_raw_crossing_recovery_observed",
        "first_variant_event_confirmation_coordinate",
        "first_variant_event_coordinate",
        "left_bound_coordinate",
        "left_risk_confirmation_anchor_coordinate",
        "post_landmark_observation_count",
        "right_bound_coordinate",
        "right_censor_bound",
        "right_risk_confirmation_anchor_coordinate",
        "terminal_detail",
        "terminal_reason",
    }
)


class MichiganA35R1CandidateError(ValueError):
    """Raised when a candidate adapter input or output violates its contract."""


@dataclass(frozen=True)
class MichiganCellSeries:
    """One ITT member with separately classified prefix and endpoint QC."""

    physical_cell_id: str
    observations: tuple[CapacityObservation, ...]
    prefix_semantic_failure_codes: tuple[str, ...] = ()
    endpoint_semantic_failure_codes: tuple[str, ...] = ()
    capacity_audit_rows: tuple["MichiganCapacityAuditRow", ...] = ()


@dataclass(frozen=True)
class MichiganCapacityAuditRow:
    """Outcome-free row provenance retained without exporting plain identity."""

    coordinate: int
    eligible: bool | None
    capacity_reason: str | None
    row_classification: str
    retained_as_capacity_observation: bool


@dataclass(frozen=True)
class MichiganDevelopmentInput:
    """The complete development-only 40-cell Michigan visit release."""

    cells: tuple[MichiganCellSeries, ...]


@dataclass(frozen=True)
class MichiganRecertificationCandidateResult:
    """In-memory candidate outputs; no artifact is written by this module."""

    prefix_records: tuple[dict[str, Any], ...]
    endpoint_records: tuple[dict[str, Any], ...]
    endpoint_objects_by_cell: tuple[dict[str, LeftTruncatedEndpoint], ...]
    aggregate: dict[str, Any]


def _canonical_json_bytes(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")


def _validate_physical_cell_id(value: object) -> str:
    if not isinstance(value, str) or not value or value != value.strip():
        raise MichiganA35R1CandidateError(
            "physical cell IDs must be nonempty strings without outer whitespace"
        )
    normalized = unicodedata.normalize("NFC", value)
    if normalized != value or not value.isprintable():
        raise MichiganA35R1CandidateError(
            "physical cell IDs must already be printable Unicode NFC"
        )
    return value


def derive_reproducible_pseudonym_key(
    *,
    effective_protocol_chain_sha256: str,
    capacity_input_sha256: str,
    cell_input_sha256: str,
) -> bytes:
    """Derive the public, deterministic domain key for byte reproducibility.

    This is pseudonymization, not privacy-preserving anonymization.  Anyone with
    the public IDs and bound hashes can recompute the mapping.  Its purpose is
    to keep plain IDs out of result rows while making a clean rerun byte-stable.
    """

    values = {
        "effective_protocol_chain_sha256": effective_protocol_chain_sha256,
        "capacity_input_sha256": capacity_input_sha256,
        "cell_input_sha256": cell_input_sha256,
    }
    if any(
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
        for value in values.values()
    ):
        raise MichiganA35R1CandidateError(
            "pseudonym derivation inputs must be lowercase SHA-256 values"
        )
    return hashlib.sha256(
        _canonical_json_bytes(
            {
                "domain": "lifetwin.michigan.a35r1.reproducible_pseudonym.v1",
                "run_id": RUN_ID,
                "source_family_id": SOURCE_FAMILY_ID,
                **values,
            }
        )
    ).digest()


def hmac_pseudonymous_cell_key(pseudonym_key: bytes, physical_cell_id: str) -> str:
    """Return the frozen reproducible pseudonymous cell key."""

    if not isinstance(pseudonym_key, bytes) or len(pseudonym_key) != 32:
        raise MichiganA35R1CandidateError("pseudonym key must be exactly 32 bytes")
    cell_id = _validate_physical_cell_id(physical_cell_id)
    message = _canonical_json_bytes(
        {
            "normalized_physical_cell_id": cell_id,
            "source_family_id": SOURCE_FAMILY_ID,
        }
    )
    return hmac.new(pseudonym_key, message, hashlib.sha256).hexdigest()


def _parse_eligible(value: str) -> bool:
    normalized = value.strip().lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    raise MichiganA35R1CandidateError("capacity_eligible is not an exact boolean")


def _classify_capacity_row_metadata(
    eligible_value: str,
    reason_value: str,
) -> tuple[bool | None, str | None, str]:
    """Apply the frozen mutually exclusive producer-reason taxonomy.

    The priority is reason vocabulary, then boolean-token validity, then their
    consistency.  This gives every input row exactly one auditable class while
    ensuring an unknown free-text value is never copied to an output artifact.
    """

    reason = (
        reason_value if reason_value in CAPACITY_REASON_EXPECTED_ELIGIBILITY else None
    )
    if reason is None:
        return None, None, "capacity_reason_unknown_or_malformed"
    try:
        eligible = _parse_eligible(eligible_value)
    except MichiganA35R1CandidateError:
        return None, reason, "capacity_eligible_token_invalid"
    if eligible is not CAPACITY_REASON_EXPECTED_ELIGIBILITY[reason]:
        return eligible, reason, "capacity_eligible_reason_inconsistent"
    return eligible, reason, reason


def _parse_coordinate(value: str) -> int:
    stripped = value.strip()
    if not stripped or not stripped.isascii() or not stripped.isdigit():
        raise MichiganA35R1CandidateError(
            "stored_cycle_number is not a positive base-10 integer"
        )
    coordinate = int(stripped)
    if coordinate < 1:
        raise MichiganA35R1CandidateError(
            "stored_cycle_number is not a positive base-10 integer"
        )
    return coordinate


def _parse_capacity(value: str) -> float:
    try:
        capacity = float(value)
    except (TypeError, ValueError) as error:
        raise MichiganA35R1CandidateError(
            "published_capacity_ah is not numeric"
        ) from error
    if not isfinite(capacity) or capacity <= 0.0:
        raise MichiganA35R1CandidateError(
            "published_capacity_ah is not finite and positive"
        )
    return capacity


def _read_csv_rows(
    path: Path, *, required_columns: frozenset[str]
) -> list[dict[str, str]]:
    if path.is_symlink() or not path.is_file():
        raise MichiganA35R1CandidateError("input must be a regular non-symlink file")
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        fieldnames = reader.fieldnames
        if fieldnames is None or len(fieldnames) != len(set(fieldnames)):
            raise MichiganA35R1CandidateError("CSV header is missing or duplicated")
        if not required_columns.issubset(fieldnames):
            raise MichiganA35R1CandidateError("CSV required columns are incomplete")
        rows = list(reader)
    if any(None in row for row in rows):
        raise MichiganA35R1CandidateError("CSV row has more fields than its header")
    return rows


def load_michigan_development_input(
    capacity_path: Path,
    cell_path: Path,
    *,
    expected_cell_count: int = EXPECTED_ITT_CELL_COUNT,
) -> MichiganDevelopmentInput:
    """Read a caller-authorized development release while preserving all ITT cells.

    The caller is responsible for validating the future effective protocol,
    implementation lock, and both input hashes *before* calling this function.
    Cell-local malformed capacity rows become deterministic QC codes rather than
    silently deleting the physical cell.  A malformed identity table fails the
    complete run because the 40-cell ITT population can no longer be proved.
    """

    if (
        isinstance(expected_cell_count, bool)
        or not isinstance(expected_cell_count, int)
        or expected_cell_count < 1
    ):
        raise MichiganA35R1CandidateError("expected cell count must be positive")
    cell_rows = _read_csv_rows(cell_path, required_columns=REQUIRED_CELL_COLUMNS)
    if len(cell_rows) != expected_cell_count:
        raise MichiganA35R1CandidateError("Michigan ITT cell count drifted")
    cell_ids = [_validate_physical_cell_id(row["cell_id"]) for row in cell_rows]
    if len(set(cell_ids)) != len(cell_ids):
        raise MichiganA35R1CandidateError("Michigan ITT cell IDs are not unique")

    visits: dict[str, list[CapacityObservation]] = {cell_id: [] for cell_id in cell_ids}
    prefix_failures: dict[str, set[str]] = {cell_id: set() for cell_id in cell_ids}
    endpoint_failures: dict[str, set[str]] = {cell_id: set() for cell_id in cell_ids}
    seen_coordinates: dict[str, set[int]] = {cell_id: set() for cell_id in cell_ids}
    audit_rows: dict[str, list[MichiganCapacityAuditRow]] = {
        cell_id: [] for cell_id in cell_ids
    }

    capacity_rows = _read_csv_rows(
        capacity_path, required_columns=REQUIRED_CAPACITY_COLUMNS
    )
    for row in capacity_rows:
        cell_id = _validate_physical_cell_id(row["cell_id"])
        if cell_id not in visits:
            raise MichiganA35R1CandidateError(
                "capacity input contains a cell outside the locked ITT population"
            )
        try:
            coordinate = _parse_coordinate(row["stored_cycle_number"])
        except MichiganA35R1CandidateError as error:
            # Without a valid coordinate the row cannot be assigned to the
            # prefix or suffix domain.  Failing the complete run before any
            # prefix is published is safer than letting an unlocatable suffix
            # value alter prefix eligibility.
            raise MichiganA35R1CandidateError(
                "unroutable cycle coordinate fails the complete run before output"
            ) from error
        target_prefix = coordinate <= LANDMARK_COORDINATE
        eligible, reason, classification = _classify_capacity_row_metadata(
            row["capacity_eligible"], row["capacity_reason"]
        )
        if classification in CAPACITY_METADATA_FAILURE_CLASSIFICATIONS:
            if target_prefix:
                prefix_failures[cell_id].add(f"prefix_{classification}")
            endpoint_failures[cell_id].add(classification)
            audit_rows[cell_id].append(
                MichiganCapacityAuditRow(
                    coordinate=coordinate,
                    eligible=eligible,
                    capacity_reason=reason,
                    row_classification=classification,
                    retained_as_capacity_observation=False,
                )
            )
            continue
        assert reason is not None
        assert eligible is not None
        if not eligible:
            audit_rows[cell_id].append(
                MichiganCapacityAuditRow(
                    coordinate=coordinate,
                    eligible=False,
                    capacity_reason=reason,
                    row_classification=classification,
                    retained_as_capacity_observation=False,
                )
            )
            continue
        try:
            capacity = _parse_capacity(row["published_capacity_ah"])
        except MichiganA35R1CandidateError:
            if target_prefix:
                prefix_failures[cell_id].add("eligible_prefix_capacity_invalid")
            endpoint_failures[cell_id].add("eligible_capacity_invalid")
            audit_rows[cell_id].append(
                MichiganCapacityAuditRow(
                    coordinate=coordinate,
                    eligible=True,
                    capacity_reason=reason,
                    row_classification=classification,
                    retained_as_capacity_observation=False,
                )
            )
            continue
        if coordinate in seen_coordinates[cell_id]:
            if target_prefix:
                prefix_failures[cell_id].add("eligible_prefix_coordinate_duplicate")
            endpoint_failures[cell_id].add("eligible_coordinate_duplicate")
            audit_rows[cell_id].append(
                MichiganCapacityAuditRow(
                    coordinate=coordinate,
                    eligible=True,
                    capacity_reason=reason,
                    row_classification=classification,
                    retained_as_capacity_observation=False,
                )
            )
            continue
        seen_coordinates[cell_id].add(coordinate)
        visits[cell_id].append(CapacityObservation(coordinate, capacity))
        audit_rows[cell_id].append(
            MichiganCapacityAuditRow(
                coordinate=coordinate,
                eligible=True,
                capacity_reason=reason,
                row_classification=classification,
                retained_as_capacity_observation=True,
            )
        )

    cells = tuple(
        MichiganCellSeries(
            physical_cell_id=cell_id,
            observations=tuple(
                sorted(visits[cell_id], key=lambda item: item.coordinate)
            ),
            prefix_semantic_failure_codes=tuple(sorted(prefix_failures[cell_id])),
            endpoint_semantic_failure_codes=tuple(sorted(endpoint_failures[cell_id])),
            capacity_audit_rows=tuple(audit_rows[cell_id]),
        )
        for cell_id in sorted(cell_ids)
    )
    return MichiganDevelopmentInput(cells=cells)


def _effective_capacity_audit_rows(
    cell: MichiganCellSeries,
) -> tuple[MichiganCapacityAuditRow, ...]:
    if cell.capacity_audit_rows:
        return cell.capacity_audit_rows
    return tuple(
        MichiganCapacityAuditRow(
            coordinate=item.coordinate,
            eligible=True,
            capacity_reason="qualified",
            row_classification="qualified",
            retained_as_capacity_observation=True,
        )
        for item in cell.observations
    )


def _validate_input_bundle(source: MichiganDevelopmentInput) -> None:
    if not isinstance(source, MichiganDevelopmentInput):
        raise MichiganA35R1CandidateError("source must be a MichiganDevelopmentInput")
    if len(source.cells) != EXPECTED_ITT_CELL_COUNT:
        raise MichiganA35R1CandidateError("all 40 Michigan ITT cells are required")
    ids: list[str] = []
    for cell in source.cells:
        if not isinstance(cell, MichiganCellSeries):
            raise MichiganA35R1CandidateError(
                "every Michigan input member must be a MichiganCellSeries"
            )
        ids.append(_validate_physical_cell_id(cell.physical_cell_id))
        for observation in cell.observations:
            if not isinstance(observation, CapacityObservation):
                raise MichiganA35R1CandidateError(
                    "every visit must be a CapacityObservation"
                )
            if (
                isinstance(observation.coordinate, bool)
                or not isinstance(observation.coordinate, int)
                or observation.coordinate < 1
                or isinstance(observation.capacity_Ah, bool)
                or not isinstance(observation.capacity_Ah, (int, float))
                or not isfinite(float(observation.capacity_Ah))
                or float(observation.capacity_Ah) <= 0.0
            ):
                raise MichiganA35R1CandidateError(
                    "all retained observations must have valid coordinates and capacities"
                )
        coordinates = [item.coordinate for item in cell.observations]
        if coordinates != sorted(coordinates) or len(coordinates) != len(
            set(coordinates)
        ):
            raise MichiganA35R1CandidateError(
                "Michigan observations must have unique increasing coordinates"
            )
        capacity_audit_rows = _effective_capacity_audit_rows(cell)
        for audit in capacity_audit_rows:
            if (
                not isinstance(audit, MichiganCapacityAuditRow)
                or isinstance(audit.coordinate, bool)
                or not isinstance(audit.coordinate, int)
                or audit.coordinate < 1
                or not isinstance(audit.row_classification, str)
            ):
                raise MichiganA35R1CandidateError(
                    "capacity row audit contains an invalid record"
                )
            classification = audit.row_classification
            if classification in CAPACITY_REASON_EXPECTED_ELIGIBILITY:
                expected = CAPACITY_REASON_EXPECTED_ELIGIBILITY[classification]
                valid = (
                    audit.capacity_reason == classification
                    and audit.eligible is expected
                )
            elif classification == "capacity_reason_unknown_or_malformed":
                valid = audit.capacity_reason is None and audit.eligible is None
            elif classification == "capacity_eligible_token_invalid":
                valid = (
                    audit.capacity_reason in CAPACITY_REASON_EXPECTED_ELIGIBILITY
                    and audit.eligible is None
                )
            elif classification == "capacity_eligible_reason_inconsistent":
                valid = (
                    audit.capacity_reason in CAPACITY_REASON_EXPECTED_ELIGIBILITY
                    and isinstance(audit.eligible, bool)
                    and audit.eligible
                    is not CAPACITY_REASON_EXPECTED_ELIGIBILITY[audit.capacity_reason]
                )
            else:
                valid = False
            if not valid:
                raise MichiganA35R1CandidateError(
                    "capacity row audit classification is outside the frozen taxonomy"
                )
            if audit.retained_as_capacity_observation and not (
                classification == "qualified" and audit.eligible is True
            ):
                raise MichiganA35R1CandidateError(
                    "only a qualified row may be retained as a capacity observation"
                )
        retained_coordinates = [
            audit.coordinate
            for audit in capacity_audit_rows
            if audit.retained_as_capacity_observation
        ]
        if sorted(retained_coordinates) != coordinates:
            raise MichiganA35R1CandidateError(
                "capacity audit retained rows do not match capacity observations"
            )
        for failure_set in (
            cell.prefix_semantic_failure_codes,
            cell.endpoint_semantic_failure_codes,
        ):
            if len(failure_set) != len(set(failure_set)) or any(
                not isinstance(code, str)
                or not code
                or code != code.strip()
                or not code.isprintable()
                for code in failure_set
            ):
                raise MichiganA35R1CandidateError("QC failure codes are invalid")
        if (
            cell.prefix_semantic_failure_codes
            and not cell.endpoint_semantic_failure_codes
        ):
            raise MichiganA35R1CandidateError(
                "a prefix semantic failure must also fail endpoint semantic QC"
            )
    if len(set(ids)) != len(ids):
        raise MichiganA35R1CandidateError("Michigan ITT identities are duplicated")


def _validate_prefix_record(record: Mapping[str, Any]) -> None:
    if any(key in record for key in PREFIX_FORBIDDEN_KEYS):
        raise MichiganA35R1CandidateError(
            "prefix record contains endpoint, follow-up, entry, or censor fields"
        )
    observations = record.get("prefix_observations")
    if not isinstance(observations, list):
        raise MichiganA35R1CandidateError("prefix observations must be a list")
    coordinates = [item.get("coordinate") for item in observations]
    if any(
        isinstance(coordinate, bool)
        or not isinstance(coordinate, int)
        or not 1 <= coordinate <= LANDMARK_COORDINATE
        for coordinate in coordinates
    ):
        raise MichiganA35R1CandidateError("prefix exported a post-p100 coordinate")
    if coordinates != sorted(coordinates) or len(coordinates) != len(set(coordinates)):
        raise MichiganA35R1CandidateError(
            "prefix observations are not uniquely ordered"
        )
    audit_rows = record.get("prefix_capacity_row_audit")
    if not isinstance(audit_rows, list) or any(
        not isinstance(item, Mapping)
        or isinstance(item.get("coordinate"), bool)
        or not isinstance(item.get("coordinate"), int)
        or not 1 <= item["coordinate"] <= LANDMARK_COORDINATE
        for item in audit_rows
    ):
        raise MichiganA35R1CandidateError(
            "prefix capacity audit exported an invalid or post-p100 coordinate"
        )


def _prefix_record(
    cell: MichiganCellSeries,
    *,
    anonymous_cell_key: str,
) -> tuple[dict[str, Any], bool, bool, float | None]:
    prefix = tuple(
        observation
        for observation in cell.observations
        if observation.coordinate <= LANDMARK_COORDINATE
    )
    by_coordinate = {item.coordinate: item.capacity_Ah for item in prefix}
    prefix_semantic_pass = not cell.prefix_semantic_failure_codes
    prefix_complete = prefix_semantic_pass and set(by_coordinate) == set(
        range(1, LANDMARK_COORDINATE + 1)
    )
    reference_complete = prefix_semantic_pass and all(
        coordinate in by_coordinate for coordinate in range(1, 11)
    )
    reference = (
        float(median(by_coordinate[coordinate] for coordinate in range(1, 11)))
        if reference_complete
        else None
    )
    prefix_audit = sorted(
        (
            audit
            for audit in _effective_capacity_audit_rows(cell)
            if audit.coordinate <= LANDMARK_COORDINATE
        ),
        key=lambda item: (item.coordinate, item.row_classification),
    )
    record: dict[str, Any] = {
        "schema_version": "lifetwin.michigan_a35r1.prefix.v0.1",
        "source_family_id": SOURCE_FAMILY_ID,
        "anonymous_cell_key": anonymous_cell_key,
        "landmark_coordinate": LANDMARK_COORDINATE,
        "measurement_class": MEASUREMENT_CLASS,
        "coordinate_class": COORDINATE_CLASS,
        "prefix_semantic_qc_pass": prefix_semantic_pass,
        "prefix_semantic_failure_codes": list(cell.prefix_semantic_failure_codes),
        "prefix_exact_positions_1_through_100_complete": prefix_complete,
        "reference_exact_positions_1_through_10_complete": reference_complete,
        "reference_capacity_Ah": reference,
        "prefix_observations": [
            {
                "coordinate": item.coordinate,
                "capacity_Ah": float(item.capacity_Ah),
            }
            for item in prefix
        ],
        "prefix_capacity_row_audit": [
            {
                "coordinate": audit.coordinate,
                "eligible": audit.eligible,
                "capacity_reason": audit.capacity_reason,
                "row_classification": audit.row_classification,
                "retained_as_capacity_observation": (
                    audit.retained_as_capacity_observation
                ),
            }
            for audit in prefix_audit
        ],
        "prefix_noneligible_or_invalid_positions": [
            {
                "coordinate": audit.coordinate,
                "row_classification": audit.row_classification,
            }
            for audit in prefix_audit
            if not audit.retained_as_capacity_observation
        ],
        "maximum_exported_coordinate": max(by_coordinate, default=None),
        "plain_cell_identity_exported": False,
        "post_p100_fields_exported": False,
        "candidate_implementation_not_execution_authorization": True,
    }
    _validate_prefix_record(record)
    return record, prefix_complete, reference_complete, reference


def prefix_jsonl_bytes(records: Sequence[Mapping[str, Any]]) -> bytes:
    """Canonical prefix bytes used by suffix-invariance attack tests."""

    checked: list[Mapping[str, Any]] = []
    for record in records:
        _validate_prefix_record(record)
        checked.append(record)
    return b"".join(_canonical_json_bytes(record) for record in checked)


def _distribution(values: Iterable[int | float]) -> dict[str, int | float | None]:
    ordered = sorted(float(value) for value in values)
    if not ordered:
        return {
            "count": 0,
            "minimum": None,
            "median": None,
            "q90": None,
            "maximum": None,
        }

    def quantile(fraction: float) -> float:
        position = (len(ordered) - 1) * fraction
        lower = int(position)
        upper = min(lower + 1, len(ordered) - 1)
        weight = position - lower
        return ordered[lower] * (1.0 - weight) + ordered[upper] * weight

    return {
        "count": len(ordered),
        "minimum": ordered[0],
        "median": quantile(0.5),
        "q90": quantile(0.9),
        "maximum": ordered[-1],
    }


def _assert_no_plain_identity(value: object, physical_ids: set[str]) -> None:
    if isinstance(value, str):
        if value in physical_ids:
            raise MichiganA35R1CandidateError(
                "candidate output contains a plain physical cell identity"
            )
        return
    if isinstance(value, Mapping):
        for key, child in value.items():
            _assert_no_plain_identity(key, physical_ids)
            _assert_no_plain_identity(child, physical_ids)
        return
    if isinstance(value, (list, tuple)):
        for child in value:
            _assert_no_plain_identity(child, physical_ids)


def _capacity_observation_process_audit(
    source: MichiganDevelopmentInput,
) -> dict[str, Any]:
    """Summarize actual published checks without inventing a planned schedule."""

    domain_rows: dict[str, list[MichiganCapacityAuditRow]] = {
        "prefix_positions_1_through_100": [],
        "suffix_positions_greater_than_100": [],
    }
    cells_with_any_rows = 0
    cells_with_suffix_rows = 0
    cells_with_suffix_retained = 0
    last_recorded: list[int] = []
    last_retained: list[int] = []
    recorded_coordinate_gaps: list[int] = []
    retained_coordinate_gaps: list[int] = []
    prefix_failure_codes: Counter[str] = Counter()
    endpoint_failure_codes: Counter[str] = Counter()
    for cell in source.cells:
        rows = _effective_capacity_audit_rows(cell)
        if rows:
            cells_with_any_rows += 1
            last_recorded.append(max(item.coordinate for item in rows))
            recorded_coordinates = sorted({item.coordinate for item in rows})
            recorded_coordinate_gaps.extend(
                right - left
                for left, right in zip(recorded_coordinates, recorded_coordinates[1:])
            )
        retained = [
            item.coordinate for item in rows if item.retained_as_capacity_observation
        ]
        if retained:
            last_retained.append(max(retained))
            retained_coordinates = sorted(set(retained))
            retained_coordinate_gaps.extend(
                right - left
                for left, right in zip(retained_coordinates, retained_coordinates[1:])
            )
        if any(item.coordinate > LANDMARK_COORDINATE for item in rows):
            cells_with_suffix_rows += 1
        if any(
            item.coordinate > LANDMARK_COORDINATE
            and item.retained_as_capacity_observation
            for item in rows
        ):
            cells_with_suffix_retained += 1
        for item in rows:
            domain = (
                "prefix_positions_1_through_100"
                if item.coordinate <= LANDMARK_COORDINATE
                else "suffix_positions_greater_than_100"
            )
            domain_rows[domain].append(item)
        prefix_failure_codes.update(cell.prefix_semantic_failure_codes)
        endpoint_failure_codes.update(cell.endpoint_semantic_failure_codes)

    domain_outputs: dict[str, Any] = {}
    total_rows = 0
    for domain, rows in domain_rows.items():
        total_rows += len(rows)
        classifications = Counter(item.row_classification for item in rows)
        producer_reasons = Counter(
            item.capacity_reason
            for item in rows
            if item.capacity_reason in CAPACITY_REASON_EXPECTED_ELIGIBILITY
        )
        recorded_positions = Counter(item.coordinate for item in rows)
        retained_positions = Counter(
            item.coordinate for item in rows if item.retained_as_capacity_observation
        )
        noneligible_or_invalid_positions = Counter(
            item.coordinate
            for item in rows
            if not item.retained_as_capacity_observation
        )
        retained_count = sum(item.retained_as_capacity_observation for item in rows)
        valid_noneligible_count = sum(
            item.eligible is False
            and item.row_classification in CAPACITY_REASON_EXPECTED_ELIGIBILITY
            for item in rows
        )
        metadata_failure_count = sum(
            item.row_classification in CAPACITY_METADATA_FAILURE_CLASSIFICATIONS
            for item in rows
        )
        qualified_not_retained_count = sum(
            item.row_classification == "qualified"
            and not item.retained_as_capacity_observation
            for item in rows
        )
        if (
            retained_count
            + valid_noneligible_count
            + metadata_failure_count
            + qualified_not_retained_count
            != len(rows)
        ):
            raise MichiganA35R1CandidateError(
                "capacity-row audit domain does not have an exclusive classification"
            )
        domain_outputs[domain] = {
            "recorded_row_count": len(rows),
            "retained_capacity_observation_count": retained_count,
            "producer_valid_noneligible_QC_row_count": valid_noneligible_count,
            "metadata_contract_failure_row_count": metadata_failure_count,
            "qualified_reason_but_not_retained_row_count": (
                qualified_not_retained_count
            ),
            "row_classification_counts": dict(sorted(classifications.items())),
            "producer_reason_counts": dict(sorted(producer_reasons.items())),
            "recorded_position_counts": {
                str(key): value for key, value in sorted(recorded_positions.items())
            },
            "retained_position_counts": {
                str(key): value for key, value in sorted(retained_positions.items())
            },
            "noneligible_or_invalid_position_counts": {
                str(key): value
                for key, value in sorted(noneligible_or_invalid_positions.items())
            },
            "row_conservation_passed": True,
        }
    if total_rows != sum(
        int(value["recorded_row_count"]) for value in domain_outputs.values()
    ):
        raise MichiganA35R1CandidateError(
            "capacity-row audit prefix/suffix conservation failed"
        )
    if cells_with_any_rows + (EXPECTED_ITT_CELL_COUNT - cells_with_any_rows) != (
        EXPECTED_ITT_CELL_COUNT
    ):
        raise MichiganA35R1CandidateError("capacity-row audit ITT conservation failed")

    return {
        "producer_taxonomy_source": (
            "pre_existing_michigan_formation_qualification_v2.published_cycle_capacity"
        ),
        "producer_reason_expected_eligibility": dict(
            sorted(CAPACITY_REASON_EXPECTED_ELIGIBILITY.items())
        ),
        "metadata_failure_priority": [
            "capacity_reason_unknown_or_malformed",
            "capacity_eligible_token_invalid",
            "capacity_eligible_reason_inconsistent",
        ],
        "unknown_reason_silently_accepted": False,
        "domain_counts": domain_outputs,
        "total_recorded_capacity_rows": total_rows,
        "ITT_cell_flow": {
            "total": EXPECTED_ITT_CELL_COUNT,
            "with_any_recorded_capacity_row": cells_with_any_rows,
            "without_any_recorded_capacity_row": (
                EXPECTED_ITT_CELL_COUNT - cells_with_any_rows
            ),
            "with_any_post_p100_recorded_row": cells_with_suffix_rows,
            "without_any_post_p100_recorded_row": (
                EXPECTED_ITT_CELL_COUNT - cells_with_suffix_rows
            ),
            "with_any_post_p100_retained_capacity": cells_with_suffix_retained,
            "without_any_post_p100_retained_capacity": (
                EXPECTED_ITT_CELL_COUNT - cells_with_suffix_retained
            ),
            "conservation_passed": True,
        },
        "last_recorded_coordinate_distribution": _distribution(last_recorded),
        "last_retained_capacity_coordinate_distribution": _distribution(last_retained),
        "all_recorded_coordinate_gap_distribution": _distribution(
            recorded_coordinate_gaps
        ),
        "retained_qualified_coordinate_gap_distribution": _distribution(
            retained_coordinate_gaps
        ),
        "prefix_semantic_failure_code_counts": dict(
            sorted(prefix_failure_codes.items())
        ),
        "endpoint_semantic_failure_code_counts": dict(
            sorted(endpoint_failure_codes.items())
        ),
        "planned_inspection_schedule_provenance": "not_established",
        "missing_planned_visit_vs_early_termination_identifiable": False,
        "early_termination_reason_available_in_locked_release": False,
        "right_censor_bound_uses_last_retained_qualified_observation_only": True,
        "capacity_QC_failure_vs_absent_future_record_boundary": (
            "recorded noneligible rows are QC failures; absence of a later row cannot "
            "distinguish no scheduled check, missing visit, or early termination"
        ),
        "common_schedule_sensitivity_executed": False,
        "entry_shift_sensitivity_executed": False,
        "measurement_comparability_increment": 0,
        "model_ready_family_increment": 0,
    }


def recertify_michigan_development_input(
    source: MichiganDevelopmentInput,
    *,
    pseudonym_key: bytes,
) -> MichiganRecertificationCandidateResult:
    """Derive the complete 40-cell/four-variant candidate result in memory."""

    _validate_input_bundle(source)
    if not isinstance(pseudonym_key, bytes) or len(pseudonym_key) != 32:
        raise MichiganA35R1CandidateError("pseudonym key must be exactly 32 bytes")

    prefixes: list[dict[str, Any]] = []
    endpoints_by_cell: list[dict[str, LeftTruncatedEndpoint]] = []
    visit_counts: list[int] = []
    post_entry_gaps: list[int] = []

    for cell in source.cells:
        anonymous_key = hmac_pseudonymous_cell_key(pseudonym_key, cell.physical_cell_id)
        prefix, prefix_complete, reference_complete, reference = _prefix_record(
            cell, anonymous_cell_key=anonymous_key
        )
        prefixes.append(prefix)
        variants = derive_standard_variants(
            cell.observations,
            source_family_id=SOURCE_FAMILY_ID,
            anonymous_cell_key=anonymous_key,
            landmark_mode=DENSE_EXACT_P100,
            semantic_qc_pass=not cell.endpoint_semantic_failure_codes,
            prefix_complete=prefix_complete,
            reference_complete=reference_complete,
            reference_capacity_Ah=reference,
            landmark_coordinate=LANDMARK_COORDINATE,
            event_search_start_coordinate=EVENT_SEARCH_START_COORDINATE,
        )
        for endpoint in variants.values():
            if endpoint.at_risk and not (
                endpoint.entry_mode == "exact_p100_entry"
                and endpoint.entry_absolute_coordinate == LANDMARK_COORDINATE
                and endpoint.entry_remaining_coordinate == 0
                and endpoint.left_risk_confirmation_anchor_coordinate
                == LANDMARK_COORDINATE
                and endpoint.right_risk_confirmation_anchor_coordinate
                == LANDMARK_COORDINATE
            ):
                raise MichiganA35R1CandidateError(
                    "dense Michigan at-risk rows must enter exactly at p100"
                )
        endpoints_by_cell.append(variants)
        visit_counts.append(len(cell.observations))
        post_coordinates = [
            item.coordinate
            for item in cell.observations
            if item.coordinate > LANDMARK_COORDINATE
        ]
        anchor_sequence = [LANDMARK_COORDINATE, *post_coordinates]
        post_entry_gaps.extend(
            right - left
            for left, right in zip(anchor_sequence, anchor_sequence[1:])
            if right > left
        )

    prefixes.sort(key=lambda row: str(row["anonymous_cell_key"]))
    endpoints_by_cell.sort(
        key=lambda row: str(next(iter(row.values())).anonymous_cell_key)
    )
    flows = aggregate_standard_variant_flows(
        endpoints_by_cell, expected_source_family_id=SOURCE_FAMILY_ID
    )
    endpoint_records = tuple(
        endpoint.to_dict()
        for row in endpoints_by_cell
        for variant_id in EXPECTED_VARIANT_IDS
        for endpoint in (row[variant_id],)
    )
    primary = flows["primary_80"]
    primary_at_risk = int(primary["terminal_reason_counts"]["at_risk"])
    primary_events = int(primary["interval_event"])
    capacity_observation_audit = _capacity_observation_process_audit(source)
    unknown_or_malformed_reason_count = sum(
        int(
            domain["row_classification_counts"].get(
                "capacity_reason_unknown_or_malformed", 0
            )
        )
        for domain in capacity_observation_audit["domain_counts"].values()
    )
    metadata_contract_failure_count = sum(
        int(domain["metadata_contract_failure_row_count"])
        for domain in capacity_observation_audit["domain_counts"].values()
    )
    support_pass = (
        primary_at_risk >= 25
        and primary_events >= 25
        and metadata_contract_failure_count == 0
    )
    entry_counts = {
        variant_id: {
            "exact_p100_entry": sum(
                endpoint.entry_mode == "exact_p100_entry"
                for row in endpoints_by_cell
                for endpoint in (row[variant_id],)
            ),
            "excluded_entry_null": sum(
                endpoint.entry_mode is None
                for row in endpoints_by_cell
                for endpoint in (row[variant_id],)
            ),
            "nonzero_entry_remaining": sum(
                endpoint.entry_remaining_coordinate not in {None, 0}
                for row in endpoints_by_cell
                for endpoint in (row[variant_id],)
            ),
        }
        for variant_id in EXPECTED_VARIANT_IDS
    }
    event_widths = {
        variant_id: _distribution(
            endpoint.event_interval_width
            for row in endpoints_by_cell
            for endpoint in (row[variant_id],)
            if endpoint.event_interval_width is not None
        )
        for variant_id in EXPECTED_VARIANT_IDS
    }
    right_censor_followup = {
        variant_id: _distribution(
            endpoint.right_censor_bound - LANDMARK_COORDINATE
            for row in endpoints_by_cell
            for endpoint in (row[variant_id],)
            if endpoint.right_censor_bound is not None
        )
        for variant_id in EXPECTED_VARIANT_IDS
    }
    aggregate: dict[str, Any] = {
        "schema_version": "lifetwin.michigan_a35r1.aggregate.v0.1",
        "run_id": RUN_ID,
        "source_family_id": SOURCE_FAMILY_ID,
        "evidence_role": "post_result_mechanical_development_correction_not_confirmation",
        "ITT_physical_cell_count": EXPECTED_ITT_CELL_COUNT,
        "endpoint_row_count": len(endpoint_records),
        "prefix_record_count": len(prefixes),
        "standard_variant_ids": list(EXPECTED_VARIANT_IDS),
        "variant_flows": flows,
        "entry_mode_diagnostics": entry_counts,
        "primary_support_gate": {
            "variant": "primary_80",
            "minimum_at_risk": 25,
            "minimum_interval_events": 25,
            "observed_at_risk": primary_at_risk,
            "observed_interval_events": primary_events,
            "unknown_or_malformed_capacity_reason_rows": (
                unknown_or_malformed_reason_count
            ),
            "capacity_metadata_contract_failure_rows": (
                metadata_contract_failure_count
            ),
            "unknown_capacity_reason_requires_scientific_gate_failure": True,
            "any_capacity_metadata_contract_failure_requires_scientific_gate_failure": (
                True
            ),
            "scientific_support_gate_status": (
                "passed_support_gate" if support_pass else "failed_support_gate"
            ),
        },
        "inspection_process_diagnostics": {
            "landmark_mode": DENSE_EXACT_P100,
            "planned_schedule_provenance": "not_established_by_candidate_adapter",
            "coarsening_at_random_assumption_empirically_proven": False,
            "qualified_visit_count_distribution": _distribution(visit_counts),
            "entry_delay_distribution": _distribution(
                endpoint.entry_remaining_coordinate
                for row in endpoints_by_cell
                for endpoint in (row["primary_80"],)
                if endpoint.entry_remaining_coordinate is not None
            ),
            "post_entry_inspection_gap_distribution": _distribution(post_entry_gaps),
            "event_interval_width_distribution_by_variant": event_widths,
            "right_censor_followup_distribution_by_variant": right_censor_followup,
            "common_schedule_sensitivity_executed": False,
            "post_p100_schedule_used_as_prediction_feature": False,
            "capacity_row_reason_and_position_audit": capacity_observation_audit,
        },
        "pseudonymization_domain": (
            "lifetwin.michigan.a35r1.reproducible_pseudonym.v1"
        ),
        "pseudonym_key_sha256": hashlib.sha256(pseudonym_key).hexdigest(),
        "pseudonym_key_exported": False,
        "pseudonymous_not_privacy_anonymous": True,
        "pseudonymous_row_keys_byte_reproducible_from_bound_public_inputs": True,
        "plain_cell_identity_exported": False,
        "prefix_and_endpoint_artifacts_separated": True,
        "suffix_invariance_scope": (
            "valid_routable_cycle_coordinates; an unparseable coordinate fails "
            "the whole run before any prefix is published"
        ),
        "support_pass_equals_measurement_comparability": False,
        "analysis_eligible_comparable_family_increment": 0,
        "model_ready_family_increment": 0,
        "training_authorized": False,
        "prediction_commitment_authorized": False,
        "holdout_scoring_authorized": False,
        "candidate_implementation_is_model_performance_evidence": False,
    }

    physical_ids = {cell.physical_cell_id for cell in source.cells}
    _assert_no_plain_identity(prefixes, physical_ids)
    _assert_no_plain_identity(endpoint_records, physical_ids)
    _assert_no_plain_identity(aggregate, physical_ids)
    if len(endpoint_records) != EXPECTED_ITT_CELL_COUNT * len(EXPECTED_VARIANT_IDS):
        raise MichiganA35R1CandidateError("endpoint ITT row conservation failed")
    if any(flow["total"] != EXPECTED_ITT_CELL_COUNT for flow in flows.values()):
        raise MichiganA35R1CandidateError("variant ITT flow does not retain 40 cells")
    return MichiganRecertificationCandidateResult(
        prefix_records=tuple(prefixes),
        endpoint_records=endpoint_records,
        endpoint_objects_by_cell=tuple(endpoints_by_cell),
        aggregate=aggregate,
    )


def assert_suffix_invariant_prefix(
    before: MichiganDevelopmentInput,
    after: MichiganDevelopmentInput,
    *,
    pseudonym_key: bytes,
) -> None:
    """Fail if any suffix-only perturbation changes canonical prefix bytes."""

    before_result = recertify_michigan_development_input(
        before, pseudonym_key=pseudonym_key
    )
    after_result = recertify_michigan_development_input(
        after, pseudonym_key=pseudonym_key
    )
    if prefix_jsonl_bytes(before_result.prefix_records) != prefix_jsonl_bytes(
        after_result.prefix_records
    ):
        raise MichiganA35R1CandidateError(
            "post-p100 perturbation changed the candidate prefix artifact"
        )
