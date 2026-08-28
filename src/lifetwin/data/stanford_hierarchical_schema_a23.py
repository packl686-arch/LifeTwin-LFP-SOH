"""Path-aware, nonexecuting Pickle structure audit for Stanford A23."""

from __future__ import annotations

import hashlib
import json
import pickletools
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import BinaryIO
from zipfile import BadZipFile, ZipFile


ROOT_REQUIRED_KEYS = frozenset({"cell_id", "cycle_data", "nominal_capacity_in_Ah"})
ROOT_OPTIONAL_KEYS = frozenset(
    {
        "SOC_interval",
        "already_spent_cycles",
        "anode_material",
        "cathode_material",
        "charge_protocol",
        "depth_of_charge",
        "depth_of_discharge",
        "description",
        "discharge_protocol",
        "electrolyte_material",
        "form_factor",
        "max_current_limit_in_A",
        "max_voltage_limit_in_V",
        "min_current_limit_in_A",
        "min_voltage_limit_in_V",
        "reference",
    }
)
CYCLE_REQUIRED_KEYS = frozenset(
    {"cycle_number", "current_in_A", "discharge_capacity_in_Ah", "time_in_s"}
)
CYCLE_OPTIONAL_KEYS = frozenset(
    {
        "charge_capacity_in_Ah",
        "internal_resistance_in_ohm",
        "temperature_in_C",
        "voltage_in_V",
    }
)
FORBIDDEN_NORMALIZED_KEYS = frozenset(
    {
        "batterylife_split",
        "batterylife_test",
        "batterylife_train",
        "batterylife_validation",
        "cycle_life",
        "end_of_life",
        "eol",
        "l80",
        "label",
        "life",
        "lifetime",
        "remaining_useful_life",
        "rul",
        "target",
        "third_party_split_label",
    }
)
KNOWN_GLOBALS = frozenset(
    {
        "numpy._core.multiarray._reconstruct",
        "numpy.core.multiarray._reconstruct",
        "numpy.dtype",
        "numpy.ndarray",
    }
)
RECONSTRUCTION_OPCODES = frozenset(
    {"GLOBAL", "STACK_GLOBAL", "REDUCE", "BUILD", "OBJ", "INST", "NEWOBJ", "NEWOBJ_EX"}
)
UNSUPPORTED_REFERENCE_OPCODES = frozenset(
    {"PERSID", "BINPERSID", "EXT1", "EXT2", "EXT4", "NEXT_BUFFER", "READONLY_BUFFER"}
)
STRING_OPCODES = frozenset({"UNICODE", "BINUNICODE", "SHORT_BINUNICODE", "BINUNICODE8"})
SCALAR_OPCODES = frozenset(
    {
        "NONE",
        "NEWTRUE",
        "NEWFALSE",
        "INT",
        "BININT",
        "BININT1",
        "BININT2",
        "LONG",
        "LONG1",
        "LONG4",
        "FLOAT",
        "BINFLOAT",
        "STRING",
        "BINSTRING",
        "SHORT_BINSTRING",
        "BINBYTES",
        "SHORT_BINBYTES",
        "BINBYTES8",
        "BYTEARRAY8",
    }
)


class StanfordHierarchicalSchemaA23Error(ValueError):
    """Raised when a Pickle cannot be abstractly interpreted fail closed."""


@dataclass(frozen=True)
class _Value:
    kind: str
    text: str | None = None
    container_id: int | None = None


@dataclass
class _Container:
    kind: str
    mapping_items: list[tuple[_Value, _Value]] = field(default_factory=list)
    sequence_item_count: int = 0
    sequence_container_items: list[int] = field(default_factory=list)
    sequence_noncontainer_count: int = 0


_MARK = _Value("mark")
_UNKNOWN = _Value("unknown")


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.casefold()).strip("_")


def _digest(value: str) -> str:
    return hashlib.sha256(
        json.dumps([value], ensure_ascii=True, separators=(",", ":")).encode()
    ).hexdigest()


def _mark_index(stack: list[_Value]) -> int:
    for index in range(len(stack) - 1, -1, -1):
        if stack[index] == _MARK:
            return index
    raise StanfordHierarchicalSchemaA23Error("collection opcode has no MARK")


