"""A32 Stanford positional prefix/suffix firewall.

Unlike A31, this nonexecuting Pickle interpreter preserves every sequence
position and the built-in element kind.  A nonmapping element after position
100 therefore changes only suffix/endpoint evidence, never prefix membership
or bytes.
"""

from __future__ import annotations

import hashlib
import pickletools
from collections import Counter
from dataclasses import dataclass
from numbers import Real
from pathlib import Path, PurePosixPath
from statistics import median
from typing import BinaryIO, Callable, Iterable
from zipfile import BadZipFile, ZipFile

from lifetwin.data.interval_endpoint_left_truncation_a30 import (
    CapacityObservationA30,
    IntervalEndpointA30,
    derive_interval_endpoint_a30,
)
from lifetwin.data.stanford_numeric_interval_a30 import (
    COORDINATE_CLASS_A30,
    ENDPOINT_VARIANTS_A30,
    EXPECTED_MEMBER_COUNT_A30,
    EXPECTED_NOMINAL_CAPACITY_AH,
    FORBIDDEN_RECONSTRUCTION_OPCODES_A30,
    MEASUREMENT_CLASS_A30,
    NOMINAL_TOLERANCE_AH,
    StanfordNumericIntervalA30Error,
    _anonymous_hash,
    _container,
    _cycle_capacity_and_number,
    _exact_nonnegative_integer,
    _exact_real,
    _extend_mapping,
    _extend_sequence,
    _MARK_A30,
    _memo_index,
    _new_container,
    _prefix_features,
    _ratio_bin,
    _RefA30,
    validate_endpoint_row_a30,
    validate_prefix_row_a30,
)
from lifetwin.data.stanford_prefix_suffix_firewall_a31 import (
    _aggregate_members_a31,
    _cycle_sequence_diagnostics,
    canonical_prefix_release_bytes_a31,
    validate_prefix_ledger_row_a31,
)


EXPECTED_MEMBER_COUNT_A32 = EXPECTED_MEMBER_COUNT_A30
SOURCE_FAMILY_ID_A32 = "STANFORD_PROCESSED_SELECTED_181"
EVIDENCE_ROLE_A32 = (
    "development_only_processed_selected_cohort_positional_prefix_suffix_"
    "firewall"
)
ELEMENT_KIND_LABELS_A32 = (
    "mapping_reference",
    "nonmapping_container_reference",
    "numeric_scalar",
    "boolean_scalar",
    "none_scalar",
    "string_or_other_builtin_scalar",
)


class StanfordPrefixSuffixA32Error(ValueError):
    """Raised when the A32 parser or positional firewall fails closed."""


@dataclass(frozen=True)
class _ParsedPickleA32:
    root: _RefA30
    containers: dict[int, object]
    sequence_items: dict[int, tuple[object, ...]]
    protocol: int | None
    opcode_counts: dict[str, int]


@dataclass(frozen=True)
class _MemberA32:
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
    suffix_element_kind_counts: dict[str, int]
    suffix_nonmapping_element_count: int


def canonical_prefix_release_bytes_a32(
    prefix_rows: list[dict[str, object]],
) -> bytes:
    """Return the same deterministic prefix bytes as A31."""

    return canonical_prefix_release_bytes_a31(prefix_rows)


def _container_ref(value: object) -> _RefA30:
    if not isinstance(value, _RefA30):
        raise StanfordPrefixSuffixA32Error("sequence target is not a container")
    return value


def _create_container_a32(
    containers: dict[int, object],
    sequence_items: dict[int, list[object]],
    kind: str,
) -> _RefA30:
    ref = _new_container(containers, kind)
    sequence_items[ref.container_id] = []
    return ref


def _extend_sequence_a32(
    ref: _RefA30,
    values: Iterable[object],
    containers: dict[int, object],
    sequence_items: dict[int, list[object]],
) -> None:
    ordered = list(values)
    sequence_items[ref.container_id].extend(ordered)
    _extend_sequence(_container(ref, containers), ordered)


