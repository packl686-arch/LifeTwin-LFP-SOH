"""Nonexecuting Stanford numeric/QC and interval-support audit for A30."""

from __future__ import annotations

import hashlib
import math
import pickletools
from collections import Counter
from dataclasses import dataclass, field
from numbers import Real
from pathlib import Path, PurePosixPath
from statistics import median
from typing import BinaryIO, Callable, Iterable
from zipfile import BadZipFile, ZipFile

from lifetwin.data.interval_endpoint_left_truncation_a30 import (
    CapacityObservationA30,
    IntervalEndpointA30,
    aggregate_endpoint_flow_a30,
    derive_interval_endpoint_a30,
)


EXPECTED_MEMBER_COUNT_A30 = 181
SOURCE_FAMILY_ID_A30 = "STANFORD_PROCESSED_SELECTED_181"
EVIDENCE_ROLE_A30 = "development_only_processed_selected_cohort_sensitivity"
COORDINATE_CLASS_A30 = "BatteryLife_v11_processed_one_based_cycle_data_sequence"
MEASUREMENT_CLASS_A30 = (
    "BatteryLife_v11_processed_standardized_aging_discharge_capacity_"
    "per_recorded_cycle"
)
EXPECTED_NOMINAL_CAPACITY_AH = 0.24
NOMINAL_TOLERANCE_AH = 1e-12
ANONYMIZATION_SALT_A30 = "lifetwin-v2.1-a30-stanford-processed-181"
REQUIRED_ARRAY_KEYS_A30 = (
    "current_in_A",
    "voltage_in_V",
    "charge_capacity_in_Ah",
    "discharge_capacity_in_Ah",
    "time_in_s",
)
OPTIONAL_ARRAY_KEYS_A30 = (
    "temperature_in_C",
    "internal_resistance_in_ohm",
)
FEATURE_COLUMNS_A30 = (
    "soh_cycle_1",
    "soh_cycle_10",
    "soh_cycle_p",
    "delta_soh_cycle_1_to_p",
    "least_squares_slope_cycles_1_to_p",
    "least_squares_slope_last_10_cycles",
    "mean_first_difference",
    "variance_first_difference_ddof_0",
    "natural_log_variance_delta_soh_cycle_10_to_p_with_floor_1e-12",
    "minimum_soh_1_to_p",
    "maximum_soh_1_to_p",
    "mean_soh_1_to_p",
    "standard_deviation_soh_1_to_p_ddof_0",
)
ENDPOINT_VARIANTS_A30 = (
    ("primary80_first_crossing_primary_reference", 0.80, False, "primary"),
    ("persistence80_primary_reference", 0.80, True, "primary"),
    ("threshold79_primary_reference", 0.79, False, "primary"),
    ("threshold81_primary_reference", 0.81, False, "primary"),
    ("primary80_nominal_0p24_reference_sensitivity", 0.80, False, "nominal"),
)
PREFIX_ALLOWED_FIELDS_A30 = frozenset(
    {
        "anonymous_cell_hash",
        "source_family_id",
        "evidence_role",
        "coordinate_class",
        "landmark_position",
        "reference_capacity_Ah",
        "normalized_capacity_positions_1_to_100",
        "frozen_early_features",
    }
)
ENDPOINT_ALLOWED_FIELDS_A30 = frozenset(
    {
        "anonymous_cell_hash",
        "source_family_id",
        "evidence_role",
        "coordinate_class",
        "measurement_class",
        "endpoint_variants",
    }
)
FORBIDDEN_RECONSTRUCTION_OPCODES_A30 = frozenset(
    {
        "GLOBAL",
        "STACK_GLOBAL",
        "REDUCE",
        "NEWOBJ",
        "NEWOBJ_EX",
        "BUILD",
        "OBJ",
        "INST",
        "EXT1",
        "EXT2",
        "EXT4",
        "PERSID",
        "BINPERSID",
    }
)


class StanfordNumericIntervalA30Error(ValueError):
    """Raised when A30 cannot interpret or conserve evidence fail closed."""


@dataclass(frozen=True, slots=True)
class _RefA30:
    container_id: int


