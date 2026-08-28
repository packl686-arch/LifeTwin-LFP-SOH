"""A26 edge-path Stanford hierarchy and side-effect-free callsite audit."""

from __future__ import annotations

import pickletools
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from typing import BinaryIO, Callable
from zipfile import BadZipFile, ZipFile

from lifetwin.data.stanford_hierarchical_callsite_a24 import (
    ALLOWLISTED_BUILD_RECEIVER_PRODUCERS,
    ALLOWLISTED_NEWOBJ_CLASSES,
    ALLOWLISTED_REDUCE_CALLABLES,
    CALLSITE_OPCODES,
)
from lifetwin.data.stanford_hierarchical_schema_a23 import (
    CYCLE_OPTIONAL_KEYS,
    CYCLE_REQUIRED_KEYS,
    FORBIDDEN_NORMALIZED_KEYS,
    KNOWN_GLOBALS,
    ROOT_OPTIONAL_KEYS,
    ROOT_REQUIRED_KEYS,
    SCALAR_OPCODES,
    STRING_OPCODES,
    UNSUPPORTED_REFERENCE_OPCODES,
    StanfordHierarchicalSchemaA23Error,
    _Container,
    _MARK,
    _UNKNOWN,
    _Value,
    _container_for,
    _digest,
    _extend_mapping,
    _extend_sequence,
    _mapping_summary,
    _mark_index,
    _memo_index,
    _new_container,
    _normalize,
)
from lifetwin.data.stanford_protocol_role_callsite_a25 import (
    PROTOCOL_CONDITION_ONLY_KEYS,
    PROTOCOL_ENTRY_REQUIRED_KEYS,
    PROTOCOL_ROOT_KEYS,
)


HierarchyCallback = Callable[[_Value, dict[int, _Container]], dict[str, object]]
TASK_CONTAINER_ROLES = frozenset(
    {"root", "cycle_list", "cycle_record", "protocol_list", "protocol_entry"}
)


class StanfordEdgePathAliasA26Error(StanfordHierarchicalSchemaA23Error):
    """Raised when A26 cannot complete the static audit fail closed."""


def _increment_callsite(
    counts: dict[str, Counter[str]],
    opcode: str,
    resolved: bool,
    producer: str | None = None,
) -> None:
    counts[opcode]["total"] += 1
    counts[opcode]["resolved" if resolved else "unresolved"] += 1
    if resolved and producer is not None:
        counts[opcode][f"producer::{producer}"] += 1


