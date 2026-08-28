"""A25 Stanford hierarchy with protocol-entry roles and A24 callsite provenance."""

from __future__ import annotations

import threading
from collections import Counter
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

import lifetwin.data.stanford_hierarchical_callsite_a24 as a24
from lifetwin.data.stanford_hierarchical_callsite_a24 import CALLSITE_OPCODES
from lifetwin.data.stanford_hierarchical_schema_a23 import (
    CYCLE_OPTIONAL_KEYS,
    CYCLE_REQUIRED_KEYS,
    FORBIDDEN_NORMALIZED_KEYS,
    ROOT_OPTIONAL_KEYS,
    ROOT_REQUIRED_KEYS,
    StanfordHierarchicalSchemaA23Error,
    _Container,
    _Value,
    _digest,
    _mapping_summary,
    _normalize,
)


PROTOCOL_ROOT_KEYS = frozenset({"charge_protocol", "discharge_protocol"})
PROTOCOL_ENTRY_REQUIRED_KEYS = frozenset(
    {
        "current_in_A",
        "end_soc",
        "end_voltage_in_V",
        "power_in_W",
        "rate_in_C",
        "start_soc",
        "start_voltage_in_V",
        "voltage_in_V",
    }
)
PROTOCOL_CONDITION_ONLY_KEYS = PROTOCOL_ENTRY_REQUIRED_KEYS - {
    "current_in_A",
    "voltage_in_V",
}
_OVERRIDE_LOCK = threading.RLock()


class StanfordProtocolRoleCallsiteA25Error(StanfordHierarchicalSchemaA23Error):
    """Raised when the A25 static audit cannot complete fail closed."""


def _audit_hierarchy_a25(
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
    }
    if not root_is_mapping:
        return result

    root_id = int(root.container_id)
    root_summary = _mapping_summary(containers[root_id])
    root_keys = set(root_summary["keys"])
    result["root_missing_required_keys"] = ROOT_REQUIRED_KEYS - root_keys
    result["root_optional_keys_present"] = ROOT_OPTIONAL_KEYS & root_keys

    cycle_list_id: int | None = None
    cycle_data_values = root_summary["items"].get("cycle_data", [])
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
        result["cycle_record_missing_required_keys"].update(CYCLE_REQUIRED_KEYS - keys)
        present_optional = CYCLE_OPTIONAL_KEYS & keys
        result["cycle_optional_keys_any_record"].update(present_optional)
        result["cycle_optional_keys_all_records"].intersection_update(present_optional)
    if not cycle_record_ids:
        result["cycle_optional_keys_all_records"] = set()

    protocol_list_ids: dict[int, str] = {}
    protocol_entry_ids_by_role: dict[str, list[int]] = {
        role: [] for role in sorted(PROTOCOL_ROOT_KEYS)
    }
    for role in sorted(PROTOCOL_ROOT_KEYS):
        values = root_summary["items"].get(role, [])
        if not values:
            continue
        result["protocol_roles_present"].add(role)
        if len(values) != 1:
            result["protocol_roles_with_wrong_container_type"].add(role)
            continue
        value = values[0]
        if value.kind != "container" or value.container_id is None:
            result["protocol_roles_with_wrong_container_type"].add(role)
            continue
        container = containers[value.container_id]
        if container.kind != "list":
            result["protocol_roles_with_wrong_container_type"].add(role)
            continue
        protocol_list_ids[value.container_id] = role
        if container.sequence_item_count == 0:
            result["protocol_roles_with_empty_container"].add(role)
        if container.sequence_noncontainer_count > 0 or any(
            containers[child_id].kind != "dict"
            for child_id in container.sequence_container_items
        ):
            result["protocol_roles_with_nonmapping_direct_element"].add(role)
        entries = [
            child_id
            for child_id in container.sequence_container_items
            if containers[child_id].kind == "dict"
        ]
        protocol_entry_ids_by_role[role] = entries
        if not entries:
            result["protocol_roles_with_no_entry"].add(role)
        else:
            result["protocol_entry_seen_roles"].add(role)
        for entry_id in entries:
            keys = set(_mapping_summary(containers[entry_id])["keys"])
            result["protocol_entry_missing_required_keys"].update(
                PROTOCOL_ENTRY_REQUIRED_KEYS - keys
            )
    protocol_entry_set = {
        entry_id for values in protocol_entry_ids_by_role.values() for entry_id in values
    }

    known_root = ROOT_REQUIRED_KEYS | ROOT_OPTIONAL_KEYS
    known_cycle = CYCLE_REQUIRED_KEYS | CYCLE_OPTIONAL_KEYS
    known_protocol = PROTOCOL_ENTRY_REQUIRED_KEYS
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
                    if key in known_cycle | PROTOCOL_CONDITION_ONLY_KEYS:
                        result["misplaced_known_task_keys"].add(key)
                    elif key not in known_root and normalized not in FORBIDDEN_NORMALIZED_KEYS:
                        result["unknown_key_hashes"].add(_digest(key))
                elif role == "cycle_record":
                    if key in known_root | PROTOCOL_CONDITION_ONLY_KEYS:
                        result["misplaced_known_task_keys"].add(key)
                    elif key not in known_cycle and normalized not in FORBIDDEN_NORMALIZED_KEYS:
                        result["unknown_key_hashes"].add(_digest(key))
                elif role == "protocol_entry":
                    if key in (known_root | known_cycle) - known_protocol:
                        result["misplaced_known_task_keys"].add(key)
                    elif key not in known_protocol and normalized not in FORBIDDEN_NORMALIZED_KEYS:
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
                    if role == "root" and key == "cycle_data" and value.container_id == cycle_list_id:
                        child_role = "cycle_list"
                    elif role == "root" and value.container_id in protocol_list_ids:
                        child_role = "protocol_list"
                    pending.append((value.container_id, child_role))
        else:
            for child_id in container.sequence_container_items:
                child_role = "auxiliary"
                if role == "cycle_list" and child_id in cycle_record_set:
                    child_role = "cycle_record"
                elif role == "protocol_list" and child_id in protocol_entry_set:
                    child_role = "protocol_entry"
                pending.append((child_id, child_role))
    return result