@dataclass(slots=True)
class _NumericSummaryA30:
    item_count: int = 0
    real_count: int = 0
    boolean_count: int = 0
    nonnumeric_count: int = 0
    nonfinite_count: int = 0
    negative_count: int = 0
    zero_count: int = 0
    minimum: float | None = None
    maximum: float | None = None
    first: float | None = None
    last: float | None = None
    nondecreasing: bool = True

    def add(self, value: object) -> None:
        self.item_count += 1
        if isinstance(value, bool):
            self.boolean_count += 1
            return
        if not isinstance(value, Real):
            self.nonnumeric_count += 1
            return
        numeric = float(value)
        self.real_count += 1
        if not math.isfinite(numeric):
            self.nonfinite_count += 1
            return
        if self.first is None:
            self.first = numeric
        if self.last is not None and numeric < self.last:
            self.nondecreasing = False
        self.last = numeric
        self.minimum = numeric if self.minimum is None else min(self.minimum, numeric)
        self.maximum = numeric if self.maximum is None else max(self.maximum, numeric)
        self.negative_count += int(numeric < 0.0)
        self.zero_count += int(numeric == 0.0)

    @property
    def finite_real_only(self) -> bool:
        return (
            self.item_count == self.real_count
            and self.boolean_count == 0
            and self.nonnumeric_count == 0
            and self.nonfinite_count == 0
        )


@dataclass(slots=True)
class _ContainerA30:
    kind: str
    mapping: dict[str, object] = field(default_factory=dict)
    sequence_refs: list[int] = field(default_factory=list)
    sequence_numeric: _NumericSummaryA30 = field(
        default_factory=_NumericSummaryA30
    )
    sequence_noncontainer_nonnumeric_count: int = 0
    duplicate_mapping_key_count: int = 0


@dataclass(frozen=True)
class _ParsedPickleA30:
    root: _RefA30
    containers: dict[int, _ContainerA30]
    protocol: int | None
    opcode_counts: dict[str, int]


@dataclass(frozen=True)
class _MemberNumericA30:
    raw_cell_id: str
    anonymous_cell_hash: str
    semantic_qc_pass: bool
    semantic_failure_codes: tuple[str, ...]
    already_spent_cycles: int | None
    capacities_Ah: tuple[float, ...]
    primary_reference_complete: bool
    primary_reference_capacity_Ah: float | None
    five_to_nine_reference_only: bool
    cycle_number_duplicate_count: int
    cycle_number_decrease_count: int
    cycle_number_forward_gap_count: int
    capacity_ratio_bin_counts: dict[str, int]
    prefix_row: dict[str, object] | None
    endpoint_row: dict[str, object]
    endpoint_outcomes: tuple[IntervalEndpointA30, ...]


_MARK_A30 = object()


def _mark_index(stack: list[object]) -> int:
    for index in range(len(stack) - 1, -1, -1):
        if stack[index] is _MARK_A30:
            return index
    raise StanfordNumericIntervalA30Error("pickle MARK is absent")


def _memo_index(argument: object) -> int:
    try:
        result = int(argument)
    except (TypeError, ValueError) as exc:
        raise StanfordNumericIntervalA30Error("invalid memo index") from exc
    if result < 0:
        raise StanfordNumericIntervalA30Error("negative memo index")
    return result


def _new_container(
    containers: dict[int, _ContainerA30], kind: str
) -> _RefA30:
    container_id = len(containers)
    containers[container_id] = _ContainerA30(kind=kind)
    return _RefA30(container_id)


def _container(
    value: object,
    containers: dict[int, _ContainerA30],
    *,
    kind: str | None = None,
) -> _ContainerA30:
    if not isinstance(value, _RefA30) or value.container_id not in containers:
        raise StanfordNumericIntervalA30Error("value is not a known container")
    result = containers[value.container_id]
    if kind is not None and result.kind != kind:
        raise StanfordNumericIntervalA30Error("container kind mismatch")
    return result


def _extend_sequence(container: _ContainerA30, values: Iterable[object]) -> None:
    for value in values:
        if isinstance(value, _RefA30):
            container.sequence_refs.append(value.container_id)
        elif isinstance(value, (Real, bool)):
            container.sequence_numeric.add(value)
        else:
            container.sequence_numeric.item_count += 1
            container.sequence_numeric.nonnumeric_count += 1
            container.sequence_noncontainer_nonnumeric_count += 1


def _extend_mapping(container: _ContainerA30, values: list[object]) -> None:
    if len(values) % 2:
        raise StanfordNumericIntervalA30Error("mapping mutation has odd arity")
    for index in range(0, len(values), 2):
        key = values[index]
        if not isinstance(key, str):
            raise StanfordNumericIntervalA30Error("mapping key is not a string")
        if key in container.mapping:
            container.duplicate_mapping_key_count += 1
            raise StanfordNumericIntervalA30Error("duplicate mapping key")
        container.mapping[key] = values[index + 1]