def _audit_hierarchy_a26(
    root: _Value, containers: dict[int, _Container]
) -> dict[str, object]:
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
        "protocol_roles_present": set(),
        "protocol_roles_with_wrong_container_type": set(),
        "protocol_roles_with_empty_container": set(),
        "protocol_roles_with_nonmapping_direct_element": set(),
        "protocol_roles_with_no_entry": set(),
        "protocol_entry_missing_required_keys": set(),
        "protocol_entry_seen_roles": set(),
        "misplaced_known_task_keys": set(),
        "forbidden_normalized_keys": set(),
        "unknown_key_hashes": set(),
        "nonstring_mapping_key_count": 0,
        "duplicate_string_key_count": 0,
        "cycle_record_seen": False,
        "cross_role_alias_container_count": 0,
        "cross_role_alias_role_set_counts": Counter(),
    }
    if not root_is_mapping:
        return result

    root_id = int(root.container_id)
    root_summary = _mapping_summary(containers[root_id])
    root_keys = set(root_summary["keys"])
    result["root_missing_required_keys"] = ROOT_REQUIRED_KEYS - root_keys
    result["root_optional_keys_present"] = ROOT_OPTIONAL_KEYS & root_keys

    cycle_list_id: int | None = None
    cycle_values = root_summary["items"].get("cycle_data", [])
    if len(cycle_values) == 1:
        value = cycle_values[0]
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
        cycle_record_ids = [
            child_id
            for child_id in containers[cycle_list_id].sequence_container_items
            if containers[child_id].kind == "dict"
        ]
    cycle_record_set = set(cycle_record_ids)
    for record_id in cycle_record_ids:
        result["cycle_record_seen"] = True
        summary = _mapping_summary(containers[record_id])
        keys = set(summary["keys"])
        result["cycle_record_missing_required_keys"].update(
            CYCLE_REQUIRED_KEYS - keys
        )
        present_optional = CYCLE_OPTIONAL_KEYS & keys
        result["cycle_optional_keys_any_record"].update(present_optional)
        result["cycle_optional_keys_all_records"].intersection_update(
            present_optional
        )
    if not cycle_record_ids:
        result["cycle_optional_keys_all_records"] = set()

    protocol_value_id_by_key: dict[str, int] = {}
    protocol_entry_ids: set[int] = set()
    for protocol_key in sorted(PROTOCOL_ROOT_KEYS):
        values = root_summary["items"].get(protocol_key, [])
        if not values:
            continue
        result["protocol_roles_present"].add(protocol_key)
        if len(values) != 1:
            result["protocol_roles_with_wrong_container_type"].add(protocol_key)
            continue
        value = values[0]
        if value.kind != "container" or value.container_id is None:
            result["protocol_roles_with_wrong_container_type"].add(protocol_key)
            continue
        container = containers[value.container_id]
        if container.kind != "list":
            result["protocol_roles_with_wrong_container_type"].add(protocol_key)
            continue
        protocol_value_id_by_key[protocol_key] = value.container_id
        if container.sequence_item_count == 0:
            result["protocol_roles_with_empty_container"].add(protocol_key)
        if container.sequence_noncontainer_count > 0 or any(
            containers[child_id].kind != "dict"
            for child_id in container.sequence_container_items
        ):
            result["protocol_roles_with_nonmapping_direct_element"].add(
                protocol_key
            )
        entries = [
            child_id
            for child_id in container.sequence_container_items
            if containers[child_id].kind == "dict"
        ]
        if not entries:
            result["protocol_roles_with_no_entry"].add(protocol_key)
        else:
            result["protocol_entry_seen_roles"].add(protocol_key)
        for entry_id in entries:
            protocol_entry_ids.add(entry_id)
            keys = set(_mapping_summary(containers[entry_id])["keys"])
            result["protocol_entry_missing_required_keys"].update(
                PROTOCOL_ENTRY_REQUIRED_KEYS - keys
            )

    known_root = ROOT_REQUIRED_KEYS | ROOT_OPTIONAL_KEYS
    known_cycle = CYCLE_REQUIRED_KEYS | CYCLE_OPTIONAL_KEYS
    known_protocol = PROTOCOL_ENTRY_REQUIRED_KEYS
    roles_by_container: defaultdict[int, set[str]] = defaultdict(set)
    visited: set[tuple[int, str]] = set()
    pending: list[tuple[int, str]] = [(root_id, "root")]
    while pending:
        container_id, role = pending.pop()
        roles_by_container[container_id].add(role)
        marker = (container_id, role)
        if marker in visited:
            continue
        visited.add(marker)
        container = containers[container_id]
        if container.kind == "dict":
            summary = _mapping_summary(container)
            result["nonstring_mapping_key_count"] += int(
                summary["nonstring_key_count"]
            )
            result["duplicate_string_key_count"] += int(
                summary["duplicate_string_key_count"]
            )
            for key, values in summary["items"].items():
                normalized = _normalize(key)
                if normalized in FORBIDDEN_NORMALIZED_KEYS:
                    result["forbidden_normalized_keys"].add(normalized)
                if role == "root":
                    if key in known_cycle | PROTOCOL_CONDITION_ONLY_KEYS:
                        result["misplaced_known_task_keys"].add(key)
                    elif (
                        key not in known_root
                        and normalized not in FORBIDDEN_NORMALIZED_KEYS
                    ):
                        result["unknown_key_hashes"].add(_digest(key))
                elif role == "cycle_record":
                    if key in known_root | PROTOCOL_CONDITION_ONLY_KEYS:
                        result["misplaced_known_task_keys"].add(key)
                    elif (
                        key not in known_cycle
                        and normalized not in FORBIDDEN_NORMALIZED_KEYS
                    ):
                        result["unknown_key_hashes"].add(_digest(key))
                elif role == "protocol_entry":
                    if key in (known_root | known_cycle) - known_protocol:
                        result["misplaced_known_task_keys"].add(key)
                    elif (
                        key not in known_protocol
                        and normalized not in FORBIDDEN_NORMALIZED_KEYS
                    ):
                        result["unknown_key_hashes"].add(_digest(key))
                else:
                    if key in known_root | known_cycle | known_protocol:
                        result["misplaced_known_task_keys"].add(key)
                    elif normalized not in FORBIDDEN_NORMALIZED_KEYS:
                        result["unknown_key_hashes"].add(_digest(key))

                for value in values:
                    if value.kind != "container" or value.container_id is None:
                        continue
                    child_role = "auxiliary"
                    if (
                        role == "root"
                        and key == "cycle_data"
                        and value.container_id == cycle_list_id
                    ):
                        child_role = "cycle_list"
                    elif (
                        role == "root"
                        and key in PROTOCOL_ROOT_KEYS
                        and protocol_value_id_by_key.get(key) == value.container_id
                    ):
                        child_role = "protocol_list"
                    pending.append((value.container_id, child_role))
        else:
            for child_id in container.sequence_container_items:
                child_role = "auxiliary"
                if role == "cycle_list" and child_id in cycle_record_set:
                    child_role = "cycle_record"
                elif role == "protocol_list" and child_id in protocol_entry_ids:
                    child_role = "protocol_entry"
                pending.append((child_id, child_role))

    alias_role_sets = Counter()
    alias_count = 0
    for roles in roles_by_container.values():
        if len(roles) > 1 and roles & TASK_CONTAINER_ROLES:
            alias_count += 1
            alias_role_sets["|".join(sorted(roles))] += 1
    result["cross_role_alias_container_count"] = alias_count
    result["cross_role_alias_role_set_counts"] = alias_role_sets
    return result


