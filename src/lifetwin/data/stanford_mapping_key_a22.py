"""Nonexecuting Pickle abstract interpreter for proven mapping-key positions."""

from __future__ import annotations

import hashlib
import json
import pickletools
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import BinaryIO
from zipfile import BadZipFile, ZipFile


REQUIRED_KEYS = frozenset(
    {
        "cell_id",
        "cycle_data",
        "cycle_number",
        "current_in_A",
        "discharge_capacity_in_Ah",
        "time_in_s",
        "nominal_capacity_in_Ah",
    }
)
OPTIONAL_KEYS = frozenset(
    {
        "voltage_in_V",
        "charge_capacity_in_Ah",
        "temperature_in_C",
        "internal_resistance_in_ohm",
        "form_factor",
        "anode_material",
        "cathode_material",
        "electrolyte_material",
        "depth_of_charge",
        "depth_of_discharge",
        "already_spent_cycles",
        "max_voltage_limit_in_V",
        "min_voltage_limit_in_V",
        "max_current_limit_in_A",
        "min_current_limit_in_A",
        "reference",
        "description",
        "charge_protocol",
        "discharge_protocol",
        "SOC_interval",
    }
)
FORBIDDEN_NORMALIZED_KEYS = frozenset(
    {
        "cycle_life",
        "life",
        "lifetime",
        "l80",
        "label",
        "target",
        "remaining_useful_life",
        "rul",
        "end_of_life",
        "eol",
        "batterylife_split",
        "batterylife_train",
        "batterylife_validation",
        "batterylife_test",
        "third_party_split_label",
    }
)
KNOWN_GLOBALS = frozenset(
    {
        "numpy.core.multiarray._reconstruct",
        "numpy._core.multiarray._reconstruct",
        "numpy.ndarray",
        "numpy.dtype",
    }
)
RECONSTRUCTION_OPCODES = frozenset(
    {"GLOBAL", "STACK_GLOBAL", "REDUCE", "BUILD", "OBJ", "INST", "NEWOBJ", "NEWOBJ_EX"}
)
UNSUPPORTED_REFERENCE_OPCODES = frozenset(
    {"PERSID", "BINPERSID", "EXT1", "EXT2", "EXT4", "NEXT_BUFFER", "READONLY_BUFFER"}
)
STRING_OPCODES = frozenset(
    {"UNICODE", "BINUNICODE", "SHORT_BINUNICODE", "BINUNICODE8"}
)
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


class StanfordMappingKeyA22Error(ValueError):
    """Raised when a Pickle cannot be abstractly interpreted fail closed."""


@dataclass(frozen=True)
class _Value:
    kind: str
    text: str | None = None


_MARK = _Value("mark")
_UNKNOWN = _Value("unknown")
_CONTAINER = _Value("container")


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.casefold()).strip("_")


def _digest(values: list[str]) -> str:
    return hashlib.sha256(
        json.dumps(values, ensure_ascii=True, separators=(",", ":")).encode()
    ).hexdigest()


def _mark_index(stack: list[_Value]) -> int:
    for index in range(len(stack) - 1, -1, -1):
        if stack[index] == _MARK:
            return index
    raise StanfordMappingKeyA22Error("collection opcode has no MARK")


def _memo_index(argument: object) -> int:
    try:
        value = int(argument)
    except (TypeError, ValueError) as exc:
        raise StanfordMappingKeyA22Error("invalid memo index") from exc
    if value < 0:
        raise StanfordMappingKeyA22Error("negative memo index")
    return value


def _record_pairs(items: list[_Value], mapping_keys: list[str], nonstring: list[int]) -> None:
    if len(items) % 2:
        raise StanfordMappingKeyA22Error("mapping item sequence is not key-value paired")
    for index in range(0, len(items), 2):
        key = items[index]
        if key.kind == "string" and key.text is not None:
            mapping_keys.append(key.text)
        else:
            nonstring[0] += 1