def _memo_index(argument: object) -> int:
    try:
        value = int(argument)
    except (TypeError, ValueError) as exc:
        raise StanfordHierarchicalSchemaA23Error("invalid memo index") from exc
    if value < 0:
        raise StanfordHierarchicalSchemaA23Error("negative memo index")
    return value


def _new_container(containers: dict[int, _Container], kind: str) -> _Value:
    container_id = len(containers)
    containers[container_id] = _Container(kind=kind)
    return _Value("container", container_id=container_id)


def _container_for(
    value: _Value,
    containers: dict[int, _Container],
    *,
    expected_kind: str | None = None,
) -> _Container:
    if value.kind != "container" or value.container_id is None:
        raise StanfordHierarchicalSchemaA23Error("container mutation target is not a container")
    container = containers[value.container_id]
    if expected_kind is not None and container.kind != expected_kind:
        raise StanfordHierarchicalSchemaA23Error("container mutation target has wrong kind")
    return container


def _extend_sequence(container: _Container, items: list[_Value]) -> None:
    container.sequence_item_count += len(items)
    for item in items:
        if item.kind == "container" and item.container_id is not None:
            container.sequence_container_items.append(item.container_id)
        else:
            container.sequence_noncontainer_count += 1


def _extend_mapping(container: _Container, items: list[_Value]) -> None:
    if len(items) % 2:
        raise StanfordHierarchicalSchemaA23Error("mapping item sequence is not key-value paired")
    container.mapping_items.extend(
        (items[index], items[index + 1]) for index in range(0, len(items), 2)
    )


def _mapping_summary(container: _Container) -> dict[str, object]:
    string_items: dict[str, list[_Value]] = {}
    nonstring = 0
    for key, value in container.mapping_items:
        if key.kind == "string" and key.text is not None:
            string_items.setdefault(key.text, []).append(value)
        else:
            nonstring += 1
    return {
        "items": string_items,
        "keys": set(string_items),
        "nonstring_key_count": nonstring,
        "duplicate_string_key_count": sum(len(values) - 1 for values in string_items.values()),
    }


