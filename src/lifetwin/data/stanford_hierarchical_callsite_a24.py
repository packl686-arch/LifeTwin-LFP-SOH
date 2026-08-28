"""A23 hierarchy plus per-callsite Pickle reconstruction provenance for A24."""

from __future__ import annotations

import pickletools
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import BinaryIO
from zipfile import BadZipFile, ZipFile

from lifetwin.data.stanford_hierarchical_schema_a23 import (
    CYCLE_OPTIONAL_KEYS,
    CYCLE_REQUIRED_KEYS,
    KNOWN_GLOBALS,
    ROOT_OPTIONAL_KEYS,
    ROOT_REQUIRED_KEYS,
    SCALAR_OPCODES,
    STRING_OPCODES,
    UNSUPPORTED_REFERENCE_OPCODES,
    StanfordHierarchicalSchemaA23Error,
    _MARK,
    _UNKNOWN,
    _Value,
    _audit_hierarchy,
    _container_for,
    _digest,
    _extend_mapping,
    _extend_sequence,
    _mark_index,
    _memo_index,
    _new_container,
)


ALLOWLISTED_REDUCE_CALLABLES = frozenset(
    {
        "numpy._core.multiarray._reconstruct",
        "numpy.core.multiarray._reconstruct",
        "numpy.dtype",
    }
)
ALLOWLISTED_NEWOBJ_CLASSES = frozenset()
ALLOWLISTED_BUILD_RECEIVER_PRODUCERS = ALLOWLISTED_REDUCE_CALLABLES
CALLSITE_OPCODES = ("REDUCE", "BUILD", "NEWOBJ", "NEWOBJ_EX", "OBJ", "INST")


class StanfordHierarchicalCallsiteA24Error(StanfordHierarchicalSchemaA23Error):
    """Raised when a Pickle cannot be abstractly interpreted fail closed."""


def _increment_callsite(
    counts: dict[str, Counter[str]], opcode: str, resolved: bool, producer: str | None = None
) -> None:
    counts[opcode]["total"] += 1
    counts[opcode]["resolved" if resolved else "unresolved"] += 1
    if resolved and producer is not None:
        counts[opcode][f"producer::{producer}"] += 1