def parse_pickle_numeric_stream_a30(stream: BinaryIO) -> _ParsedPickleA30:
    """Interpret built-in Pickle containers/scalars without object reconstruction."""

    stack: list[object] = []
    memo: dict[int, object] = {}
    containers: dict[int, _ContainerA30] = {}
    opcode_counts: Counter[str] = Counter()
    protocol: int | None = None
    root: object | None = None
    for opcode, argument, _position in pickletools.genops(stream):
        name = opcode.name
        opcode_counts[name] += 1
        if name in FORBIDDEN_RECONSTRUCTION_OPCODES_A30:
            raise StanfordNumericIntervalA30Error(
                f"forbidden reconstruction/reference opcode: {name}"
            )
        if name == "PROTO":
            protocol = int(argument)
        elif name == "FRAME":
            continue
        elif name == "MARK":
            stack.append(_MARK_A30)
        elif name in {
            "SHORT_BINUNICODE",
            "BINUNICODE",
            "BINUNICODE8",
            "UNICODE",
            "STRING",
        }:
            stack.append(str(argument))
        elif name in {"BINFLOAT", "FLOAT"}:
            stack.append(float(argument))
        elif name in {"BININT", "BININT1", "BININT2", "INT", "LONG"}:
            stack.append(int(argument))
        elif name in {"LONG1", "LONG4"}:
            stack.append(int(argument))
        elif name == "NEWTRUE":
            stack.append(True)
        elif name == "NEWFALSE":
            stack.append(False)
        elif name == "NONE":
            stack.append(None)
        elif name in {"EMPTY_DICT", "EMPTY_LIST", "EMPTY_TUPLE", "EMPTY_SET"}:
            kind = {
                "EMPTY_DICT": "dict",
                "EMPTY_LIST": "list",
                "EMPTY_TUPLE": "tuple",
                "EMPTY_SET": "set",
            }[name]
            stack.append(_new_container(containers, kind))
        elif name in {"LIST", "TUPLE", "FROZENSET"}:
            mark = _mark_index(stack)
            ref = _new_container(
                containers,
                {"LIST": "list", "TUPLE": "tuple", "FROZENSET": "set"}[name],
            )
            _extend_sequence(
                _container(ref, containers), stack[mark + 1 :]
            )
            del stack[mark:]
            stack.append(ref)
        elif name == "DICT":
            mark = _mark_index(stack)
            ref = _new_container(containers, "dict")
            _extend_mapping(
                _container(ref, containers, kind="dict"), stack[mark + 1 :]
            )
            del stack[mark:]
            stack.append(ref)
        elif name in {"TUPLE1", "TUPLE2", "TUPLE3"}:
            width = int(name[-1])
            if len(stack) < width:
                raise StanfordNumericIntervalA30Error("tuple stack underflow")
            values = stack[-width:]
            del stack[-width:]
            ref = _new_container(containers, "tuple")
            _extend_sequence(_container(ref, containers), values)
            stack.append(ref)
        elif name == "APPEND":
            if len(stack) < 2:
                raise StanfordNumericIntervalA30Error("APPEND stack underflow")
            value = stack.pop()
            _extend_sequence(_container(stack[-1], containers, kind="list"), [value])
        elif name in {"APPENDS", "ADDITEMS"}:
            mark = _mark_index(stack)
            if mark == 0:
                raise StanfordNumericIntervalA30Error("sequence target is absent")
            expected_kind = "list" if name == "APPENDS" else "set"
            _extend_sequence(
                _container(stack[mark - 1], containers, kind=expected_kind),
                stack[mark + 1 :],
            )
            del stack[mark:]
        elif name == "SETITEM":
            if len(stack) < 3:
                raise StanfordNumericIntervalA30Error("SETITEM stack underflow")
            _extend_mapping(
                _container(stack[-3], containers, kind="dict"), stack[-2:]
            )
            del stack[-2:]
        elif name == "SETITEMS":
            mark = _mark_index(stack)
            if mark == 0:
                raise StanfordNumericIntervalA30Error("SETITEMS target is absent")
            _extend_mapping(
                _container(stack[mark - 1], containers, kind="dict"),
                stack[mark + 1 :],
            )
            del stack[mark:]
        elif name == "MEMOIZE":
            if not stack:
                raise StanfordNumericIntervalA30Error("MEMOIZE stack underflow")
            memo[len(memo)] = stack[-1]
        elif name in {"PUT", "BINPUT", "LONG_BINPUT"}:
            if not stack:
                raise StanfordNumericIntervalA30Error("memo PUT stack underflow")
            memo[_memo_index(argument)] = stack[-1]
        elif name in {"GET", "BINGET", "LONG_BINGET"}:
            index = _memo_index(argument)
            if index not in memo:
                raise StanfordNumericIntervalA30Error("memo GET index is unknown")
            stack.append(memo[index])
        elif name == "POP":
            if not stack:
                raise StanfordNumericIntervalA30Error("POP stack underflow")
            stack.pop()
        elif name == "POP_MARK":
            mark = _mark_index(stack)
            del stack[mark:]
        elif name == "DUP":
            if not stack:
                raise StanfordNumericIntervalA30Error("DUP stack underflow")
            stack.append(stack[-1])
        elif name == "STOP":
            if not stack:
                raise StanfordNumericIntervalA30Error("STOP has no root")
            root = stack[-1]
        else:
            raise StanfordNumericIntervalA30Error(f"unsupported opcode: {name}")
    if not isinstance(root, _RefA30):
        raise StanfordNumericIntervalA30Error("Pickle root is not a container")
    if _container(root, containers).kind != "dict":
        raise StanfordNumericIntervalA30Error("Pickle root is not a mapping")
    return _ParsedPickleA30(
        root=root,
        containers=containers,
        protocol=protocol,
        opcode_counts=dict(sorted(opcode_counts.items())),
    )