def _audit_stream_with_a25_hierarchy(stream) -> dict[str, object]:
    """Run the locked A24 parser with a scoped, single-threaded A25 hierarchy callback."""
    with _OVERRIDE_LOCK:
        original = a24._audit_hierarchy
        a24._audit_hierarchy = _audit_hierarchy_a25
        try:
            return a24._audit_stream(stream)
        finally:
            a24._audit_hierarchy = original


def audit_stanford_protocol_role_callsite_a25(
    archive_path: str | Path,
    *,
    expected_member_count: int = 181,
    progress_callback=None,
) -> dict[str, object]:
    """Aggregate A25 hierarchy and locked A24 callsite evidence without execution."""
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
    protocol_role_presence: Counter[str] = Counter()
    protocol_wrong_type: Counter[str] = Counter()
    protocol_empty: Counter[str] = Counter()
    protocol_nonmapping: Counter[str] = Counter()
    protocol_no_entry: Counter[str] = Counter()
    protocol_entry_seen: Counter[str] = Counter()
    protocol_missing_field_members: Counter[str] = Counter()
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
            raise StanfordProtocolRoleCallsiteA25Error(
                "Pickle member count differs from frozen cohort"
            )
        for ordinal, info in enumerate(infos, start=1):
            try:
                with archive.open(info, "r") as stream:
                    audit = _audit_stream_with_a25_hierarchy(stream)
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
            for key in hierarchy["protocol_roles_present"]:
                protocol_role_presence[key] += 1
            for key in hierarchy["protocol_roles_with_wrong_container_type"]:
                protocol_wrong_type[key] += 1
            for key in hierarchy["protocol_roles_with_empty_container"]:
                protocol_empty[key] += 1
            for key in hierarchy["protocol_roles_with_nonmapping_direct_element"]:
                protocol_nonmapping[key] += 1
            for key in hierarchy["protocol_roles_with_no_entry"]:
                protocol_no_entry[key] += 1
            for key in hierarchy["protocol_entry_seen_roles"]:
                protocol_entry_seen[key] += 1
            for key in hierarchy["protocol_entry_missing_required_keys"]:
                protocol_missing_field_members[key] += 1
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
        + sum(protocol_wrong_type.values())
        + sum(protocol_empty.values())
        + sum(protocol_nonmapping.values())
        + sum(protocol_no_entry.values())
        + sum(protocol_missing_field_members.values())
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
        "protocol_role_member_coverage": {
            key: protocol_role_presence.get(key, 0) for key in sorted(PROTOCOL_ROOT_KEYS)
        },
        "protocol_role_wrong_container_type_member_counts": {
            key: protocol_wrong_type.get(key, 0) for key in sorted(PROTOCOL_ROOT_KEYS)
        },
        "protocol_role_empty_container_member_counts": {
            key: protocol_empty.get(key, 0) for key in sorted(PROTOCOL_ROOT_KEYS)
        },
        "protocol_role_nonmapping_direct_element_member_counts": {
            key: protocol_nonmapping.get(key, 0) for key in sorted(PROTOCOL_ROOT_KEYS)
        },
        "protocol_role_no_entry_member_counts": {
            key: protocol_no_entry.get(key, 0) for key in sorted(PROTOCOL_ROOT_KEYS)
        },
        "protocol_entry_seen_member_coverage": {
            key: protocol_entry_seen.get(key, 0) for key in sorted(PROTOCOL_ROOT_KEYS)
        },
        "protocol_entry_required_key_missing_in_any_entry_member_counts": {
            key: protocol_missing_field_members.get(key, 0)
            for key in sorted(PROTOCOL_ENTRY_REQUIRED_KEYS)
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
