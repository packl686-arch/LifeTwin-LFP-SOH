"""Freeze A69 nested RWTH schema inventory bytes."""

from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import sys


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A69_RWTH_NESTED_SCHEMA_INVENTORY_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A69_RWTH_NESTED_SCHEMA_INVENTORY_IMPLEMENTATION_LOCK_20260828.json"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        + "\n"
    ).encode("utf-8")


def main() -> int:
    protocol_path = ROOT / PROTOCOL_REL
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    expected = "LIFETWIN_Q1_V2_1_A69_RWTH_NESTED_SCHEMA_INVENTORY_20260828"
    if protocol.get("protocol_id") != expected:
        raise SystemExit("A69 protocol identity drift")
    if protocol.get("status") != "post_A68_nested_ZIP_discovery_outcome_free_preexecution":
        raise SystemExit("A69 protocol is not frozen preexecution")
    scope = protocol.get("execution_scope", {})
    if scope.get("execution_authorized") is not True:
        raise SystemExit("A69 execution is not authorized")
    if scope.get("RUN_STARTED_required_before_archive_open") is not True:
        raise SystemExit("A69 reservation contract drift")
    for forbidden in (
        "numeric_row_or_array_access_authorized",
        "capacity_or_current_value_access_authorized",
        "endpoint_or_lifetime_access_authorized",
        "qualification_counts_authorized",
        "prediction_generation_authorized",
        "holdout_scoring_authorized",
    ):
        if scope.get(forbidden) is not False:
            raise SystemExit(f"A69 outcome firewall drift: {forbidden}")

    paths = {
        "freezer": "scripts/freeze_a69_rwth_nested_schema_inventory.py",
        "runner": "scripts/run_a69_rwth_nested_schema_inventory.py",
        "nested_inventory_module": "src/lifetwin/data/rwth_nested_schema_a69.py",
        "a68_inventory_module": "src/lifetwin/data/rwth_member_schema_a68.py",
        "run_reservation": "src/lifetwin/experiments/run_reservation.py",
        "tests": "tests/test_rwth_nested_schema_a69.py",
        "environment": "uv.lock",
        "a68_complete": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a68_rwth_member_schema_inventory_a1/COMPLETE.json"
        ),
        "a68_manifest": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a68_rwth_member_schema_inventory_a1/PAYLOAD_MANIFEST.json"
        ),
        "a68_result": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a68_rwth_member_schema_inventory_a1/rwth_member_schema_inventory.json"
        ),
        "a68_lock": (
            "research/early_cycle_shift/q1_protocol_v2/"
            "A68_RWTH_MEMBER_SCHEMA_INVENTORY_IMPLEMENTATION_LOCK_20260828.json"
        ),
        "a67_complete": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a67_final_four_source_model_a1/COMPLETE.json"
        ),
    }
    bindings = {}
    for role, relative in paths.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing A69 binding: {relative}")
        bindings[role] = {
            "path": relative,
            "size_bytes": path.stat().st_size,
            "sha256": sha256(path),
        }

    parent = protocol["A68_parent"]
    for role, expected_hash in (
        ("a68_complete", parent["COMPLETE_sha256"]),
        ("a68_manifest", parent["PAYLOAD_MANIFEST_sha256"]),
        ("a68_result", parent["result_sha256"]),
    ):
        if bindings[role]["sha256"] != expected_hash:
            raise SystemExit(f"A69 A68 parent hash drift: {role}")
    if bindings["a67_complete"]["sha256"] != protocol["sealed_development_model"][
        "COMPLETE_sha256"
    ]:
        raise SystemExit("A69 A67 model binding drift")

    a68 = json.loads((ROOT / paths["a68_result"]).read_text(encoding="utf-8"))
    matches = [
        row
        for row in a68.get("members", [])
        if row.get("member_name") == parent["nested_member_name"]
    ]
    if len(matches) != 1:
        raise SystemExit("A69 frozen nested member is not unique in A68")
    row = matches[0]
    if (
        row.get("compression_method") != 0
        or row.get("uncompressed_size_bytes") != parent["nested_member_size_bytes"]
        or row.get("magic_hex") != parent["nested_member_magic_hex"]
        or a68.get("numeric_rows_read") is not False
        or a68.get("qualification_counts_computed") is not False
    ):
        raise SystemExit("A69 A68 nested-ZIP evidence drift")

    archive_contract = protocol["archive_binding"]
    archive = Path(archive_contract["path"])
    if not archive.is_file() or archive.stat().st_size != archive_contract["size_bytes"]:
        raise SystemExit("A69 archive path/size drift")
    runtime = {
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "python_executable_name": Path(sys.executable).name,
        "zipfile_module": "stdlib",
    }
    bundle = hashlib.sha256(
        canonical(
            {
                "protocol_sha256": sha256(protocol_path),
                "bindings": bindings,
                "archive_identity": archive_contract,
                "runtime": runtime,
            }
        )
    ).hexdigest()
    lock = {
        "schema_version": 1,
        "lock_type": "A69_RWTH_NESTED_SCHEMA_INVENTORY_IMPLEMENTATION_LOCK",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": sha256(protocol_path),
        "implementation_bundle_sha256": bundle,
        "bindings": bindings,
        "archive_identity": {
            **archive_contract,
            "payload_hash_reverified_only_after_RUN_STARTED": True,
        },
        "runtime": runtime,
        "written_at_local": datetime.now().astimezone().isoformat(),
        "execution_boundary": {
            "A67_model_sealed_before_access": True,
            "nested_member_names_or_payload_access_during_freeze": False,
            "numeric_rows_read": False,
            "capacity_or_endpoint_values_read": False,
            "qualification_counts_computed": False,
            "prediction_commitment_created": False,
            "scientific_evidence_increment": 0,
            "current_pointer_unchanged": True,
        },
    }
    output = ROOT / LOCK_REL
    if output.exists():
        raise SystemExit(f"refusing to overwrite A69 lock: {output}")
    payload = canonical(lock)
    with output.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    print(
        json.dumps(
            {
                "lock_path": LOCK_REL.as_posix(),
                "lock_sha256": hashlib.sha256(payload).hexdigest(),
                "implementation_bundle_sha256": bundle,
                "runtime": runtime,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