def parse_pickle_positional_stream_a32(stream: BinaryIO) -> _ParsedPickleA32:
    """Interpret built-in Pickle containers while preserving sequence order."""

    stack: list[object] = []
    memo: dict[int, object] = {}
    containers: dict[int, object] = {}
    sequence_items: dict[int, list[object]] = {}
    opcode_counts: Counter[str] = Counter()
    protocol: int | None = None
    root: object | None = None
    for opcode, argument, _position in pickletools.genops(stream):
        name = opcode.name
        opcode_counts[name] += 1
        if name in FORBIDDEN_RECONSTRUCTION_OPCODES_A30:
            raise StanfordPrefixSuffixA32Error(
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
            stack.append(_create_container_a32(containers, sequence_items, kind))
        elif name in {"LIST", "TUPLE", "FROZENSET"}:
            mark = _mark_index_a32(stack)
            ref = _create_container_a32(
                containers,
                sequence_items,
                {"LIST": "list", "TUPLE": "tuple", "FROZENSET": "set"}[name],
            )
            _extend_sequence_a32(
                ref, stack[mark + 1 :], containers, sequence_items
            )
            del stack[mark:]
            stack.append(ref)
        elif name == "DICT":
            mark = _mark_index_a32(stack)
            ref = _create_container_a32(containers, sequence_items, "dict")
            _extend_mapping(
                _container(ref, containers, kind="dict"), stack[mark + 1 :]
            )
            del stack[mark:]
            stack.append(ref)
        elif name in {"TUPLE1", "TUPLE2", "TUPLE3"}:
            width = int(name[-1])
            if len(stack) < width:
                raise StanfordPrefixSuffixA32Error("tuple stack underflow")
            values = stack[-width:]
            del stack[-width:]
            ref = _create_container_a32(containers, sequence_items, "tuple")
            _extend_sequence_a32(ref, values, containers, sequence_items)
            stack.append(ref)
        elif name == "APPEND":
            if len(stack) < 2:
                raise StanfordPrefixSuffixA32Error("APPEND stack underflow")
            value = stack.pop()
            ref = _container_ref(stack[-1])
            _container(ref, containers, kind="list")
            _extend_sequence_a32(ref, [value], containers, sequence_items)
        elif name in {"APPENDS", "ADDITEMS"}:
            mark = _mark_index_a32(stack)
            if mark == 0:
                raise StanfordPrefixSuffixA32Error("sequence target is absent")
            ref = _container_ref(stack[mark - 1])
            expected_kind = "list" if name == "APPENDS" else "set"
            _container(ref, containers, kind=expected_kind)
            _extend_sequence_a32(
                ref, stack[mark + 1 :], containers, sequence_items
            )
            del stack[mark:]
        elif name == "SETITEM":
            if len(stack) < 3:
                raise StanfordPrefixSuffixA32Error("SETITEM stack underflow")
            _extend_mapping(
                _container(stack[-3], containers, kind="dict"), stack[-2:]
            )
            del stack[-2:]
        elif name == "SETITEMS":
            mark = _mark_index_a32(stack)
            if mark == 0:
                raise StanfordPrefixSuffixA32Error("SETITEMS target is absent")
            _extend_mapping(
                _container(stack[mark - 1], containers, kind="dict"),
                stack[mark + 1 :],
            )
            del stack[mark:]
        elif name == "MEMOIZE":
            if not stack:
                raise StanfordPrefixSuffixA32Error("MEMOIZE stack underflow")
            memo[len(memo)] = stack[-1]
        elif name in {"PUT", "BINPUT", "LONG_BINPUT"}:
            if not stack:
                raise StanfordPrefixSuffixA32Error("memo PUT stack underflow")
            memo[_memo_index(argument)] = stack[-1]
        elif name in {"GET", "BINGET", "LONG_BINGET"}:
            index = _memo_index(argument)
            if index not in memo:
                raise StanfordPrefixSuffixA32Error("memo GET index is unknown")
            stack.append(memo[index])
        elif name == "POP":
            if not stack:
                raise StanfordPrefixSuffixA32Error("POP stack underflow")
            stack.pop()
        elif name == "POP_MARK":
            mark = _mark_index_a32(stack)
            del stack[mark:]
        elif name == "DUP":
            if not stack:
                raise StanfordPrefixSuffixA32Error("DUP stack underflow")
            stack.append(stack[-1])
        elif name == "STOP":
            if not stack:
                raise StanfordPrefixSuffixA32Error("STOP has no root")
            root = stack[-1]
        else:
            raise StanfordPrefixSuffixA32Error(f"unsupported opcode: {name}")
    if not isinstance(root, _RefA30):
        raise StanfordPrefixSuffixA32Error("Pickle root is not a container")
    if _container(root, containers).kind != "dict":
        raise StanfordPrefixSuffixA32Error("Pickle root is not a mapping")
    return _ParsedPickleA32(
        root=root,
        containers=containers,
        sequence_items={
            key: tuple(value) for key, value in sequence_items.items()
        },
        protocol=protocol,
        opcode_counts=dict(sorted(opcode_counts.items())),
    )


def _mark_index_a32(stack: list[object]) -> int:
    for index in range(len(stack) - 1, -1, -1):
        if stack[index] is _MARK_A30:
            return index
    raise StanfordPrefixSuffixA32Error("pickle MARK is absent")


def _element_kind_a32(value: object, containers: dict[int, object]) -> str:
    if isinstance(value, _RefA30):
        return (
            "mapping_reference"
            if _container(value, containers).kind == "dict"
            else "nonmapping_container_reference"
        )
    if isinstance(value, bool):
        return "boolean_scalar"
    if isinstance(value, Real):
        return "numeric_scalar"
    if value is None:
        return "none_scalar"
    return "string_or_other_builtin_scalar"


def _mapping_record_a32(
    value: object, containers: dict[int, object]
) -> _RefA30 | None:
    if not isinstance(value, _RefA30):
        return None
    return value if _container(value, containers).kind == "dict" else None


def _evaluate_member_a32(parsed: _ParsedPickleA32) -> _MemberA32:
    root = _container(parsed.root, parsed.containers, kind="dict")
    raw_cell_id = root.mapping.get("cell_id")
    if not isinstance(raw_cell_id, str) or not raw_cell_id.strip():
        raise StanfordPrefixSuffixA32Error("cell_id is not a nonempty string")
    anonymous = _anonymous_hash(raw_cell_id)

    root_failures: set[str] = set()
    nominal = _exact_real(root.mapping.get("nominal_capacity_in_Ah"))
    if (
        nominal is None
        or abs(nominal - EXPECTED_NOMINAL_CAPACITY_AH) > NOMINAL_TOLERANCE_AH
    ):
        root_failures.add("nominal_capacity_Ah::mismatch_or_invalid")
    already_spent = _exact_nonnegative_integer(
        root.mapping.get("already_spent_cycles")
    )
    if already_spent is None:
        root_failures.add("already_spent_cycles::missing_or_invalid")
    cycle_data_value = root.mapping.get("cycle_data")
    if not isinstance(cycle_data_value, _RefA30):
        raise StanfordPrefixSuffixA32Error("cycle_data is not a list reference")
    _container(cycle_data_value, parsed.containers, kind="list")
    cycle_items = list(parsed.sequence_items[cycle_data_value.container_id])

    prefix_failures = set(root_failures)
    prefix_capacities: list[float] = []
    prefix_cycle_numbers: list[int] = []
    if len(cycle_items) >= 100:
        for item in cycle_items[:100]:
            record_ref = _mapping_record_a32(item, parsed.containers)
            if record_ref is None:
                prefix_failures.add(
                    "positions_1_to_100_nonmapping_element::"
                    f"{_element_kind_a32(item, parsed.containers)}"
                )
                continue
            capacity, cycle_number, failures, _diagnostics = (
                _cycle_capacity_and_number(record_ref, parsed.containers)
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

    if root_failures:
        prefix_reason = "root_prefix_metadata_QC_fail"
    elif len(cycle_items) < 100:
        prefix_reason = "fewer_than_100_processed_sequence_records"
    elif prefix_failures:
        prefix_reason = "positions_1_to_100_QC_fail"
    elif len(prefix_capacities[:10]) != 10:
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
            "source_family_id": SOURCE_FAMILY_ID_A32,
            "evidence_role": EVIDENCE_ROLE_A32,
            "coordinate_class": COORDINATE_CLASS_A30,
            "landmark_position": 100,
            "reference_capacity_Ah": reference,
            "normalized_capacity_positions_1_to_100": normalized,
            "frozen_early_features": _prefix_features(normalized),
        }
        validate_prefix_row_a30(prefix_row)
    prefix_ledger_row = {
        "anonymous_cell_hash": anonymous,
        "source_family_id": SOURCE_FAMILY_ID_A32,
        "coordinate_class": COORDINATE_CLASS_A30,
        "intended_member": True,
        "prefix_eligible": prefix_eligible,
        "prefix_terminal_reason": prefix_reason,
    }
    validate_prefix_ledger_row_a31(prefix_ledger_row)

    endpoint_failures = set(root_failures)
    observations_all: list[CapacityObservationA30] = []
    cycle_numbers: list[int] = []
    ratio_bins: Counter[str] = Counter()
    mapping_count = 0
    suffix_kind_counts: Counter[str] = Counter()
    suffix_nonmapping = 0
    for position, item in enumerate(cycle_items, start=1):
        kind = _element_kind_a32(item, parsed.containers)
        if position > 100:
            suffix_kind_counts[kind] += 1
        record_ref = _mapping_record_a32(item, parsed.containers)
        if record_ref is None:
            scope = "prefix" if position <= 100 else "suffix"
            endpoint_failures.add(f"cycle_data_{scope}_nonmapping_element::{kind}")
            if position > 100:
                suffix_nonmapping += 1
            continue
        mapping_count += 1
        capacity, cycle_number, failures, diagnostics = (
            _cycle_capacity_and_number(record_ref, parsed.containers)
        )
        endpoint_failures.update(failures)
        if capacity is not None:
            observations_all.append(CapacityObservationA30(position, capacity))
            ratio_bins[_ratio_bin(capacity / EXPECTED_NOMINAL_CAPACITY_AH)] += 1
        if cycle_number is not None:
            cycle_numbers.append(cycle_number)
        if diagnostics["capacity_ratio_above_2"]:
            endpoint_failures.add("capacity_unit_scale_ratio_above_2")
    if len(observations_all) != mapping_count:
        endpoint_failures.add("one_or_more_mapping_cycle_capacities_invalid")
    if len(cycle_numbers) != mapping_count:
        endpoint_failures.add("one_or_more_mapping_cycle_numbers_invalid")
    duplicates, decreases, gaps = _cycle_sequence_diagnostics(cycle_numbers)
    if duplicates:
        endpoint_failures.add("cycle_number::duplicate")
    if decreases:
        endpoint_failures.add("cycle_number::decrease")
    endpoint_semantic_pass = not endpoint_failures
    first_ten = [
        item.capacity_Ah
        for item in observations_all
        if item.processed_sequence_position <= 10
    ]
    endpoint_reference_complete = endpoint_semantic_pass and len(first_ten) == 10
    endpoint_reference = (
        float(median(first_ten)) if endpoint_reference_complete else None
    )
    observations = observations_all if endpoint_semantic_pass else []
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
        "source_family_id": SOURCE_FAMILY_ID_A32,
        "evidence_role": EVIDENCE_ROLE_A32,
        "coordinate_class": COORDINATE_CLASS_A30,
        "measurement_class": MEASUREMENT_CLASS_A30,
        "endpoint_variants": [outcome.to_dict() for outcome in outcomes],
    }
    validate_endpoint_row_a30(endpoint_row)
    return _MemberA32(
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
        suffix_element_kind_counts={
            kind: suffix_kind_counts.get(kind, 0) for kind in ELEMENT_KIND_LABELS_A32
        },
        suffix_nonmapping_element_count=suffix_nonmapping,
    )