def _audit_stream(stream: BinaryIO) -> dict[str, object]:
    stack: list[_Value] = []
    memo: dict[int, _Value] = {}
    mapping_keys: list[str] = []
    nonstring_key_count = [0]
    opcode_counts: Counter[str] = Counter()
    global_references: set[str] = set()
    unsupported_opcodes: set[str] = set()
    protocol: int | None = None
    stop_count = 0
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
                stack.append(_Value("string", str(argument)))
            elif name in SCALAR_OPCODES:
                stack.append(_UNKNOWN)
            elif name in {"EMPTY_DICT", "EMPTY_LIST", "EMPTY_TUPLE", "EMPTY_SET"}:
                stack.append(_CONTAINER)
            elif name in {"LIST", "TUPLE", "FROZENSET"}:
                mark = _mark_index(stack)
                del stack[mark:]
                stack.append(_CONTAINER)
            elif name == "DICT":
                mark = _mark_index(stack)
                _record_pairs(stack[mark + 1 :], mapping_keys, nonstring_key_count)
                del stack[mark:]
                stack.append(_CONTAINER)
            elif name in {"TUPLE1", "TUPLE2", "TUPLE3"}:
                width = int(name[-1])
                if len(stack) < width:
                    raise StanfordMappingKeyA22Error("tuple stack underflow")
                del stack[-width:]
                stack.append(_CONTAINER)
            elif name in {"APPEND", "ADDITEMS"}:
                if name == "APPEND":
                    if len(stack) < 2:
                        raise StanfordMappingKeyA22Error("APPEND stack underflow")
                    stack.pop()
                else:
                    mark = _mark_index(stack)
                    del stack[mark:]
            elif name == "APPENDS":
                mark = _mark_index(stack)
                del stack[mark:]
            elif name == "SETITEM":
                if len(stack) < 3:
                    raise StanfordMappingKeyA22Error("SETITEM stack underflow")
                key = stack[-2]
                _record_pairs([key, stack[-1]], mapping_keys, nonstring_key_count)
                del stack[-2:]
            elif name == "SETITEMS":
                mark = _mark_index(stack)
                _record_pairs(stack[mark + 1 :], mapping_keys, nonstring_key_count)
                del stack[mark:]
            elif name == "POP":
                if not stack:
                    raise StanfordMappingKeyA22Error("POP stack underflow")
                stack.pop()
            elif name == "POP_MARK":
                mark = _mark_index(stack)
                del stack[mark:]
            elif name == "DUP":
                if not stack:
                    raise StanfordMappingKeyA22Error("DUP stack underflow")
                stack.append(stack[-1])
            elif name == "MEMOIZE":
                if not stack:
                    raise StanfordMappingKeyA22Error("MEMOIZE stack underflow")
                memo[len(memo)] = stack[-1]
            elif name in {"PUT", "BINPUT", "LONG_BINPUT"}:
                if not stack:
                    raise StanfordMappingKeyA22Error("memo PUT stack underflow")
                memo[_memo_index(argument)] = stack[-1]
            elif name in {"GET", "BINGET", "LONG_BINGET"}:
                index = _memo_index(argument)
                if index not in memo:
                    raise StanfordMappingKeyA22Error("memo GET references unknown index")
                stack.append(memo[index])
            elif name == "GLOBAL":
                value = str(argument).replace("\n", " ").split()
                reference = ".".join(value[:2]) if len(value) >= 2 else "<unresolved_global>"
                global_references.add(reference)
                stack.append(_Value("global", reference))
            elif name == "STACK_GLOBAL":
                if len(stack) < 2:
                    raise StanfordMappingKeyA22Error("STACK_GLOBAL stack underflow")
                symbol = stack.pop()
                module = stack.pop()
                if module.kind == symbol.kind == "string" and module.text and symbol.text:
                    reference = f"{module.text}.{symbol.text}"
                else:
                    reference = "<unresolved_stack_global>"
                global_references.add(reference)
                stack.append(_Value("global", reference))
            elif name == "REDUCE":
                if len(stack) < 2:
                    raise StanfordMappingKeyA22Error("REDUCE stack underflow")
                del stack[-2:]
                stack.append(_UNKNOWN)
            elif name == "BUILD":
                if len(stack) < 2:
                    raise StanfordMappingKeyA22Error("BUILD stack underflow")
                stack.pop()
            elif name in {"NEWOBJ", "OBJ", "INST"}:
                if name == "NEWOBJ":
                    if len(stack) < 2:
                        raise StanfordMappingKeyA22Error("NEWOBJ stack underflow")
                    del stack[-2:]
                else:
                    mark = _mark_index(stack)
                    del stack[mark:]
                stack.append(_UNKNOWN)
            elif name == "NEWOBJ_EX":
                if len(stack) < 3:
                    raise StanfordMappingKeyA22Error("NEWOBJ_EX stack underflow")
                del stack[-3:]
                stack.append(_UNKNOWN)
            elif name in UNSUPPORTED_REFERENCE_OPCODES:
                unsupported_opcodes.add(name)
                if name in {"PERSID", "EXT1", "EXT2", "EXT4", "NEXT_BUFFER"}:
                    stack.append(_UNKNOWN)
                elif name == "BINPERSID":
                    if not stack:
                        raise StanfordMappingKeyA22Error("BINPERSID stack underflow")
                elif name == "READONLY_BUFFER" and not stack:
                    raise StanfordMappingKeyA22Error("READONLY_BUFFER stack underflow")
            elif name == "STOP":
                stop_count += 1
            else:
                raise StanfordMappingKeyA22Error(f"unsupported opcode name: {name}")
    except StanfordMappingKeyA22Error:
        raise
    except (EOFError, ValueError) as exc:
        raise StanfordMappingKeyA22Error("malformed Pickle opcode stream") from exc
    if stop_count != 1:
        raise StanfordMappingKeyA22Error("Pickle stream must contain exactly one STOP")
    if stream.read(1):
        raise StanfordMappingKeyA22Error("trailing bytes after Pickle STOP")
    normalized_keys = {_normalize(value): value for value in mapping_keys}
    known_keys = set(mapping_keys) & (REQUIRED_KEYS | OPTIONAL_KEYS)
    forbidden_keys = set(normalized_keys) & FORBIDDEN_NORMALIZED_KEYS
    unknown_keys = {
        value
        for value in mapping_keys
        if value not in REQUIRED_KEYS | OPTIONAL_KEYS
        and _normalize(value) not in FORBIDDEN_NORMALIZED_KEYS
    }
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
        "known_mapping_keys": known_keys,
        "forbidden_normalized_keys": forbidden_keys,
        "unknown_mapping_key_hashes": {_digest([value]) for value in unknown_keys},
        "nonstring_mapping_key_count": nonstring_key_count[0],
        "global_references": global_references,
        "unknown_global_references": unknown_globals,
        "unsupported_reference_opcodes": unsupported_opcodes,
        "reconstruction_class": reconstruction_class,
    }


