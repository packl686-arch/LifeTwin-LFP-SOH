"""Freeze A68 outcome-free RWTH member/schema inventory bytes."""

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
    "PROTOCOL_V2_1_AMENDMENT_A68_RWTH_MEMBER_SCHEMA_INVENTORY_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A68_RWTH_MEMBER_SCHEMA_INVENTORY_IMPLEMENTATION_LOCK_20260828.json"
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
    expected_id = "LIFETWIN_Q1_V2_1_A68_RWTH_MEMBER_SCHEMA_INVENTORY_20260828"
    if protocol.get("protocol_id") != expected_id:
        raise SystemExit("A68 protocol identity drift")
    if (
        protocol.get("status")
        != "post_A67_model_lock_outcome_free_RWTH_member_schema_preexecution"
    ):
        raise SystemExit("A68 protocol is not in its frozen preexecution state")
    scope = protocol.get("execution_scope", {})
    if scope.get("execution_authorized") is not True:
        raise SystemExit("A68 execution is not authorized")
    if scope.get("RUN_STARTED_required_before_archive_open") is not True:
        raise SystemExit("A68 pre-access reservation contract drift")
    for forbidden in (
        "capacity_or_current_numeric_row_access_authorized",
        "endpoint_or_lifetime_access_authorized",
        "qualification_counts_authorized",
        "prediction_generation_authorized",
        "holdout_scoring_authorized",
    ):
        if scope.get(forbidden) is not False:
            raise SystemExit(f"A68 outcome firewall drift: {forbidden}")

    paths = {
        "freezer": "scripts/freeze_a68_rwth_member_schema_inventory.py",
        "runner": "scripts/run_a68_rwth_member_schema_inventory.py",
        "inventory_module": "src/lifetwin/data/rwth_member_schema_a68.py",
        "run_reservation": "src/lifetwin/experiments/run_reservation.py",
        "tests": "tests/test_rwth_member_schema_a68.py",
        "environment": "uv.lock",
        "a67_complete": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a67_final_four_source_model_a1/COMPLETE.json"
        ),
        "a67_manifest": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a67_final_four_source_model_a1/PAYLOAD_MANIFEST.json"
        ),
        "a67_model_commitment": (
            "research/early_cycle_shift/q1_v2_outputs/"
            "a67_final_four_source_model_a1/final_model_commitment.json"
        ),
        "a67_lock": (
            "research/early_cycle_shift/q1_protocol_v2/"
            "A67_FINAL_FOUR_SOURCE_MODEL_IMPLEMENTATION_LOCK_20260828.json"
        ),
        "a11_container_result": protocol["archive_binding"][
            "A11_container_metadata_result"
        ],
    }
    bindings = {}
    for role, relative in paths.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing A68 binding: {relative}")
        bindings[role] = {
            "path": relative,
            "size_bytes": path.stat().st_size,
            "sha256": sha256(path),
        }

    parent = protocol["parent_model_commitment"]
    for role, expected_hash in (
        ("a67_complete", parent["COMPLETE_sha256"]),
        ("a67_manifest", parent["PAYLOAD_MANIFEST_sha256"]),
        ("a67_model_commitment", parent["final_model_commitment_sha256"]),
    ):
        if bindings[role]["sha256"] != expected_hash:
            raise SystemExit(f"A68 parent A67 hash drift: {role}")

    a11 = json.loads(
        (ROOT / paths["a11_container_result"]).read_text(encoding="utf-8")
    )
    archive_contract = protocol["archive_binding"]
    if (
        a11.get("archive_size_bytes") != archive_contract["size_bytes"]
        or a11.get("archive_sha256") != archive_contract["sha256"]
        or a11.get("byte_identity_verified") is not True
        or a11.get("container", {}).get("central_directory_entry_count") != 2
        or a11.get("numeric_rows_seen") is not False
        or a11.get("member_names_exported") is not False
    ):
        raise SystemExit("A68 A11 custody/container evidence drift")

    archive = Path(archive_contract["path"])
    if not archive.is_file() or archive.stat().st_size != archive_contract["size_bytes"]:
        raise SystemExit("A68 RWTH archive path/size drift")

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
                "archive_identity": {
                    "path": archive_contract["path"],
                    "size_bytes": archive_contract["size_bytes"],
                    "sha256": archive_contract["sha256"],
                },
                "runtime": runtime,
            }
        )
    ).hexdigest()
    lock = {
        "schema_version": 1,
        "lock_type": "A68_RWTH_MEMBER_SCHEMA_INVENTORY_IMPLEMENTATION_LOCK",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": sha256(protocol_path),
        "implementation_bundle_sha256": bundle,
        "bindings": bindings,
        "archive_identity": {
            "path": archive_contract["path"],
            "size_bytes": archive_contract["size_bytes"],
            "sha256": archive_contract["sha256"],
            "archive_payload_hash_reverified_only_after_RUN_STARTED": True,
        },
        "runtime": runtime,
        "written_at_local": datetime.now().astimezone().isoformat(),
        "execution_boundary": {
            "A67_model_sealed_before_RWTH_member_access": True,
            "RWTH_member_names_or_payload_access_during_freeze": False,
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
        raise SystemExit(f"refusing to overwrite A68 lock: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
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