def _exact_real(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, Real):
        return None
    result = float(value)
    return result if math.isfinite(result) else None


def _exact_nonnegative_integer(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, Real):
        return None
    numeric = float(value)
    if not math.isfinite(numeric) or numeric < 0.0 or not numeric.is_integer():
        return None
    return int(numeric)


def _exact_integer(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, Real):
        return None
    numeric = float(value)
    if not math.isfinite(numeric) or not numeric.is_integer():
        return None
    return int(numeric)


def _list_summary(
    value: object, containers: dict[int, _ContainerA30]
) -> _NumericSummaryA30 | None:
    if not isinstance(value, _RefA30):
        return None
    container = _container(value, containers)
    if container.kind != "list" or container.sequence_refs:
        return None
    return container.sequence_numeric


def _slope(values: list[float], *, first_position: int) -> float:
    positions = [float(first_position + index) for index in range(len(values))]
    mean_x = sum(positions) / len(positions)
    mean_y = sum(values) / len(values)
    denominator = sum((value - mean_x) ** 2 for value in positions)
    if denominator <= 0.0:
        raise StanfordNumericIntervalA30Error("feature slope denominator is zero")
    return sum(
        (x_value - mean_x) * (y_value - mean_y)
        for x_value, y_value in zip(positions, values)
    ) / denominator


def _variance(values: list[float]) -> float:
    center = sum(values) / len(values)
    return sum((value - center) ** 2 for value in values) / len(values)


def _prefix_features(normalized: list[float]) -> dict[str, float]:
    if len(normalized) != 100:
        raise StanfordNumericIntervalA30Error("prefix must contain positions 1..100")
    differences = [
        right - left for left, right in zip(normalized, normalized[1:])
    ]
    delta_from_10 = [value - normalized[9] for value in normalized[9:]]
    variance_delta = _variance(delta_from_10)
    features = {
        "soh_cycle_1": normalized[0],
        "soh_cycle_10": normalized[9],
        "soh_cycle_p": normalized[-1],
        "delta_soh_cycle_1_to_p": normalized[-1] - normalized[0],
        "least_squares_slope_cycles_1_to_p": _slope(
            normalized, first_position=1
        ),
        "least_squares_slope_last_10_cycles": _slope(
            normalized[-10:], first_position=91
        ),
        "mean_first_difference": sum(differences) / len(differences),
        "variance_first_difference_ddof_0": _variance(differences),
        "natural_log_variance_delta_soh_cycle_10_to_p_with_floor_1e-12": (
            math.log(max(variance_delta, 1e-12))
        ),
        "minimum_soh_1_to_p": min(normalized),
        "maximum_soh_1_to_p": max(normalized),
        "mean_soh_1_to_p": sum(normalized) / len(normalized),
        "standard_deviation_soh_1_to_p_ddof_0": math.sqrt(
            _variance(normalized)
        ),
    }
    if tuple(features) != FEATURE_COLUMNS_A30 or not all(
        math.isfinite(value) for value in features.values()
    ):
        raise StanfordNumericIntervalA30Error("frozen prefix feature set drifted")
    return features


def _anonymous_hash(raw_cell_id: str) -> str:
    return hashlib.sha256(
        f"{ANONYMIZATION_SALT_A30}\0{raw_cell_id}".encode("utf-8")
    ).hexdigest()


