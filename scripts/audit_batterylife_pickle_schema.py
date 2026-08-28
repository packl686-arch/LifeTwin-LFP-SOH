"""Inspect BatteryLife processed Pickle structure without deserializing it.

This utility deliberately uses :mod:`pickletools` instead of ``pickle.load``.
It reports container metadata, referenced reconstruction globals, and the
presence of documented schema keys while never emitting numeric array values.
It is an access-discipline aid, not a claim that arbitrary Pickle is safe.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import pickletools
from pathlib import Path
import zipfile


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


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _member_identity_sha256(infos: list[zipfile.ZipInfo]) -> str:
    material = "".join(
        f"{info.filename}\0{info.file_size}\0{info.compress_size}\0{info.CRC:08x}\n"
        for info in sorted(infos, key=lambda item: item.filename)
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def inspect_pickle_bytes(payload: bytes) -> dict[str, object]:
    """Return opcode/schema metadata without running reconstruction callables."""

    opcode_counts: Counter[str] = Counter()
    documented_keys_seen: set[str] = set()
    globals_seen: set[str] = set()
    recent_strings: list[str] = []
    protocol = 0

    for opcode, argument, _position in pickletools.genops(payload):
        opcode_counts[opcode.name] += 1
        if opcode.name == "PROTO":
            protocol = int(argument)
        if opcode.name in {"SHORT_BINUNICODE", "BINUNICODE", "UNICODE"}:
            value = str(argument)
            recent_strings.append(value)
            recent_strings = recent_strings[-2:]
            if value in DOCUMENTED_KEYS:
                documented_keys_seen.add(value)
        elif opcode.name == "GLOBAL":
            globals_seen.add(str(argument).replace("\n", "."))
        elif opcode.name == "STACK_GLOBAL" and len(recent_strings) >= 2:
            globals_seen.add(f"{recent_strings[-2]}.{recent_strings[-1]}")

    return {
        "pickle_protocol": protocol,
        "opcode_counts": dict(sorted(opcode_counts.items())),
        "documented_schema_keys_seen": sorted(documented_keys_seen),
        "reconstruction_globals_seen": sorted(globals_seen),
        "numeric_values_emitted": False,
        "deserialization_executed": False,
    }


def inspect_zip(
    archive: Path,
    member: str | None = None,
    *,
    all_members: bool = False,
) -> dict[str, object]:
    archive = archive.resolve()
    with zipfile.ZipFile(archive) as source:
        pkl_infos = [
            info
            for info in source.infolist()
            if not info.is_dir() and info.filename.lower().endswith(".pkl")
        ]
        if not pkl_infos:
            raise ValueError("archive contains no Pickle members")
        selected = (
            next((info for info in pkl_infos if info.filename == member), None)
            if member
            else sorted(pkl_infos, key=lambda item: item.filename)[0]
        )
        if selected is None:
            raise ValueError(f"member not found: {member}")
        payload = source.read(selected)
        pickle_audit = inspect_pickle_bytes(payload)
        all_member_audits: list[dict[str, object]] = []
        if all_members:
            for info in sorted(pkl_infos, key=lambda item: item.filename):
                audit = inspect_pickle_bytes(source.read(info))
                all_member_audits.append(
                    {
                        "member": info.filename,
                        "uncompressed_size_bytes": info.file_size,
                        "crc32": f"{info.CRC:08x}",
                        **audit,
                    }
                )

    result: dict[str, object] = {
        "archive_path": str(archive),
        "archive_size_bytes": archive.stat().st_size,
        "archive_sha256": _sha256(archive),
        "pickle_member_count": len(pkl_infos),
        "member_identity_sha256": _member_identity_sha256(pkl_infos),
        "selected_member": selected.filename,
        "selected_member_uncompressed_size_bytes": selected.file_size,
        "selected_member_crc32": f"{selected.CRC:08x}",
        **pickle_audit,
    }
    if all_members:
        expected_keys = set(pickle_audit["documented_schema_keys_seen"])
        result["all_member_static_audit"] = {
            "members_audited": len(all_member_audits),
            "all_protocol_4": all(
                item["pickle_protocol"] == 4 for item in all_member_audits
            ),
            "all_without_reconstruction_globals": all(
                not item["reconstruction_globals_seen"] for item in all_member_audits
            ),
            "all_without_reduce_build_persid_ext_opcodes": all(
                not (
                    set(item["opcode_counts"])
                    & {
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
                    }
                )
                for item in all_member_audits
            ),
            "all_documented_key_sets_match_selected": all(
                set(item["documented_schema_keys_seen"]) == expected_keys
                for item in all_member_audits
            ),
            "member_summaries": all_member_audits,
        }
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--member")
    parser.add_argument("--all-members", action="store_true")
    args = parser.parse_args()
    print(
        json.dumps(
            inspect_zip(args.archive, args.member, all_members=args.all_members),
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
