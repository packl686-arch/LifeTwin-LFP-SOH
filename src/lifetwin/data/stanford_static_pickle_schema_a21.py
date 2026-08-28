"""Cohort-level static Pickle audit without reconstruction or numeric semantics."""

from __future__ import annotations

import hashlib
import json
import pickletools
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import BinaryIO
from zipfile import BadZipFile, ZipFile


DOCUMENTED_KEYS = frozenset(
    {
        "cell_id",
        "cycle_data",
        "cycle_number",
        "current_in_A",
        "voltage_in_V",
        "charge_capacity_in_Ah",
        "discharge_capacity_in_Ah",
        "time_in_s",
        "temperature_in_C",
        "internal_resistance_in_ohm",
        "form_factor",
        "anode_material",
        "cathode_material",
        "electrolyte_material",
        "nominal_capacity_in_Ah",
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
DANGEROUS_OPCODES = frozenset(
    {
        "GLOBAL",
        "STACK_GLOBAL",
        "REDUCE",
        "BUILD",
        "PERSID",
        "BINPERSID",
        "EXT1",
        "EXT2",
        "EXT4",
        "OBJ",
        "INST",
        "NEWOBJ",
        "NEWOBJ_EX",
        "NEXT_BUFFER",
        "READONLY_BUFFER",
    }
)
STRING_OPCODES = frozenset(
    {"UNICODE", "BINUNICODE", "SHORT_BINUNICODE", "BINUNICODE8"}
)


class StanfordStaticPickleSchemaA21Error(ValueError):
    """Raised for an archive-level A21 contract violation."""


def _digest(values: list[str]) -> str:
    return hashlib.sha256(
        json.dumps(values, ensure_ascii=True, separators=(",", ":")).encode()
    ).hexdigest()


def _audit_stream(stream: BinaryIO) -> dict[str, object]:
    opcode_counts: Counter[str] = Counter()
    keys: set[str] = set()
    globals_seen: set[str] = set()
    recent_strings: list[str] = []
    protocol: int | None = None
    try:
        for opcode, argument, _position in pickletools.genops(stream):
            name = opcode.name
            opcode_counts[name] += 1
            if name == "PROTO":
                protocol = int(argument)
            if name in STRING_OPCODES:
                value = str(argument)
                recent_strings.append(value)
                recent_strings = recent_strings[-2:]
                if value in DOCUMENTED_KEYS:
                    keys.add(value)
            elif name == "GLOBAL":
                globals_seen.add(str(argument).replace("\n", "."))
                recent_strings.clear()
            elif name == "STACK_GLOBAL":
                if len(recent_strings) >= 2:
                    globals_seen.add(f"{recent_strings[-2]}.{recent_strings[-1]}")
                else:
                    globals_seen.add("<unresolved_stack_global>")
                recent_strings.clear()
            elif name not in {"MEMOIZE", "BINPUT", "LONG_BINPUT", "FRAME"}:
                recent_strings.clear()
    except (EOFError, ValueError) as exc:
        raise StanfordStaticPickleSchemaA21Error(
            "malformed Pickle opcode stream"
        ) from exc
    trailing = stream.read(1)
    if trailing:
        raise StanfordStaticPickleSchemaA21Error("trailing bytes after Pickle STOP")
    if opcode_counts["STOP"] != 1:
        raise StanfordStaticPickleSchemaA21Error(
            "Pickle stream does not contain exactly one STOP"
        )
    return {
        "protocol": protocol,
        "opcode_counts": opcode_counts,
        "documented_keys": keys,
        "global_references": globals_seen,
        "dangerous_opcodes": set(opcode_counts) & DANGEROUS_OPCODES,
    }


def audit_stanford_static_pickle_schema_a21(
    archive_path: str | Path,
    *,
    expected_member_count: int = 181,
    progress_callback=None,
) -> dict[str, object]:
    """Audit every Pickle stream and emit cohort aggregates only."""
    archive_path = Path(archive_path)
    aggregate_opcodes: Counter[str] = Counter()
    protocols: Counter[str] = Counter()
    key_signatures: Counter[str] = Counter()
    global_references: set[str] = set()
    dangerous_counts: Counter[str] = Counter()
    failure_counts: Counter[str] = Counter()
    key_union: set[str] = set()
    key_intersection: set[str] | None = None
    global_member_count = 0
    dangerous_member_count = 0
    completed = 0
    with ZipFile(archive_path, "r") as archive:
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
            raise StanfordStaticPickleSchemaA21Error(
                "Pickle member count differs from the frozen cohort"
            )
        for ordinal, info in enumerate(infos, start=1):
            try:
                with archive.open(info, "r") as stream:
                    audit = _audit_stream(stream)
            except (BadZipFile, EOFError, OSError, StanfordStaticPickleSchemaA21Error) as exc:
                failure_counts[type(exc).__name__] += 1
                if progress_callback is not None:
                    progress_callback(ordinal, len(infos), False)
                continue
            completed += 1
            protocols[str(audit["protocol"])] += 1
            aggregate_opcodes.update(audit["opcode_counts"])
            keys = set(audit["documented_keys"])
            key_union.update(keys)
            key_intersection = keys if key_intersection is None else key_intersection & keys
            signature = _digest(sorted(keys))
            key_signatures[signature] += 1
            globals_for_member = set(audit["global_references"])
            global_member_count += int(bool(globals_for_member))
            global_references.update(globals_for_member)
            dangerous_for_member = set(audit["dangerous_opcodes"])
            dangerous_member_count += int(bool(dangerous_for_member))
            for name in dangerous_for_member:
                dangerous_counts[name] += 1
            if progress_callback is not None:
                progress_callback(ordinal, len(infos), True)
    intersection = key_intersection or set()
    all_one_key_set = len(key_signatures) == 1
    static_gate = (
        completed == expected_member_count
        and not failure_counts
        and protocols == Counter({"4": expected_member_count})
        and global_member_count == 0
        and dangerous_member_count == 0
        and all_one_key_set
        and key_union == DOCUMENTED_KEYS
        and intersection == DOCUMENTED_KEYS
    )
    return {
        "computation_status": "completed",
        "expected_member_count": expected_member_count,
        "completed_member_count": completed,
        "failure_counts": dict(sorted(failure_counts.items())),
        "pickle_protocol_counts": dict(sorted(protocols.items())),
        "aggregate_opcode_name_counts": dict(sorted(aggregate_opcodes.items())),
        "documented_schema_key_union": sorted(key_union),
        "documented_schema_key_intersection": sorted(intersection),
        "anonymous_key_set_signature_counts": dict(sorted(key_signatures.items())),
        "all_members_share_one_documented_key_set": all_one_key_set,
        "aggregate_reconstruction_global_names": sorted(global_references),
        "member_count_with_reconstruction_global": global_member_count,
        "dangerous_opcode_member_counts": dict(sorted(dangerous_counts.items())),
        "member_count_with_any_dangerous_opcode": dangerous_member_count,
        "all_streams_static_safety_and_schema_gate_status": (
            "passed" if static_gate else "failed"
        ),
        "member_paths_identity_tokens_sizes_CRCs_or_failure_rows_exported": False,
        "pickle_deserialization_or_reconstruction_executed": False,
        "numeric_opcode_arguments_interpreted_or_exported": False,
        "cycle_capacity_lifetime_endpoint_or_support_derived": False,
        "third_party_split_labels_used": False,
        "development_family_count_increment": 0,
        "training_authorized": False,
    }