def _audit_stream_with_hierarchy_callback(
    stream: BinaryIO, hierarchy_callback: HierarchyCallback
) -> dict[str, object]:
    stack: list[_Value] = []
    memo: dict[int, _Value] = {}
    containers: dict[int, _Container] = {}
    opcode_counts: Counter[str] = Counter()
    global_references: set[str] = set()
    unsupported_opcodes: set[str] = set()
    callsite_counts = {opcode: Counter() for opcode in CALLSITE_OPCODES}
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
                    containers,
                    {"LIST": "list", "TUPLE": "tuple", "FROZENSET": "set"}[
                        name
                    ],
                )
                _extend_sequence(_container_for(value, containers), items)
                del stack[mark:]
                stack.append(value)
            elif name == "DICT":
                mark = _mark_index(stack)
                value = _new_container(containers, "dict")
                _extend_mapping(
                    _container_for(value, containers), stack[mark + 1 :]
                )
                del stack[mark:]
                stack.append(value)
            elif name in {"TUPLE1", "TUPLE2", "TUPLE3"}:
                width = int(name[-1])
                if len(stack) < width:
                    raise StanfordEdgePathAliasA26Error("tuple stack underflow")
                items = stack[-width:]
                del stack[-width:]
                value = _new_container(containers, "tuple")
                _extend_sequence(_container_for(value, containers), items)
                stack.append(value)
            elif name == "APPEND":
                if len(stack) < 2:
                    raise StanfordEdgePathAliasA26Error("APPEND stack underflow")
                item = stack.pop()
                _extend_sequence(
                    _container_for(stack[-1], containers, expected_kind="list"),
                    [item],
                )
            elif name in {"APPENDS", "ADDITEMS"}:
                mark = _mark_index(stack)
                if mark == 0:
                    raise StanfordEdgePathAliasA26Error(
                        "sequence mutation has no target"
                    )
                expected = "list" if name == "APPENDS" else "set"
                _extend_sequence(
                    _container_for(
                        stack[mark - 1], containers, expected_kind=expected
                    ),
                    stack[mark + 1 :],
                )
                del stack[mark:]
            elif name == "SETITEM":
                if len(stack) < 3:
                    raise StanfordEdgePathAliasA26Error("SETITEM stack underflow")
                _extend_mapping(
                    _container_for(stack[-3], containers, expected_kind="dict"),
                    stack[-2:],
                )
                del stack[-2:]
            elif name == "SETITEMS":
                mark = _mark_index(stack)
                if mark == 0:
                    raise StanfordEdgePathAliasA26Error("SETITEMS has no target")
                _extend_mapping(
                    _container_for(
                        stack[mark - 1], containers, expected_kind="dict"
                    ),
                    stack[mark + 1 :],
                )
                del stack[mark:]
            elif name == "POP":
                if not stack:
                    raise StanfordEdgePathAliasA26Error("POP stack underflow")
                stack.pop()
            elif name == "POP_MARK":
                mark = _mark_index(stack)
                del stack[mark:]
            elif name == "DUP":
                if not stack:
                    raise StanfordEdgePathAliasA26Error("DUP stack underflow")
                stack.append(stack[-1])
            elif name == "MEMOIZE":
                if not stack:
                    raise StanfordEdgePathAliasA26Error("MEMOIZE stack underflow")
                memo[len(memo)] = stack[-1]
            elif name in {"PUT", "BINPUT", "LONG_BINPUT"}:
                if not stack:
                    raise StanfordEdgePathAliasA26Error("memo PUT stack underflow")
                memo[_memo_index(argument)] = stack[-1]
            elif name in {"GET", "BINGET", "LONG_BINGET"}:
                index = _memo_index(argument)
                if index not in memo:
                    raise StanfordEdgePathAliasA26Error(
                        "memo GET references unknown index"
                    )
                stack.append(memo[index])
            elif name == "GLOBAL":
                words = str(argument).replace("\n", " ").split()
                reference = (
                    ".".join(words[:2])
                    if len(words) >= 2
                    else "<unresolved_global>"
                )
                global_references.add(reference)
                stack.append(_Value("global", text=reference))
            elif name == "STACK_GLOBAL":
                if len(stack) < 2:
                    raise StanfordEdgePathAliasA26Error(
                        "STACK_GLOBAL stack underflow"
                    )
                symbol = stack.pop()
                module = stack.pop()
                if (
                    module.kind == symbol.kind == "string"
                    and module.text
                    and symbol.text
                ):
                    reference = f"{module.text}.{symbol.text}"
                else:
                    reference = "<unresolved_stack_global>"
                global_references.add(reference)
                stack.append(_Value("global", text=reference))
            elif name == "REDUCE":
                if len(stack) < 2:
                    raise StanfordEdgePathAliasA26Error("REDUCE stack underflow")
                callable_value = stack[-2]
                resolved = (
                    callable_value.kind == "global"
                    and callable_value.text in ALLOWLISTED_REDUCE_CALLABLES
                )
                producer = callable_value.text if resolved else None
                _increment_callsite(callsite_counts, "REDUCE", resolved, producer)
                del stack[-2:]
                stack.append(
                    _Value("reconstructed", text=producer)
                    if resolved
                    else _Value("unresolved_reconstruction")
                )
            elif name == "BUILD":
                if len(stack) < 2:
                    raise StanfordEdgePathAliasA26Error("BUILD stack underflow")
                receiver = stack[-2]
                resolved = (
                    receiver.kind == "reconstructed"
                    and receiver.text in ALLOWLISTED_BUILD_RECEIVER_PRODUCERS
                )
                producer = receiver.text if resolved else None
                _increment_callsite(callsite_counts, "BUILD", resolved, producer)
                stack.pop()
                if not resolved:
                    stack[-1] = _Value("unresolved_reconstruction")
            elif name in {"NEWOBJ", "NEWOBJ_EX"}:
                width = 2 if name == "NEWOBJ" else 3
                if len(stack) < width:
                    raise StanfordEdgePathAliasA26Error(
                        f"{name} stack underflow"
                    )
                class_value = stack[-width]
                resolved = (
                    class_value.kind == "global"
                    and class_value.text in ALLOWLISTED_NEWOBJ_CLASSES
                )
                producer = class_value.text if resolved else None
                _increment_callsite(callsite_counts, name, resolved, producer)
                del stack[-width:]
                stack.append(
                    _Value("reconstructed", text=producer)
                    if resolved
                    else _Value("unresolved_reconstruction")
                )
            elif name in {"OBJ", "INST"}:
                _increment_callsite(callsite_counts, name, False)
                mark = _mark_index(stack)
                del stack[mark:]
                stack.append(_Value("unresolved_reconstruction"))
            elif name in UNSUPPORTED_REFERENCE_OPCODES:
                unsupported_opcodes.add(name)
                if name in {"PERSID", "EXT1", "EXT2", "EXT4", "NEXT_BUFFER"}:
                    stack.append(_UNKNOWN)
                elif name == "BINPERSID":
                    if not stack:
                        raise StanfordEdgePathAliasA26Error(
                            "BINPERSID stack underflow"
                        )
                elif name == "READONLY_BUFFER" and not stack:
                    raise StanfordEdgePathAliasA26Error(
                        "READONLY_BUFFER stack underflow"
                    )
            elif name == "STOP":
                stop_count += 1
                if not stack:
                    raise StanfordEdgePathAliasA26Error("STOP has empty stack")
                root = stack[-1]
            else:
                raise StanfordEdgePathAliasA26Error(
                    f"unsupported opcode name: {name}"
                )
    except StanfordEdgePathAliasA26Error:
        raise
    except (EOFError, ValueError) as exc:
        raise StanfordEdgePathAliasA26Error(
            "malformed Pickle opcode stream"
        ) from exc
    if stop_count != 1:
        raise StanfordEdgePathAliasA26Error(
            "Pickle stream must contain exactly one STOP"
        )
    if stream.read(1):
        raise StanfordEdgePathAliasA26Error(
            "trailing bytes after Pickle STOP"
        )

    hierarchy = hierarchy_callback(root, containers)
    unknown_globals = global_references - KNOWN_GLOBALS
    unresolved = sum(
        counts.get("unresolved", 0) for counts in callsite_counts.values()
    )
    total = sum(counts.get("total", 0) for counts in callsite_counts.values())
    if unknown_globals or unsupported_opcodes or unresolved:
        dependency_class = "unresolved_or_unallowlisted_callsite_fail_closed"
    elif total:
        dependency_class = (
            "allowlisted_callsites_resolved_without_execution_not_safe_deserialization"
        )
    else:
        dependency_class = "no_reconstruction_callsites"
    return {
        "protocol": protocol,
        "opcode_counts": opcode_counts,
        "hierarchy": hierarchy,
        "global_references": global_references,
        "unknown_global_references": unknown_globals,
        "unsupported_reference_opcodes": unsupported_opcodes,
        "callsite_counts": callsite_counts,
        "dependency_class": dependency_class,
    }