def _ratio_bin(ratio: float) -> str:
    if ratio < 0.5:
        return "[0,0.5)"
    if ratio <= 1.25:
        return "[0.5,1.25]"
    if ratio <= 2.0:
        return "(1.25,2.0]"
    return "(2.0,infinity)"


def _cycle_capacity_and_number(
    record_ref: _RefA30,
    containers: dict[int, _ContainerA30],
) -> tuple[float | None, int | None, set[str], dict[str, int]]:
    record = _container(record_ref, containers, kind="dict")
    failures: set[str] = set()
    summaries: dict[str, _NumericSummaryA30] = {}
    for key in REQUIRED_ARRAY_KEYS_A30:
        summary = _list_summary(record.mapping.get(key), containers)
        if summary is None:
            failures.add(f"{key}::not_exact_numeric_list")
        else:
            summaries[key] = summary
    lengths = {summary.item_count for summary in summaries.values()}
    if len(summaries) != len(REQUIRED_ARRAY_KEYS_A30):
        failures.add("required_array_missing_or_wrong_type")
    elif len(lengths) != 1:
        failures.add("required_array_length_mismatch")
    elif next(iter(lengths)) < 2:
        failures.add("required_array_length_below_2")
    for key, summary in summaries.items():
        if not summary.finite_real_only:
            failures.add(f"{key}::nonfinite_boolean_or_nonnumeric")
    time_summary = summaries.get("time_in_s")
    if time_summary is not None and time_summary.finite_real_only:
        if not time_summary.nondecreasing:
            failures.add("time_in_s::decrease")
        if (
            time_summary.first is None
            or time_summary.last is None
            or time_summary.last <= time_summary.first
        ):
            failures.add("time_in_s::nonpositive_span")
    for key in ("charge_capacity_in_Ah", "discharge_capacity_in_Ah"):
        summary = summaries.get(key)
        if summary is not None and summary.negative_count:
            failures.add(f"{key}::negative_value")
    discharge = summaries.get("discharge_capacity_in_Ah")
    capacity = (
        discharge.maximum
        if discharge is not None
        and discharge.finite_real_only
        and discharge.negative_count == 0
        and discharge.maximum is not None
        and discharge.maximum > 0.0
        else None
    )
    if capacity is None:
        failures.add("discharge_capacity_in_Ah::nonpositive_or_invalid_maximum")
    required_length = next(iter(lengths)) if len(lengths) == 1 else None
    for key in OPTIONAL_ARRAY_KEYS_A30:
        value = record.mapping.get(key)
        if value is None:
            continue
        summary = _list_summary(value, containers)
        if summary is None:
            failures.add(f"{key}::not_null_or_exact_list")
            continue
        if required_length is not None and summary.item_count != required_length:
            failures.add(f"{key}::length_mismatch")
        if not summary.finite_real_only:
            failures.add(f"{key}::nonfinite_boolean_or_nonnumeric")
        if key == "internal_resistance_in_ohm" and summary.negative_count:
            failures.add(f"{key}::negative_value")
    cycle_number = _exact_integer(record.mapping.get("cycle_number"))
    if cycle_number is None:
        failures.add("cycle_number::not_exact_integer")
    diagnostics = {
        "required_array_length": required_length or 0,
        "capacity_ratio_above_2": int(
            capacity is not None
            and capacity / EXPECTED_NOMINAL_CAPACITY_AH > 2.0
        ),
    }
    return capacity, cycle_number, failures, diagnostics