def _audit_hierarchy(root: _Value, containers: dict[int, _Container]) -> dict[str, object]:
    root_is_mapping = (
        root.kind == "container"
        and root.container_id is not None
        and containers[root.container_id].kind == "dict"
    )
    result: dict[str, object] = {
        "root_is_mapping": root_is_mapping,
        "root_missing_required_keys": set(ROOT_REQUIRED_KEYS),
        "root_optional_keys_present": set(),
        "cycle_data_is_direct_root_list": False,
        "cycle_data_is_nonempty": False,
        "cycle_data_has_nonmapping_direct_element": False,
        "cycle_record_missing_required_keys": set(),
        "cycle_optional_keys_any_record": set(),
        "cycle_optional_keys_all_records": set(CYCLE_OPTIONAL_KEYS),
        "misplaced_known_task_keys": set(),
        "forbidden_normalized_keys": set(),
        "unknown_key_hashes": set(),
        "nonstring_mapping_key_count": 0,
        "duplicate_string_key_count": 0,
        "cycle_record_seen": False,
    }
    if not root_is_mapping:
        return result

    root_id = int(root.container_id)
    root_summary = _mapping_summary(containers[root_id])
    root_keys = set(root_summary["keys"])
    result["root_missing_required_keys"] = ROOT_REQUIRED_KEYS - root_keys
    result["root_optional_keys_present"] = ROOT_OPTIONAL_KEYS & root_keys

    cycle_data_values = root_summary["items"].get("cycle_data", [])
    cycle_list_id: int | None = None
    if len(cycle_data_values) == 1:
        value = cycle_data_values[0]
        if value.kind == "container" and value.container_id is not None:
            candidate = containers[value.container_id]
            if candidate.kind == "list":
                cycle_list_id = value.container_id
                result["cycle_data_is_direct_root_list"] = True
                result["cycle_data_is_nonempty"] = candidate.sequence_item_count > 0
                result["cycle_data_has_nonmapping_direct_element"] = (
                    candidate.sequence_noncontainer_count > 0
                    or any(
                        containers[child_id].kind != "dict"
                        for child_id in candidate.sequence_container_items
                    )
                )

    cycle_record_ids: list[int] = []
    if cycle_list_id is not None:
        cycle_list = containers[cycle_list_id]
        cycle_record_ids = [
            child_id
            for child_id in cycle_list.sequence_container_items
            if containers[child_id].kind == "dict"
        ]
    cycle_record_set = set(cycle_record_ids)

    for record_id in cycle_record_ids:
        result["cycle_record_seen"] = True
        summary = _mapping_summary(containers[record_id])
        keys = set(summary["keys"])
        result["cycle_record_missing_required_keys"].update(CYCLE_REQUIRED_KEYS - keys)
        present_optional = CYCLE_OPTIONAL_KEYS & keys
        result["cycle_optional_keys_any_record"].update(present_optional)
        result["cycle_optional_keys_all_records"].intersection_update(present_optional)

    if not cycle_record_ids:
        result["cycle_optional_keys_all_records"] = set()

    known_root = ROOT_REQUIRED_KEYS | ROOT_OPTIONAL_KEYS
    known_cycle = CYCLE_REQUIRED_KEYS | CYCLE_OPTIONAL_KEYS
    visited: set[tuple[int, str]] = set()
    pending: list[tuple[int, str]] = [(root_id, "root")]
    while pending:
        container_id, role = pending.pop()
        marker = (container_id, role)
        if marker in visited:
            continue
        visited.add(marker)
        container = containers[container_id]
        if container.kind == "dict":
            summary = _mapping_summary(container)
            result["nonstring_mapping_key_count"] += int(summary["nonstring_key_count"])
            result["duplicate_string_key_count"] += int(summary["duplicate_string_key_count"])
            for key, values in summary["items"].items():
                normalized = _normalize(key)
                if normalized in FORBIDDEN_NORMALIZED_KEYS:
                    result["forbidden_normalized_keys"].add(normalized)
                if role == "root":
                    if key in known_cycle:
                        result["misplaced_known_task_keys"].add(key)
                    elif key not in known_root and normalized not in FORBIDDEN_NORMALIZED_KEYS:
                        result["unknown_key_hashes"].add(_digest(key))
                elif role == "cycle_record":
                    if key in known_root:
                        result["misplaced_known_task_keys"].add(key)
                    elif key not in known_cycle and normalized not in FORBIDDEN_NORMALIZED_KEYS:
                        result["unknown_key_hashes"].add(_digest(key))
                else:
                    if key in known_root | known_cycle:
                        result["misplaced_known_task_keys"].add(key)
                    elif normalized not in FORBIDDEN_NORMALIZED_KEYS:
                        result["unknown_key_hashes"].add(_digest(key))
                for value in values:
                    if value.kind == "container" and value.container_id is not None:
                        child_role = "auxiliary"
                        if role == "root" and key == "cycle_data" and value.container_id == cycle_list_id:
                            child_role = "cycle_list"
                        pending.append((value.container_id, child_role))
        else:
            for child_id in container.sequence_container_items:
                child_role = (
                    "cycle_record"
                    if role == "cycle_list" and child_id in cycle_record_set
                    else "auxiliary"
                )
                pending.append((child_id, child_role))
    return result