def audit_stanford_mapping_key_a22(
    archive_path: str | Path,
    *,
    expected_member_count: int = 181,
    progress_callback=None,
) -> dict[str, object]:
    """Aggregate corrected mapping-key, CRC, and reconstruction evidence."""
    aggregate_opcodes: Counter[str] = Counter()
    protocols: Counter[str] = Counter()
    failures: Counter[str] = Counter()
    known_field_coverage: Counter[str] = Counter()
    reconstruction_classes: Counter[str] = Counter()
    global_member_counts: Counter[str] = Counter()
    unknown_global_member_counts: Counter[str] = Counter()
    unsupported_reference_member_counts: Counter[str] = Counter()
    unknown_key_hash_member_counts: Counter[str] = Counter()
    required_missing_members = 0
    forbidden_key_members = 0
    unknown_key_members = 0
    nonstring_key_members = 0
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
            raise StanfordMappingKeyA22Error("Pickle member count differs from frozen cohort")
        for ordinal, info in enumerate(infos, start=1):
            try:
                with archive.open(info, "r") as stream:
                    audit = _audit_stream(stream)
            except (BadZipFile, EOFError, OSError, StanfordMappingKeyA22Error) as exc:
                failures[type(exc).__name__] += 1
                if progress_callback:
                    progress_callback(ordinal, len(infos), False)
                continue
            completed += 1
            protocols[str(audit["protocol"])] += 1
            aggregate_opcodes.update(audit["opcode_counts"])
            known = set(audit["known_mapping_keys"])
            for field in known:
                known_field_coverage[field] += 1
            required_missing_members += int(not REQUIRED_KEYS <= known)
            forbidden_key_members += int(bool(audit["forbidden_normalized_keys"]))
            unknown_hashes = set(audit["unknown_mapping_key_hashes"])
            unknown_key_members += int(bool(unknown_hashes))
            for value in unknown_hashes:
                unknown_key_hash_member_counts[value] += 1
            nonstring_key_members += int(audit["nonstring_mapping_key_count"] > 0)
            reconstruction_classes[str(audit["reconstruction_class"])] += 1
            for value in set(audit["global_references"]):
                global_member_counts[value] += 1
            for value in set(audit["unknown_global_references"]):
                unknown_global_member_counts[_digest([value])] += 1
            for value in set(audit["unsupported_reference_opcodes"]):
                unsupported_reference_member_counts[value] += 1
            if progress_callback:
                progress_callback(ordinal, len(infos), True)
    container_status = (
        "passed" if completed == expected_member_count and not failures else "failed"
    )
    schema_status = (
        "passed"
        if container_status == "passed"
        and required_missing_members == 0
        and forbidden_key_members == 0
        and unknown_key_members == 0
        and nonstring_key_members == 0
        else "failed_or_blocked"
    )
    reconstruction_status = (
        "pure_builtin_or_known_reconstruction_only"
        if container_status == "passed"
        and not unknown_global_member_counts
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
        "known_mapping_key_member_coverage": {
            field: known_field_coverage.get(field, 0)
            for field in sorted(REQUIRED_KEYS | OPTIONAL_KEYS)
        },
        "required_core_mapping_keys": sorted(REQUIRED_KEYS),
        "optional_allowed_mapping_keys": sorted(OPTIONAL_KEYS),
        "members_missing_any_required_core_key": required_missing_members,
        "members_with_forbidden_outcome_or_split_key": forbidden_key_members,
        "members_with_unknown_string_mapping_key": unknown_key_members,
        "anonymous_unknown_mapping_key_hash_member_counts": dict(
            sorted(unknown_key_hash_member_counts.items())
        ),
        "members_with_nonstring_mapping_key": nonstring_key_members,
        "mapping_schema_contract_status": schema_status,
        "reconstruction_class_member_counts": dict(sorted(reconstruction_classes.items())),
        "known_reconstruction_global_member_counts": dict(
            sorted(
                (key, value)
                for key, value in global_member_counts.items()
                if key in KNOWN_GLOBALS
            )
        ),
        "anonymous_unknown_global_hash_member_counts": dict(
            sorted(unknown_global_member_counts.items())
        ),
        "unsupported_reference_opcode_member_counts": dict(
            sorted(unsupported_reference_member_counts.items())
        ),
        "reconstruction_dependency_status": reconstruction_status,
        "individual_member_identity_key_rows_or_failure_rows_exported": False,
        "pickle_reconstruction_or_deserialization_executed": False,
        "numeric_values_interpreted_or_exported": False,
        "endpoint_support_or_measurement_comparability_evaluated": False,
        "third_party_split_labels_used": False,
        "development_family_count_increment": 0,
        "training_authorized": False,
    }