def _evaluate_member(
    parsed: _ParsedPickleA30,
) -> _MemberNumericA30:
    root = _container(parsed.root, parsed.containers, kind="dict")
    raw_cell_id = root.mapping.get("cell_id")
    if not isinstance(raw_cell_id, str) or not raw_cell_id.strip():
        raise StanfordNumericIntervalA30Error("cell_id is not a nonempty string")
    anonymous = _anonymous_hash(raw_cell_id)
    failures: set[str] = set()
    nominal = _exact_real(root.mapping.get("nominal_capacity_in_Ah"))
    if nominal is None or abs(nominal - EXPECTED_NOMINAL_CAPACITY_AH) > NOMINAL_TOLERANCE_AH:
        failures.add("nominal_capacity_Ah::mismatch_or_invalid")
    already_spent = _exact_nonnegative_integer(
        root.mapping.get("already_spent_cycles")
    )
    if already_spent is None:
        failures.add("already_spent_cycles::missing_or_invalid")
    cycle_data_value = root.mapping.get("cycle_data")
    if not isinstance(cycle_data_value, _RefA30):
        raise StanfordNumericIntervalA30Error("cycle_data is not a list reference")
    cycle_data = _container(cycle_data_value, parsed.containers, kind="list")
    if (
        cycle_data.sequence_numeric.item_count
        or cycle_data.sequence_noncontainer_nonnumeric_count
        or not cycle_data.sequence_refs
    ):
        raise StanfordNumericIntervalA30Error("cycle_data is empty or nonmapping")
    capacities: list[float] = []
    cycle_numbers: list[int] = []
    ratio_bins: Counter[str] = Counter()
    for record_id in cycle_data.sequence_refs:
        record = _container(_RefA30(record_id), parsed.containers)
        if record.kind != "dict":
            raise StanfordNumericIntervalA30Error("cycle_data element is not a mapping")
        capacity, cycle_number, cycle_failures, diagnostics = (
            _cycle_capacity_and_number(_RefA30(record_id), parsed.containers)
        )
        failures.update(cycle_failures)
        if capacity is not None:
            capacities.append(capacity)
            ratio_bins[_ratio_bin(capacity / EXPECTED_NOMINAL_CAPACITY_AH)] += 1
        if cycle_number is not None:
            cycle_numbers.append(cycle_number)
        if diagnostics["capacity_ratio_above_2"]:
            failures.add("capacity_unit_scale_ratio_above_2")
    if len(capacities) != len(cycle_data.sequence_refs):
        failures.add("one_or_more_cycle_capacities_invalid")
    if len(cycle_numbers) != len(cycle_data.sequence_refs):
        failures.add("one_or_more_cycle_numbers_invalid")
    duplicates = len(cycle_numbers) - len(set(cycle_numbers))
    decreases = sum(
        right < left for left, right in zip(cycle_numbers, cycle_numbers[1:])
    )
    gaps = sum(
        right - left > 1 for left, right in zip(cycle_numbers, cycle_numbers[1:])
    )
    if duplicates:
        failures.add("cycle_number::duplicate")
    if decreases:
        failures.add("cycle_number::decrease")
    semantic_pass = not failures
    primary_reference_complete = semantic_pass and len(capacities) >= 10
    primary_reference = (
        float(median(capacities[:10])) if primary_reference_complete else None
    )
    five_to_nine = semantic_pass and 5 <= len(capacities) <= 9
    observations = (
        [
            CapacityObservationA30(index, capacity)
            for index, capacity in enumerate(capacities, start=1)
        ]
        if semantic_pass
        else []
    )
    outcomes: list[IntervalEndpointA30] = []
    for endpoint_id, threshold, persistence, reference_kind in ENDPOINT_VARIANTS_A30:
        if reference_kind == "primary":
            reference_complete = primary_reference_complete
            reference = primary_reference
        else:
            reference_complete = semantic_pass
            reference = EXPECTED_NOMINAL_CAPACITY_AH if semantic_pass else None
        outcomes.append(
            derive_interval_endpoint_a30(
                observations,
                endpoint_id=endpoint_id,
                semantic_qc_pass=semantic_pass,
                reference_complete=reference_complete,
                reference_capacity_Ah=reference,
                landmark_coordinate=100,
                threshold_fraction=threshold,
                persistence_required=persistence,
            )
        )
    prefix_row: dict[str, object] | None = None
    if semantic_pass and primary_reference_complete and len(capacities) >= 100:
        assert primary_reference is not None
        normalized = [value / primary_reference for value in capacities[:100]]
        prefix_row = {
            "anonymous_cell_hash": anonymous,
            "source_family_id": SOURCE_FAMILY_ID_A30,
            "evidence_role": EVIDENCE_ROLE_A30,
            "coordinate_class": COORDINATE_CLASS_A30,
            "landmark_position": 100,
            "reference_capacity_Ah": primary_reference,
            "normalized_capacity_positions_1_to_100": normalized,
            "frozen_early_features": _prefix_features(normalized),
        }
        validate_prefix_row_a30(prefix_row)
    endpoint_row = {
        "anonymous_cell_hash": anonymous,
        "source_family_id": SOURCE_FAMILY_ID_A30,
        "evidence_role": EVIDENCE_ROLE_A30,
        "coordinate_class": COORDINATE_CLASS_A30,
        "measurement_class": MEASUREMENT_CLASS_A30,
        "endpoint_variants": [outcome.to_dict() for outcome in outcomes],
    }
    validate_endpoint_row_a30(endpoint_row)
    return _MemberNumericA30(
        raw_cell_id=raw_cell_id,
        anonymous_cell_hash=anonymous,
        semantic_qc_pass=semantic_pass,
        semantic_failure_codes=tuple(sorted(failures)),
        already_spent_cycles=already_spent,
        capacities_Ah=tuple(capacities),
        primary_reference_complete=primary_reference_complete,
        primary_reference_capacity_Ah=primary_reference,
        five_to_nine_reference_only=five_to_nine,
        cycle_number_duplicate_count=duplicates,
        cycle_number_decrease_count=decreases,
        cycle_number_forward_gap_count=gaps,
        capacity_ratio_bin_counts=dict(sorted(ratio_bins.items())),
        prefix_row=prefix_row,
        endpoint_row=endpoint_row,
        endpoint_outcomes=tuple(outcomes),
    )