def _aggregate_members_a32(members: list[_MemberA32]) -> dict[str, object]:
    aggregate = _aggregate_members_a31(members)
    suffix_kinds: Counter[str] = Counter()
    for member in members:
        suffix_kinds.update(member.suffix_element_kind_counts)
    suffix_nonmapping_member_count = sum(
        member.suffix_nonmapping_element_count > 0 for member in members
    )
    aggregate.update(
        {
            "expected_member_count": EXPECTED_MEMBER_COUNT_A32,
            "sequence_position_and_element_kind_preserved": True,
            "cycle_data_element_kind_labels": list(ELEMENT_KIND_LABELS_A32),
            "suffix_element_kind_counts": {
                kind: suffix_kinds.get(kind, 0) for kind in ELEMENT_KIND_LABELS_A32
            },
            "suffix_nonmapping_element_count": sum(
                member.suffix_nonmapping_element_count for member in members
            ),
            "suffix_nonmapping_member_count": suffix_nonmapping_member_count,
            "suffix_nonmapping_changes_prefix_eligibility": False,
            "A31_run_id_executed": False,
            "A31_invariance_claim_superseded": True,
        }
    )
    return aggregate


def audit_stanford_positional_prefix_suffix_firewall_a32(
    archive_path: str | Path,
    *,
    expected_member_count: int = EXPECTED_MEMBER_COUNT_A32,
    progress_callback: Callable[[int, int, bool], None] | None = None,
) -> dict[str, object]:
    """Audit prefix and endpoint evidence with position-preserving parsing."""

    members: list[_MemberA32] = []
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
            raise StanfordPrefixSuffixA32Error(
                "Pickle member count differs from frozen cohort"
            )
        for ordinal, info in enumerate(infos, start=1):
            try:
                with archive.open(info, "r") as stream:
                    parsed = parse_pickle_positional_stream_a32(stream)
                    trailing = stream.read()
                    if trailing:
                        raise StanfordPrefixSuffixA32Error(
                            "Pickle member contains trailing bytes after STOP"
                        )
                member = _evaluate_member_a32(parsed)
            except (
                BadZipFile,
                EOFError,
                OSError,
                StanfordNumericIntervalA30Error,
                StanfordPrefixSuffixA32Error,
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
        raise StanfordPrefixSuffixA32Error("anonymous member hashes are not unique")
    prefix_ledger_rows = [member.prefix_ledger_row for member in members]
    prefix_rows = [member.prefix_row for member in members if member.prefix_row]
    endpoint_rows = [member.endpoint_row for member in members]
    prefix_bytes = canonical_prefix_release_bytes_a32(prefix_rows)
    aggregate = _aggregate_members_a32(members)
    aggregate["expected_member_count"] = expected_member_count
    aggregate["pickle_protocol_counts"] = dict(sorted(protocols.items()))
    aggregate["aggregate_opcode_name_counts"] = dict(
        sorted(aggregate_opcodes.items())
    )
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
        "protocol_scope": {
            "prefix_eligibility_scope": "identity_plus_positions_1_to_100_only",
            "suffix_element_kind_is_position_preserved": True,
            "archive_or_unsafe_pickle_corruption_may_fail_closed": True,
            "pickle_reconstruction_or_deserialization_executed": False,
            "training_or_model_selection_performed": False,
        },
    }
