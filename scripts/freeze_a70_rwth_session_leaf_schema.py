"""Freeze A70 outcome-free session/leaf inventory bytes."""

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
    "PROTOCOL_V2_1_AMENDMENT_A70_RWTH_SESSION_LEAF_SCHEMA_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A70_RWTH_SESSION_LEAF_SCHEMA_IMPLEMENTATION_LOCK_20260828.json"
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
    expected = "LIFETWIN_Q1_V2_1_A70_RWTH_SESSION_LEAF_SCHEMA_20260828"
    if protocol.get("protocol_id") != expected:
        raise SystemExit("A70 protocol identity drift")
    if protocol.get("status") != "post_A69_2217_session_ZIP_discovery_outcome_free_preexecution":
        raise SystemExit("A70 protocol is not frozen preexecution")
    scope = protocol.get("execution_scope", {})
    if scope.get("execution_authorized") is not True:
        raise SystemExit("A70 execution is not authorized")
    for forbidden in (
        "numeric_row_or_array_access_authorized",
        "capacity_or_current_value_access_authorized",
        "endpoint_or_lifetime_access_authorized",
        "qualification_counts_authorized",
        "prediction_generation_authorized",
        "holdout_scoring_authorized",
    ):
        if scope.get(forbidden) is not False:
            raise SystemExit(f"A70 outcome firewall drift: {forbidden}")

    paths = {
        "freezer": "scripts/freeze_a70_rwth_session_leaf_schema.py",
        "runner": "scripts/run_a70_rwth_session_leaf_schema.py",
        "leaf_inventory_module": "src/lifetwin/data/rwth_leaf_schema_a70.py",
        "a69_inventory_module": "src/lifetwin/data/rwth_nested_schema_a69.py",
        "a68_inventory_module": "src/lifetwin/data/rwth_member_schema_a68.py",
        "run_reservation": "src/lifetwin/experiments/run_reservation.py",
        "tests": "tests/test_rwth_leaf_schema_a70.py",
        "environment": "uv.lock",
        "a69_complete": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a69_rwth_nested_schema_inventory_a1/COMPLETE.json"
        ),
        "a69_manifest": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a69_rwth_nested_schema_inventory_a1/PAYLOAD_MANIFEST.json"
        ),
        "a69_result": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a69_rwth_nested_schema_inventory_a1/rwth_nested_schema_inventory.json"
        ),
        "a69_lock": (
            "research/early_cycle_shift/q1_protocol_v2/"
            "A69_RWTH_NESTED_SCHEMA_INVENTORY_IMPLEMENTATION_LOCK_20260828.json"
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
            raise SystemExit(f"missing A70 binding: {relative}")
        bindings[role] = {
            "path": relative,
            "size_bytes": path.stat().st_size,
            "sha256": sha256(path),
        }
    parent = protocol["A69_parent"]
    for role, expected_hash in (
        ("a69_complete", parent["COMPLETE_sha256"]),
        ("a69_manifest", parent["PAYLOAD_MANIFEST_sha256"]),
        ("a69_result", parent["result_sha256"]),
    ):
        if bindings[role]["sha256"] != expected_hash:
            raise SystemExit(f"A70 A69 parent hash drift: {role}")
    a69 = json.loads((ROOT / paths["a69_result"]).read_text(encoding="utf-8"))
    rows = [row for row in a69["nested_members"] if not row["is_directory"]]
    if (
        len(rows) != parent["session_archive_count"]
        or sum(row["compression_method"] == 0 for row in rows)
        != parent["stored_session_count"]
        or sum(row["compression_method"] == 8 for row in rows)
        != parent["deflated_session_count"]
        or sum(row["uncompressed_size_bytes"] == 0 for row in rows)
        != parent["empty_session_count"]
        or max(
            row["uncompressed_size_bytes"]
            for row in rows
            if row["compression_method"] == 8
        )
        != parent["maximum_deflated_uncompressed_bytes"]
        or a69.get("numeric_rows_read") is not False
    ):
        raise SystemExit("A70 A69 session inventory drift")
    archive = Path(protocol["archive_binding"]["path"])
    if not archive.is_file() or archive.stat().st_size != protocol["archive_binding"][
        "size_bytes"
    ]:
        raise SystemExit("A70 archive path/size drift")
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
                "archive_identity": protocol["archive_binding"],
                "runtime": runtime,
            }
        )
    ).hexdigest()
    lock = {
        "schema_version": 1,
        "lock_type": "A70_RWTH_SESSION_LEAF_SCHEMA_IMPLEMENTATION_LOCK",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": sha256(protocol_path),
        "implementation_bundle_sha256": bundle,
        "bindings": bindings,
        "archive_identity": {
            **protocol["archive_binding"],
            "payload_hash_reverified_only_after_RUN_STARTED": True,
        },
        "runtime": runtime,
        "written_at_local": datetime.now().astimezone().isoformat(),
        "execution_boundary": {
            "A67_model_sealed_before_access": True,
            "leaf_member_names_or_payload_access_during_freeze": False,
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
        raise SystemExit(f"refusing to overwrite A70 lock: {output}")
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