def validate_prefix_row_a30(row: dict[str, object]) -> None:
    if set(row) != PREFIX_ALLOWED_FIELDS_A30:
        raise StanfordNumericIntervalA30Error("prefix release fields drifted")
    anonymous = row.get("anonymous_cell_hash")
    if not isinstance(anonymous, str) or len(anonymous) != 64:
        raise StanfordNumericIntervalA30Error("prefix anonymous hash is invalid")
    normalized = row.get("normalized_capacity_positions_1_to_100")
    if not isinstance(normalized, list) or len(normalized) != 100:
        raise StanfordNumericIntervalA30Error("prefix sequence length drifted")
    features = row.get("frozen_early_features")
    if not isinstance(features, dict) or tuple(features) != FEATURE_COLUMNS_A30:
        raise StanfordNumericIntervalA30Error("prefix feature fields drifted")
    forbidden_fragments = (
        "event",
        "censor",
        "followup",
        "right_bound",
        "left_bound",
        "future",
        "endpoint",
        "already_spent",
        "cell_id",
        "cycle_life",
        "split",
    )
    if any(fragment in key.casefold() for key in row for fragment in forbidden_fragments):
        raise StanfordNumericIntervalA30Error("prefix release contains a forbidden field")


def validate_endpoint_row_a30(row: dict[str, object]) -> None:
    if set(row) != ENDPOINT_ALLOWED_FIELDS_A30:
        raise StanfordNumericIntervalA30Error("endpoint release fields drifted")
    anonymous = row.get("anonymous_cell_hash")
    if not isinstance(anonymous, str) or len(anonymous) != 64:
        raise StanfordNumericIntervalA30Error("endpoint anonymous hash is invalid")
    variants = row.get("endpoint_variants")
    if not isinstance(variants, list) or len(variants) != len(ENDPOINT_VARIANTS_A30):
        raise StanfordNumericIntervalA30Error("endpoint variant set drifted")
    ids = [item.get("endpoint_id") for item in variants if isinstance(item, dict)]
    if ids != [item[0] for item in ENDPOINT_VARIANTS_A30]:
        raise StanfordNumericIntervalA30Error("endpoint variant order drifted")