def _audit_stream(stream: BinaryIO) -> dict[str, object]:
    stack: list[_Value] = []
    memo: dict[int, _Value] = {}
    containers: dict[int, _Container] = {}
    opcode_counts: Counter[str] = Counter()
    global_references: set[str] = set()
    unsupported_opcodes: set[str] = set()
    protocol: int | None = None
    stop_count = 0
    root = _UNKNOWN
    try:
        for opcode, argument, _position in pickletools.genops(stream):
            name = opcode.name
            opcode_counts[name] += 1
            if name == "PROTO":
                protocol = int(argument)
            elif name == "FRAME":
                pass
            elif name == "MARK":
                stack.append(_MARK)
            elif name in STRING_OPCODES:
                stack.append(_Value("string", text=str(argument)))
            elif name in SCALAR_OPCODES:
                stack.append(_UNKNOWN)
            elif name in {"EMPTY_DICT", "EMPTY_LIST", "EMPTY_TUPLE", "EMPTY_SET"}:
                stack.append(
                    _new_container(
                        containers,
                        {
                            "EMPTY_DICT": "dict",
                            "EMPTY_LIST": "list",
                            "EMPTY_TUPLE": "tuple",
                            "EMPTY_SET": "set",
                        }[name],
                    )
                )
            elif name in {"LIST", "TUPLE", "FROZENSET"}:
                mark = _mark_index(stack)
                items = stack[mark + 1 :]
                value = _new_container(
                    containers, {"LIST": "list", "TUPLE": "tuple", "FROZENSET": "set"}[name]
                )
                _extend_sequence(_container_for(value, containers), items)
                del stack[mark:]
                stack.append(value)
            elif name == "DICT":
                mark = _mark_index(stack)
                value = _new_container(containers, "dict")
                _extend_mapping(_container_for(value, containers), stack[mark + 1 :])
                del stack[mark:]
                stack.append(value)
            elif name in {"TUPLE1", "TUPLE2", "TUPLE3"}:
                width = int(name[-1])
                if len(stack) < width:
                    raise StanfordHierarchicalSchemaA23Error("tuple stack underflow")
                items = stack[-width:]
                del stack[-width:]
                value = _new_container(containers, "tuple")
                _extend_sequence(_container_for(value, containers), items)
                stack.append(value)
            elif name == "APPEND":
                if len(stack) < 2:
                    raise StanfordHierarchicalSchemaA23Error("APPEND stack underflow")
                item = stack.pop()
                _extend_sequence(_container_for(stack[-1], containers, expected_kind="list"), [item])
            elif name in {"APPENDS", "ADDITEMS"}:
                mark = _mark_index(stack)
                if mark == 0:
                    raise StanfordHierarchicalSchemaA23Error("sequence mutation has no target")
                expected = "list" if name == "APPENDS" else "set"
                _extend_sequence(
                    _container_for(stack[mark - 1], containers, expected_kind=expected),
                    stack[mark + 1 :],
                )
                del stack[mark:]
            elif name == "SETITEM":
                if len(stack) < 3:
                    raise StanfordHierarchicalSchemaA23Error("SETITEM stack underflow")
                _extend_mapping(
                    _container_for(stack[-3], containers, expected_kind="dict"), stack[-2:]
                )
                del stack[-2:]
            elif name == "SETITEMS":
                mark = _mark_index(stack)
                if mark == 0:
                    raise StanfordHierarchicalSchemaA23Error("SETITEMS has no target")
                _extend_mapping(
                    _container_for(stack[mark - 1], containers, expected_kind="dict"),
                    stack[mark + 1 :],
                )
                del stack[mark:]
            elif name == "POP":
                if not stack:
                    raise StanfordHierarchicalSchemaA23Error("POP stack underflow")
                stack.pop()
            elif name == "POP_MARK":
                mark = _mark_index(stack)
                del stack[mark:]
            elif name == "DUP":
                if not stack:
                    raise StanfordHierarchicalSchemaA23Error("DUP stack underflow")
                stack.append(stack[-1])
            elif name == "MEMOIZE":
                if not stack:
                    raise StanfordHierarchicalSchemaA23Error("MEMOIZE stack underflow")
                memo[len(memo)] = stack[-1]
            elif name in {"PUT", "BINPUT", "LONG_BINPUT"}:
                if not stack:
                    raise StanfordHierarchicalSchemaA23Error("memo PUT stack underflow")
                memo[_memo_index(argument)] = stack[-1]
            elif name in {"GET", "BINGET", "LONG_BINGET"}:
                index = _memo_index(argument)
                if index not in memo:
                    raise StanfordHierarchicalSchemaA23Error("memo GET references unknown index")
                stack.append(memo[index])
            elif name == "GLOBAL":
                words = str(argument).replace("\n", " ").split()
                reference = ".".join(words[:2]) if len(words) >= 2 else "<unresolved_global>"
                global_references.add(reference)
                stack.append(_Value("global", text=reference))
            elif name == "STACK_GLOBAL":
                if len(stack) < 2:
                    raise StanfordHierarchicalSchemaA23Error("STACK_GLOBAL stack underflow")
                symbol = stack.pop()
                module = stack.pop()
                if module.kind == symbol.kind == "string" and module.text and symbol.text:
                    reference = f"{module.text}.{symbol.text}"
                else:
                    reference = "<unresolved_stack_global>"
                global_references.add(reference)
                stack.append(_Value("global", text=reference))
            elif name == "REDUCE":
                if len(stack) < 2:
                    raise StanfordHierarchicalSchemaA23Error("REDUCE stack underflow")
                del stack[-2:]
                stack.append(_UNKNOWN)
            elif name == "BUILD":
                if len(stack) < 2:
                    raise StanfordHierarchicalSchemaA23Error("BUILD stack underflow")
                stack.pop()
            elif name in {"NEWOBJ", "OBJ", "INST"}:
                if name == "NEWOBJ":
                    if len(stack) < 2:
                        raise StanfordHierarchicalSchemaA23Error("NEWOBJ stack underflow")
                    del stack[-2:]
                else:
                    mark = _mark_index(stack)
                    del stack[mark:]
                stack.append(_UNKNOWN)
            elif name == "NEWOBJ_EX":
                if len(stack) < 3:
                    raise StanfordHierarchicalSchemaA23Error("NEWOBJ_EX stack underflow")
                del stack[-3:]
                stack.append(_UNKNOWN)
            elif name in UNSUPPORTED_REFERENCE_OPCODES:
                unsupported_opcodes.add(name)
                if name in {"PERSID", "EXT1", "EXT2", "EXT4", "NEXT_BUFFER"}:
                    stack.append(_UNKNOWN)
                elif name == "BINPERSID":
                    if not stack:
                        raise StanfordHierarchicalSchemaA23Error("BINPERSID stack underflow")
                elif name == "READONLY_BUFFER" and not stack:
                    raise StanfordHierarchicalSchemaA23Error("READONLY_BUFFER stack underflow")
            elif name == "STOP":
                stop_count += 1
                if not stack:
                    raise StanfordHierarchicalSchemaA23Error("STOP has empty stack")
                root = stack[-1]
            else:
                raise StanfordHierarchicalSchemaA23Error(f"unsupported opcode name: {name}")
    except StanfordHierarchicalSchemaA23Error:
        raise
    except (EOFError, ValueError) as exc:
        raise StanfordHierarchicalSchemaA23Error("malformed Pickle opcode stream") from exc
    if stop_count != 1:
        raise StanfordHierarchicalSchemaA23Error("Pickle stream must contain exactly one STOP")
    if stream.read(1):
        raise StanfordHierarchicalSchemaA23Error("trailing bytes after Pickle STOP")

    hierarchy = _audit_hierarchy(root, containers)
    unknown_globals = global_references - KNOWN_GLOBALS
    reconstruction_seen = bool(set(opcode_counts) & RECONSTRUCTION_OPCODES)
    if unsupported_opcodes or unknown_globals:
        reconstruction_class = "unknown_global_or_reference_fail_closed"
    elif reconstruction_seen or global_references:
        reconstruction_class = "requires_known_reconstruction_not_malicious"
    else:
        reconstruction_class = "pure_builtin_no_reconstruction"
    return {
        "protocol": protocol,
        "opcode_counts": opcode_counts,
        "hierarchy": hierarchy,
        "global_references": global_references,
        "unknown_global_references": unknown_globals,
        "unsupported_reference_opcodes": unsupported_opcodes,
        "reconstruction_class": reconstruction_class,
    }