def _audit_stream(stream: BinaryIO) -> dict[str, object]:
    stack: list[_Value] = []
    memo: dict[int, _Value] = {}
    containers = {}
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
                    raise StanfordHierarchicalCallsiteA24Error("tuple stack underflow")
                items = stack[-width:]
                del stack[-width:]
                value = _new_container(containers, "tuple")
                _extend_sequence(_container_for(value, containers), items)
                stack.append(value)
            elif name == "APPEND":
                if len(stack) < 2:
                    raise StanfordHierarchicalCallsiteA24Error("APPEND stack underflow")
                item = stack.pop()
                _extend_sequence(_container_for(stack[-1], containers, expected_kind="list"), [item])
            elif name in {"APPENDS", "ADDITEMS"}:
                mark = _mark_index(stack)
                if mark == 0:
                    raise StanfordHierarchicalCallsiteA24Error("sequence mutation has no target")
                expected = "list" if name == "APPENDS" else "set"
                _extend_sequence(
                    _container_for(stack[mark - 1], containers, expected_kind=expected),
                    stack[mark + 1 :],
                )
                del stack[mark:]
            elif name == "SETITEM":
                if len(stack) < 3:
                    raise StanfordHierarchicalCallsiteA24Error("SETITEM stack underflow")
                _extend_mapping(
                    _container_for(stack[-3], containers, expected_kind="dict"), stack[-2:]
                )
                del stack[-2:]
            elif name == "SETITEMS":
                mark = _mark_index(stack)
                if mark == 0:
                    raise StanfordHierarchicalCallsiteA24Error("SETITEMS has no target")
                _extend_mapping(
                    _container_for(stack[mark - 1], containers, expected_kind="dict"),
                    stack[mark + 1 :],
                )
                del stack[mark:]
            elif name == "POP":
                if not stack:
                    raise StanfordHierarchicalCallsiteA24Error("POP stack underflow")
                stack.pop()
            elif name == "POP_MARK":
                mark = _mark_index(stack)
                del stack[mark:]
            elif name == "DUP":
                if not stack:
                    raise StanfordHierarchicalCallsiteA24Error("DUP stack underflow")
                stack.append(stack[-1])
            elif name == "MEMOIZE":
                if not stack:
                    raise StanfordHierarchicalCallsiteA24Error("MEMOIZE stack underflow")
                memo[len(memo)] = stack[-1]
            elif name in {"PUT", "BINPUT", "LONG_BINPUT"}:
                if not stack:
                    raise StanfordHierarchicalCallsiteA24Error("memo PUT stack underflow")
                memo[_memo_index(argument)] = stack[-1]
            elif name in {"GET", "BINGET", "LONG_BINGET"}:
                index = _memo_index(argument)
                if index not in memo:
                    raise StanfordHierarchicalCallsiteA24Error("memo GET references unknown index")
                stack.append(memo[index])
            elif name == "GLOBAL":
                words = str(argument).replace("\n", " ").split()
                reference = ".".join(words[:2]) if len(words) >= 2 else "<unresolved_global>"
                global_references.add(reference)
                stack.append(_Value("global", text=reference))
            elif name == "STACK_GLOBAL":
                if len(stack) < 2:
                    raise StanfordHierarchicalCallsiteA24Error("STACK_GLOBAL stack underflow")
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
                    raise StanfordHierarchicalCallsiteA24Error("REDUCE stack underflow")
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
                    raise StanfordHierarchicalCallsiteA24Error("BUILD stack underflow")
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
            elif name == "NEWOBJ":
                if len(stack) < 2:
                    raise StanfordHierarchicalCallsiteA24Error("NEWOBJ stack underflow")
                class_value = stack[-2]
                resolved = (
                    class_value.kind == "global"
                    and class_value.text in ALLOWLISTED_NEWOBJ_CLASSES
                )
                producer = class_value.text if resolved else None
                _increment_callsite(callsite_counts, "NEWOBJ", resolved, producer)
                del stack[-2:]
                stack.append(
                    _Value("reconstructed", text=producer)
                    if resolved
                    else _Value("unresolved_reconstruction")
                )
            elif name == "NEWOBJ_EX":
                if len(stack) < 3:
                    raise StanfordHierarchicalCallsiteA24Error("NEWOBJ_EX stack underflow")
                class_value = stack[-3]
                resolved = (
                    class_value.kind == "global"
                    and class_value.text in ALLOWLISTED_NEWOBJ_CLASSES
                )
                producer = class_value.text if resolved else None
                _increment_callsite(callsite_counts, "NEWOBJ_EX", resolved, producer)
                del stack[-3:]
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
                        raise StanfordHierarchicalCallsiteA24Error("BINPERSID stack underflow")
                elif name == "READONLY_BUFFER" and not stack:
                    raise StanfordHierarchicalCallsiteA24Error("READONLY_BUFFER stack underflow")
            elif name == "STOP":
                stop_count += 1
                if not stack:
                    raise StanfordHierarchicalCallsiteA24Error("STOP has empty stack")
                root = stack[-1]
            else:
                raise StanfordHierarchicalCallsiteA24Error(f"unsupported opcode name: {name}")
    except StanfordHierarchicalCallsiteA24Error:
        raise
    except (EOFError, ValueError) as exc:
        raise StanfordHierarchicalCallsiteA24Error("malformed Pickle opcode stream") from exc
    if stop_count != 1:
        raise StanfordHierarchicalCallsiteA24Error("Pickle stream must contain exactly one STOP")
    if stream.read(1):
        raise StanfordHierarchicalCallsiteA24Error("trailing bytes after Pickle STOP")

    hierarchy = _audit_hierarchy(root, containers)
    unknown_globals = global_references - KNOWN_GLOBALS
    unresolved_callsite_count = sum(
        counts.get("unresolved", 0) for counts in callsite_counts.values()
    )
    total_callsite_count = sum(counts.get("total", 0) for counts in callsite_counts.values())
    if unknown_globals or unsupported_opcodes or unresolved_callsite_count:
        dependency_class = "unresolved_or_unallowlisted_callsite_fail_closed"
    elif total_callsite_count:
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


def audit_stanford_hierarchical_callsite_a24(
    archive_path: str | Path,
    *,
    expected_member_count: int = 181,
    progress_callback=None,
) -> dict[str, object]:
    """Aggregate path-aware hierarchy and resolved-callsite evidence without execution."""
    aggregate_opcodes: Counter[str] = Counter()
    protocols: Counter[str] = Counter()
    failures: Counter[str] = Counter()
    dependency_classes: Counter[str] = Counter()
    aggregate_callsites = {opcode: Counter() for opcode in CALLSITE_OPCODES}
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
    unresolved_callsite_members = 0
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
            raise StanfordHierarchicalCallsiteA24Error(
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
            dependency_classes[str(audit["dependency_class"])] += 1
            member_unresolved = 0
            for opcode, counts in audit["callsite_counts"].items():
                aggregate_callsites[opcode].update(counts)
                member_unresolved += counts.get("unresolved", 0)
            unresolved_callsite_members += int(member_unresolved > 0)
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
    dependency_status = (
        "allowlisted_callsites_resolved_without_execution_not_safe_deserialization"
        if container_status == "passed"
        and unresolved_callsite_members == 0
        and not unknown_global_hash_member_counts
        and not unsupported_reference_member_counts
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
            sorted(unknown_global_hash_member_counts.items())
        ),
        "unsupported_reference_opcode_member_counts": dict(
            sorted(unsupported_reference_member_counts.items())
        ),
        "reconstruction_callsite_dependency_status": dependency_status,
        "dependency_pass_does_not_mean_safe_deserialization": True,
        "individual_member_identity_schema_rows_record_counts_or_failure_rows_exported": False,
        "pickle_reconstruction_or_deserialization_executed": False,
        "numeric_values_interpreted_or_exported": False,
        "endpoint_support_or_measurement_comparability_evaluated": False,
        "third_party_split_labels_used": False,
        "development_family_count_increment": 0,
        "training_authorized": False,
    }