def audit_stream_a26(stream: BinaryIO) -> dict[str, object]:
    """Audit one stream with an explicit, side-effect-free hierarchy callback."""
    return _audit_stream_with_hierarchy_callback(stream, _audit_hierarchy_a26)


def audit_stanford_edge_path_alias_a26(
    archive_path: str | Path,
    *,
    expected_member_count: int = 181,
    progress_callback=None,
) -> dict[str, object]:
    """Aggregate A26 path-role and callsite evidence without execution."""
    aggregate_opcodes: Counter[str] = Counter()
    protocols: Counter[str] = Counter()
    failures: Counter[str] = Counter()
    dependency_classes: Counter[str] = Counter()
    aggregate_callsites = {opcode: Counter() for opcode in CALLSITE_OPCODES}
    unknown_global_hash_members: Counter[str] = Counter()
    unsupported_reference_members: Counter[str] = Counter()
    unknown_key_hash_members: Counter[str] = Counter()
    root_optional_coverage: Counter[str] = Counter()
    cycle_optional_any_coverage: Counter[str] = Counter()
    cycle_optional_all_coverage: Counter[str] = Counter()
    root_missing_members: Counter[str] = Counter()
    cycle_missing_members: Counter[str] = Counter()
    protocol_role_presence: Counter[str] = Counter()
    protocol_wrong_type: Counter[str] = Counter()
    protocol_empty: Counter[str] = Counter()
    protocol_nonmapping: Counter[str] = Counter()
    protocol_no_entry: Counter[str] = Counter()
    protocol_entry_seen: Counter[str] = Counter()
    protocol_missing_fields: Counter[str] = Counter()
    misplaced_members: Counter[str] = Counter()
    alias_role_set_members: Counter[str] = Counter()
    root_nonmapping = cycle_wrong_type = cycle_empty = 0
    cycle_nonmapping = no_cycle_record = forbidden_members = 0
    unknown_key_members = nonstring_members = duplicate_members = 0
    unresolved_callsite_members = cross_role_alias_members = 0
    cross_role_alias_containers = completed = 0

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
            raise StanfordEdgePathAliasA26Error(
                "Pickle member count differs from frozen cohort"
            )
        for ordinal, info in enumerate(infos, start=1):
            try:
                with archive.open(info, "r") as stream:
                    audit = audit_stream_a26(stream)
            except (
                BadZipFile,
                EOFError,
                OSError,
                StanfordHierarchicalSchemaA23Error,
            ) as exc:
                failures[type(exc).__name__] += 1
                if progress_callback:
                    progress_callback(ordinal, len(infos), False)
                continue
            completed += 1
            protocols[str(audit["protocol"])] += 1
            aggregate_opcodes.update(audit["opcode_counts"])
            hierarchy = audit["hierarchy"]
            root_nonmapping += int(not hierarchy["root_is_mapping"])
            for key in hierarchy["root_missing_required_keys"]:
                root_missing_members[key] += 1
            for key in hierarchy["root_optional_keys_present"]:
                root_optional_coverage[key] += 1
            cycle_wrong_type += int(
                not hierarchy["cycle_data_is_direct_root_list"]
            )
            cycle_empty += int(not hierarchy["cycle_data_is_nonempty"])
            cycle_nonmapping += int(
                hierarchy["cycle_data_has_nonmapping_direct_element"]
            )
            no_cycle_record += int(not hierarchy["cycle_record_seen"])
            for key in hierarchy["cycle_record_missing_required_keys"]:
                cycle_missing_members[key] += 1
            for key in hierarchy["cycle_optional_keys_any_record"]:
                cycle_optional_any_coverage[key] += 1
            for key in hierarchy["cycle_optional_keys_all_records"]:
                cycle_optional_all_coverage[key] += 1
            for key in hierarchy["protocol_roles_present"]:
                protocol_role_presence[key] += 1
            for key in hierarchy["protocol_roles_with_wrong_container_type"]:
                protocol_wrong_type[key] += 1
            for key in hierarchy["protocol_roles_with_empty_container"]:
                protocol_empty[key] += 1
            for key in hierarchy[
                "protocol_roles_with_nonmapping_direct_element"
            ]:
                protocol_nonmapping[key] += 1
            for key in hierarchy["protocol_roles_with_no_entry"]:
                protocol_no_entry[key] += 1
            for key in hierarchy["protocol_entry_seen_roles"]:
                protocol_entry_seen[key] += 1
            for key in hierarchy["protocol_entry_missing_required_keys"]:
                protocol_missing_fields[key] += 1
            for key in hierarchy["misplaced_known_task_keys"]:
                misplaced_members[key] += 1
            forbidden_members += int(bool(hierarchy["forbidden_normalized_keys"]))
            unknown_hashes = set(hierarchy["unknown_key_hashes"])
            unknown_key_members += int(bool(unknown_hashes))
            for value in unknown_hashes:
                unknown_key_hash_members[value] += 1
            nonstring_members += int(hierarchy["nonstring_mapping_key_count"] > 0)
            duplicate_members += int(hierarchy["duplicate_string_key_count"] > 0)
            member_alias_count = int(hierarchy["cross_role_alias_container_count"])
            cross_role_alias_members += int(member_alias_count > 0)
            cross_role_alias_containers += member_alias_count
            alias_role_set_members.update(hierarchy["cross_role_alias_role_set_counts"])
            dependency_classes[str(audit["dependency_class"])] += 1
            member_unresolved = 0
            for opcode, counts in audit["callsite_counts"].items():
                aggregate_callsites[opcode].update(counts)
                member_unresolved += counts.get("unresolved", 0)
            unresolved_callsite_members += int(member_unresolved > 0)
            for value in set(audit["unknown_global_references"]):
                unknown_global_hash_members[_digest(value)] += 1
            for value in set(audit["unsupported_reference_opcodes"]):
                unsupported_reference_members[value] += 1
            if progress_callback:
                progress_callback(ordinal, len(infos), True)

    container_status = (
        "passed" if completed == expected_member_count and not failures else "failed"
    )
    blockers = (
        root_nonmapping
        + sum(root_missing_members.values())
        + cycle_wrong_type
        + cycle_empty
        + cycle_nonmapping
        + no_cycle_record
        + sum(cycle_missing_members.values())
        + sum(protocol_wrong_type.values())
        + sum(protocol_empty.values())
        + sum(protocol_nonmapping.values())
        + sum(protocol_no_entry.values())
        + sum(protocol_missing_fields.values())
        + sum(misplaced_members.values())
        + forbidden_members
        + unknown_key_members
        + nonstring_members
        + duplicate_members
        + cross_role_alias_members
    )
    schema_status = (
        "passed"
        if container_status == "passed" and blockers == 0
        else "failed_or_blocked"
    )
    dependency_status = (
        "allowlisted_callsites_resolved_without_execution_not_safe_deserialization"
        if container_status == "passed"
        and unresolved_callsite_members == 0
        and not unknown_global_hash_members
        and not unsupported_reference_members
        else "unresolved_or_unallowlisted_callsite_fail_closed"
    )
    return {
        "computation_status": "completed",
        "expected_member_count": expected_member_count,
        "completed_member_count": completed,
        "container_failure_counts": dict(sorted(failures.items())),
        "container_CRC_and_stream_completion_status": container_status,
        "pickle_protocol_counts": dict(sorted(protocols.items())),
        "aggregate_opcode_name_counts": dict(sorted(aggregate_opcodes.items())),
        "members_with_nonmapping_root": root_nonmapping,
        "root_required_key_missing_member_counts": {
            key: root_missing_members.get(key, 0)
            for key in sorted(ROOT_REQUIRED_KEYS)
        },
        "root_optional_key_member_coverage": {
            key: root_optional_coverage.get(key, 0)
            for key in sorted(ROOT_OPTIONAL_KEYS)
        },
        "members_where_cycle_data_is_not_direct_root_list": cycle_wrong_type,
        "members_with_empty_cycle_data": cycle_empty,
        "members_with_nonmapping_direct_cycle_data_element": cycle_nonmapping,
        "members_with_no_cycle_record": no_cycle_record,
        "cycle_required_key_missing_in_any_record_member_counts": {
            key: cycle_missing_members.get(key, 0)
            for key in sorted(CYCLE_REQUIRED_KEYS)
        },
        "cycle_optional_key_present_in_any_record_member_coverage": {
            key: cycle_optional_any_coverage.get(key, 0)
            for key in sorted(CYCLE_OPTIONAL_KEYS)
        },
        "cycle_optional_key_present_in_all_records_member_coverage": {
            key: cycle_optional_all_coverage.get(key, 0)
            for key in sorted(CYCLE_OPTIONAL_KEYS)
        },
        "protocol_role_member_coverage": {
            key: protocol_role_presence.get(key, 0)
            for key in sorted(PROTOCOL_ROOT_KEYS)
        },
        "protocol_role_wrong_container_type_member_counts": {
            key: protocol_wrong_type.get(key, 0)
            for key in sorted(PROTOCOL_ROOT_KEYS)
        },
        "protocol_role_empty_container_member_counts": {
            key: protocol_empty.get(key, 0) for key in sorted(PROTOCOL_ROOT_KEYS)
        },
        "protocol_role_nonmapping_direct_element_member_counts": {
            key: protocol_nonmapping.get(key, 0)
            for key in sorted(PROTOCOL_ROOT_KEYS)
        },
        "protocol_role_no_entry_member_counts": {
            key: protocol_no_entry.get(key, 0)
            for key in sorted(PROTOCOL_ROOT_KEYS)
        },
        "protocol_entry_seen_member_coverage": {
            key: protocol_entry_seen.get(key, 0)
            for key in sorted(PROTOCOL_ROOT_KEYS)
        },
        "protocol_entry_required_key_missing_in_any_entry_member_counts": {
            key: protocol_missing_fields.get(key, 0)
            for key in sorted(PROTOCOL_ENTRY_REQUIRED_KEYS)
        },
        "misplaced_known_task_key_member_counts": dict(
            sorted(misplaced_members.items())
        ),
        "members_with_forbidden_outcome_or_split_key_at_any_depth": forbidden_members,
        "members_with_unknown_string_mapping_key_at_any_depth": unknown_key_members,
        "anonymous_unknown_mapping_key_hash_member_counts": dict(
            sorted(unknown_key_hash_members.items())
        ),
        "members_with_nonstring_mapping_key_at_any_depth": nonstring_members,
        "members_with_duplicate_string_mapping_key_at_any_depth": duplicate_members,
        "members_with_cross_role_container_alias": cross_role_alias_members,
        "cross_role_alias_container_count": cross_role_alias_containers,
        "cross_role_alias_role_set_counts": dict(
            sorted(alias_role_set_members.items())
        ),
        "hierarchical_edge_path_schema_contract_status": schema_status,
        "reconstruction_callsite_aggregate_counts": {
            opcode: {
                "total": counts.get("total", 0),
                "resolved": counts.get("resolved", 0),
                "unresolved": counts.get("unresolved", 0),
                **{
                    key: value
                    for key, value in sorted(counts.items())
                    if key.startswith("producer::")
                },
            }
            for opcode, counts in aggregate_callsites.items()
        },
        "reconstruction_dependency_class_member_counts": dict(
            sorted(dependency_classes.items())
        ),
        "members_with_any_unresolved_reconstruction_callsite": unresolved_callsite_members,
        "anonymous_unknown_global_hash_member_counts": dict(
            sorted(unknown_global_hash_members.items())
        ),
        "unsupported_reference_opcode_member_counts": dict(
            sorted(unsupported_reference_members.items())
        ),
        "reconstruction_callsite_dependency_status": dependency_status,
        "dependency_pass_does_not_mean_safe_deserialization": True,
        "a24_module_global_callback_mutated": False,
        "individual_member_identity_schema_rows_record_counts_or_failure_rows_exported": False,
        "pickle_reconstruction_or_deserialization_executed": False,
        "numeric_values_interpreted_or_exported": False,
        "endpoint_support_or_measurement_comparability_evaluated": False,
        "third_party_split_labels_used": False,
        "development_family_count_increment": 0,
        "training_authorized": False,
    }