def _linear_quantile(values: list[int], probability: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * probability
    lower = math.floor(index)
    upper = math.ceil(index)
    if lower == upper:
        return float(ordered[lower])
    fraction = index - lower
    return float(ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction)


def _aggregate_members(members: list[_MemberNumericA30]) -> dict[str, object]:
    failures: Counter[str] = Counter()
    ratio_bins: Counter[str] = Counter()
    already_spent_valid: list[int] = []
    cycle_duplicates = cycle_decreases = cycle_gaps = 0
    prefix_count = 0
    for member in members:
        failures.update(member.semantic_failure_codes)
        ratio_bins.update(member.capacity_ratio_bin_counts)
        if member.already_spent_cycles is not None:
            already_spent_valid.append(member.already_spent_cycles)
        cycle_duplicates += member.cycle_number_duplicate_count
        cycle_decreases += member.cycle_number_decrease_count
        cycle_gaps += member.cycle_number_forward_gap_count
        prefix_count += int(member.prefix_row is not None)
    flows: dict[str, object] = {}
    for variant_index, (endpoint_id, *_rest) in enumerate(ENDPOINT_VARIANTS_A30):
        flows[endpoint_id] = aggregate_endpoint_flow_a30(
            member.endpoint_outcomes[variant_index] for member in members
        )
    primary_flow = flows[ENDPOINT_VARIANTS_A30[0][0]]
    primary_reasons = primary_flow["terminal_reason_counts"]
    semantic_gate_pass = all(member.semantic_qc_pass for member in members)
    conservation_pass = all(
        flow["total_terminal_reason_equation_passed"]
        and flow["at_risk_event_censor_equation_passed"]
        and flow["stage_denominators_nonincreasing"]
        for flow in flows.values()
    )
    support_pass = bool(
        semantic_gate_pass
        and conservation_pass
        and primary_reasons["at_risk"] >= 25
        and primary_flow["interval_event"] >= 25
    )
    unique_already = sorted(set(already_spent_valid))
    already_summary = {
        "member_count": len(members),
        "valid_count": len(already_spent_valid),
        "invalid_count": len(members) - len(already_spent_valid),
        "zero_count": sum(value == 0 for value in already_spent_valid),
        "nonzero_count": sum(value != 0 for value in already_spent_valid),
        "unique_value_count": len(unique_already),
        "minimum": min(already_spent_valid) if already_spent_valid else None,
        "median": float(median(already_spent_valid)) if already_spent_valid else None,
        "maximum": max(already_spent_valid) if already_spent_valid else None,
        "q10": _linear_quantile(already_spent_valid, 0.10),
        "q90": _linear_quantile(already_spent_valid, 0.90),
        "heterogeneous_values": len(unique_already) > 1,
        "individual_values_exported": False,
        "main_coordinate_shifted": False,
    }
    return {
        "computation_status": "completed",
        "expected_member_count": EXPECTED_MEMBER_COUNT_A30,
        "completed_member_count": len(members),
        "semantic_QC_pass_member_count": sum(
            member.semantic_qc_pass for member in members
        ),
        "semantic_QC_failure_member_count": sum(
            not member.semantic_qc_pass for member in members
        ),
        "semantic_failure_code_counts": dict(sorted(failures.items())),
        "prefix_release_row_count": prefix_count,
        "endpoint_release_row_count": len(members),
        "already_spent_cycles_aggregate": already_summary,
        "stored_cycle_number_diagnostics": {
            "duplicate_count": cycle_duplicates,
            "decrease_count": cycle_decreases,
            "forward_gap_count": cycle_gaps,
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
        "variant_flows": flows,
        "all_variant_flow_conservation_passed": conservation_pass,
        "semantic_and_coordinate_QC_gate_status": (
            "passed" if semantic_gate_pass else "failed_or_blocked"
        ),
        "scientific_support_gate_status": "passed" if support_pass else "failed",
        "support_qualified_provisional_development_increment": int(support_pass),
        "measurement_comparability_status": "not_evaluated_blocked",
        "analysis_eligible_comparable_development_increment": 0,
        "holdout_family_increment": 0,
        "pickle_reconstruction_or_object_deserialization_executed": False,
        "third_party_split_labels_used": False,
        "training_or_model_selection_performed": False,
        "tests_or_hashes_equal_scientific_support": False,
    }


def audit_stanford_numeric_interval_a30(
    archive_path: str | Path,
    *,
    expected_member_count: int = EXPECTED_MEMBER_COUNT_A30,
    progress_callback: Callable[[int, int, bool], None] | None = None,
) -> dict[str, object]:
    """Audit every frozen member and return separate prefix/endpoint releases."""

    members: list[_MemberNumericA30] = []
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
            raise StanfordNumericIntervalA30Error(
                "Pickle member count differs from frozen cohort"
            )
        for ordinal, info in enumerate(infos, start=1):
            try:
                with archive.open(info, "r") as stream:
                    parsed = parse_pickle_numeric_stream_a30(stream)
                    trailing = stream.read()
                    if trailing:
                        raise StanfordNumericIntervalA30Error(
                            "Pickle member contains trailing bytes after STOP"
                        )
                member = _evaluate_member(parsed)
            except (
                BadZipFile,
                EOFError,
                OSError,
                StanfordNumericIntervalA30Error,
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
        raise StanfordNumericIntervalA30Error("anonymous member hashes are not unique")
    aggregate = _aggregate_members(members)
    aggregate["pickle_protocol_counts"] = dict(sorted(protocols.items()))
    aggregate["aggregate_opcode_name_counts"] = dict(
        sorted(aggregate_opcodes.items())
    )
    prefix_rows = [
        member.prefix_row for member in members if member.prefix_row is not None
    ]
    endpoint_rows = [member.endpoint_row for member in members]
    if any("already_spent_cycles" in str(row) for row in prefix_rows + endpoint_rows):
        raise StanfordNumericIntervalA30Error(
            "individual already_spent_cycles leaked into a release"
        )
    return {
        "aggregate": aggregate,
        "prefix_rows": prefix_rows,
        "endpoint_rows": endpoint_rows,
        "raw_member_paths_or_cell_ids_exported": False,
        "prefix_and_endpoint_outputs_physically_separate_required": True,
    }