def audit_stanford_hierarchical_schema_a23(
    archive_path: str | Path,
    *,
    expected_member_count: int = 181,
    progress_callback=None,
) -> dict[str, object]:
    """Aggregate path-aware hierarchy, CRC, and reconstruction evidence."""
    aggregate_opcodes: Counter[str] = Counter()
    protocols: Counter[str] = Counter()
    failures: Counter[str] = Counter()
    reconstruction_classes: Counter[str] = Counter()
    global_member_counts: Counter[str] = Counter()
    unknown_global_hash_member_counts: Counter[str] = Counter()
    unsupported_reference_member_counts: Counter[str] = Counter()
    unknown_key_hash_member_counts: Counter[str] = Counter()
    root_optional_coverage: Counter[str] = Counter()
    cycle_optional_any_member_coverage: Counter[str] = Counter()
    cycle_optional_all_member_coverage: Counter[str] = Counter()
    root_missing_field_members: Counter[str] = Counter()
    cycle_missing_field_members: Counter[str] = Counter()
    misplaced_key_member_counts: Counter[str] = Counter()
    root_nonmapping_members = 0
    cycle_data_wrong_type_members = 0
    cycle_data_empty_members = 0
    cycle_data_nonmapping_element_members = 0
    no_cycle_record_members = 0
    forbidden_key_members = 0
    unknown_key_members = 0
    nonstring_key_members = 0
    duplicate_key_members = 0
    completed = 0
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
            raise StanfordHierarchicalSchemaA23Error(
                "Pickle member count differs from frozen cohort"
            )
        for ordinal, info in enumerate(infos, start=1):
            try:
                with archive.open(info, "r") as stream:
                    audit = _audit_stream(stream)
            except (BadZipFile, EOFError, OSError, StanfordHierarchicalSchemaA23Error) as exc:
                failures[type(exc).__name__] += 1
                if progress_callback:
                    progress_callback(ordinal, len(infos), False)
                continue
            completed += 1
            protocols[str(audit["protocol"])] += 1
            aggregate_opcodes.update(audit["opcode_counts"])
            hierarchy = audit["hierarchy"]
            root_nonmapping_members += int(not hierarchy["root_is_mapping"])
            for key in hierarchy["root_missing_required_keys"]:
                root_missing_field_members[key] += 1
            for key in hierarchy["root_optional_keys_present"]:
                root_optional_coverage[key] += 1
            cycle_data_wrong_type_members += int(not hierarchy["cycle_data_is_direct_root_list"])
            cycle_data_empty_members += int(not hierarchy["cycle_data_is_nonempty"])
            cycle_data_nonmapping_element_members += int(
                hierarchy["cycle_data_has_nonmapping_direct_element"]
            )
            no_cycle_record_members += int(not hierarchy["cycle_record_seen"])
            for key in hierarchy["cycle_record_missing_required_keys"]:
                cycle_missing_field_members[key] += 1
            for key in hierarchy["cycle_optional_keys_any_record"]:
                cycle_optional_any_member_coverage[key] += 1
            for key in hierarchy["cycle_optional_keys_all_records"]:
                cycle_optional_all_member_coverage[key] += 1
            for key in hierarchy["misplaced_known_task_keys"]:
                misplaced_key_member_counts[key] += 1
            forbidden_key_members += int(bool(hierarchy["forbidden_normalized_keys"]))
            unknown_hashes = set(hierarchy["unknown_key_hashes"])
            unknown_key_members += int(bool(unknown_hashes))
            for value in unknown_hashes:
                unknown_key_hash_member_counts[value] += 1
            nonstring_key_members += int(hierarchy["nonstring_mapping_key_count"] > 0)
            duplicate_key_members += int(hierarchy["duplicate_string_key_count"] > 0)
            reconstruction_classes[str(audit["reconstruction_class"])] += 1
            for value in set(audit["global_references"]):
                global_member_counts[value] += 1
            for value in set(audit["unknown_global_references"]):
                unknown_global_hash_member_counts[_digest(value)] += 1
            for value in set(audit["unsupported_reference_opcodes"]):
                unsupported_reference_member_counts[value] += 1
            if progress_callback:
                progress_callback(ordinal, len(infos), True)

    container_status = (
        "passed" if completed == expected_member_count and not failures else "failed"
    )
    schema_blockers = (
        root_nonmapping_members
        + sum(root_missing_field_members.values())
        + cycle_data_wrong_type_members
        + cycle_data_empty_members
        + cycle_data_nonmapping_element_members
        + no_cycle_record_members
        + sum(cycle_missing_field_members.values())
        + sum(misplaced_key_member_counts.values())
        + forbidden_key_members
        + unknown_key_members
        + nonstring_key_members
        + duplicate_key_members
    )
    schema_status = (
        "passed"
        if container_status == "passed" and schema_blockers == 0
        else "failed_or_blocked"
    )
    reconstruction_status = (
        "pure_builtin_or_known_reconstruction_only"
        if container_status == "passed"
        and not unknown_global_hash_member_counts
        and not unsupported_reference_member_counts
        else "unknown_global_or_reference_fail_closed"
    )
    return {
        "computation_status": "completed",
        "expected_member_count": expected_member_count,
        "completed_member_count": completed,
        "container_failure_counts": dict(sorted(failures.items())),
        "container_CRC_and_stream_completion_status": container_status,
        "pickle_protocol_counts": dict(sorted(protocols.items())),
        "aggregate_opcode_name_counts": dict(sorted(aggregate_opcodes.items())),
        "members_with_nonmapping_root": root_nonmapping_members,
        "root_required_key_missing_member_counts": {
            key: root_missing_field_members.get(key, 0) for key in sorted(ROOT_REQUIRED_KEYS)
        },
        "root_optional_key_member_coverage": {
            key: root_optional_coverage.get(key, 0) for key in sorted(ROOT_OPTIONAL_KEYS)
        },
        "members_where_cycle_data_is_not_direct_root_list": cycle_data_wrong_type_members,
        "members_with_empty_cycle_data": cycle_data_empty_members,
        "members_with_nonmapping_direct_cycle_data_element": cycle_data_nonmapping_element_members,
        "members_with_no_cycle_record": no_cycle_record_members,
        "cycle_required_key_missing_in_any_record_member_counts": {
            key: cycle_missing_field_members.get(key, 0) for key in sorted(CYCLE_REQUIRED_KEYS)
        },
        "cycle_optional_key_present_in_any_record_member_coverage": {
            key: cycle_optional_any_member_coverage.get(key, 0)
            for key in sorted(CYCLE_OPTIONAL_KEYS)
        },
        "cycle_optional_key_present_in_all_records_member_coverage": {
            key: cycle_optional_all_member_coverage.get(key, 0)
            for key in sorted(CYCLE_OPTIONAL_KEYS)
        },
        "misplaced_known_task_key_member_counts": dict(sorted(misplaced_key_member_counts.items())),
        "members_with_forbidden_outcome_or_split_key_at_any_depth": forbidden_key_members,
        "members_with_unknown_string_mapping_key_at_any_depth": unknown_key_members,
        "anonymous_unknown_mapping_key_hash_member_counts": dict(
            sorted(unknown_key_hash_member_counts.items())
        ),
        "members_with_nonstring_mapping_key_at_any_depth": nonstring_key_members,
        "members_with_duplicate_string_mapping_key_at_any_depth": duplicate_key_members,
        "hierarchical_mapping_schema_contract_status": schema_status,
        "reconstruction_class_member_counts": dict(sorted(reconstruction_classes.items())),
        "known_reconstruction_global_member_counts": dict(
            sorted(
                (key, value)
                for key, value in global_member_counts.items()
                if key in KNOWN_GLOBALS
            )
        ),
        "anonymous_unknown_global_hash_member_counts": dict(
            sorted(unknown_global_hash_member_counts.items())
        ),
        "unsupported_reference_opcode_member_counts": dict(
            sorted(unsupported_reference_member_counts.items())
        ),
        "reconstruction_dependency_status": reconstruction_status,
        "individual_member_identity_schema_rows_record_counts_or_failure_rows_exported": False,
        "pickle_reconstruction_or_deserialization_executed": False,
        "numeric_values_interpreted_or_exported": False,
        "endpoint_support_or_measurement_comparability_evaluated": False,
        "third_party_split_labels_used": False,
        "development_family_count_increment": 0,
        "training_authorized": False,
    }
