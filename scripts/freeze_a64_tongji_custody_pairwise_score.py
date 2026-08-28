"""Freeze A64 before any custody map or raw Tongji value access."""

from __future__ import annotations

from datetime import datetime
import hashlib
import json
from pathlib import Path

import run_a61_interval_pairwise_lodo as base


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A64_TONGJI_CUSTODY_PAIRWISE_SCORE_20260827.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A64_TONGJI_CUSTODY_PAIRWISE_SCORE_IMPLEMENTATION_LOCK_20260827.json"
)


def main() -> int:
    protocol_path = ROOT / PROTOCOL_REL
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    expected_id = "LIFETWIN_Q1_V2_1_A64_TONGJI_CUSTODY_PAIRWISE_SCORE_20260827"
    if protocol.get("protocol_id") != expected_id:
        raise SystemExit("A64 protocol identity changed")
    if protocol.get("status") != "one_time_process_sealed_truth_score_lock_preaccess":
        raise SystemExit("A64 protocol is not frozen preaccess")
    authorization = protocol.get("execution_authorization", {})
    if authorization.get("A64_execution_authorized_after_implementation_lock_and_RUN_STARTED") is not True:
        raise SystemExit("A64 execution is not authorized after lock and reservation")
    if authorization.get("truth_open_before_A64_RUN_STARTED") is not False:
        raise SystemExit("A64 truth firewall sequence changed")
    truth = protocol["frozen_truth_sources"]
    if truth.get("raw_archive_or_opaque_map_payload_read_during_protocol_freeze") is not False:
        raise SystemExit("A64 protocol falsely reports pre-freeze truth access")
    if LOCK_REL.exists():
        raise SystemExit("refusing to overwrite A64 implementation lock")

    implementation_paths = {
        "protocol": PROTOCOL_REL.as_posix(),
        "freeze_script": "scripts/freeze_a64_tongji_custody_pairwise_score.py",
        "runner": "scripts/run_a64_tongji_custody_pairwise_score.py",
        "module": "src/lifetwin/experiments/a64_tongji_custody_pairwise_score.py",
        "qualification_module": "src/lifetwin/data/tongji_qualification.py",
        "snapshot_verifier_module": "src/lifetwin/data/tongji_prefix_package.py",
        "run_reservation": "src/lifetwin/experiments/run_reservation.py",
        "runner_base": "scripts/run_a61_interval_pairwise_lodo.py",
        "test": "tests/test_a64_tongji_custody_pairwise_score.py",
        "environment_lock": "uv.lock",
    }
    bindings: dict[str, dict[str, str]] = {}
    for role, relative in implementation_paths.items():
        path = ROOT / relative
        if not path.is_file():
            raise SystemExit(f"missing A64 implementation binding: {relative}")
        bindings[role] = {"path": relative, "sha256": base._sha(path)}

    commitment = protocol["immutable_A63_commitment"]
    evidence_paths = {
        "A63_complete": (
            commitment["complete_path"],
            commitment["complete_sha256"],
        ),
        "A63_payload_manifest": (
            commitment["payload_manifest_path"],
            commitment["payload_manifest_sha256"],
        ),
        "A63_commitment_summary": (
            commitment["commitment_summary_path"],
            commitment["commitment_summary_sha256"],
        ),
        "A63_pair_commitment": (
            commitment["pair_commitment_path"],
            commitment["pair_commitment_sha256"],
        ),
        "snapshot_metadata": (
            truth["snapshot_path"],
            truth["snapshot_sha256"],
        ),
        "qualification_rule": (
            truth["qualification_rule_path"],
            truth["qualification_rule_sha256"],
        ),
        "prior_aggregate_qualification": (
            truth["prior_aggregate_qualification_path"],
            truth["prior_aggregate_qualification_sha256"],
        ),
        "custody_manifest": (
            truth["custody_manifest_path"],
            truth["custody_manifest_sha256"],
        ),
    }
    evidence_bindings: dict[str, dict[str, str]] = {}
    for role, (raw_path, expected_hash) in evidence_paths.items():
        path = Path(raw_path)
        if not path.is_absolute():
            path = ROOT / path
        if not path.is_file() or base._sha(path) != expected_hash:
            raise SystemExit(f"A64 evidence binding drift: {role}")
        evidence_bindings[role] = {
            "path": str(raw_path).replace("\\", "/"),
            "sha256": expected_hash,
        }

    summary = json.loads(
        (ROOT / commitment["commitment_summary_path"]).read_text(encoding="utf-8")
    )
    if summary.get("source_family_decision") != "issue_selected_pairs":
        raise SystemExit("A64 cannot freeze because A63 rejected the target family")
    if summary.get("tongji_truth_accessed") is not False or summary.get("scoring_performed") is not False:
        raise SystemExit("A63 commitment truth boundary changed")
    raw_root = Path(truth["raw_root"])
    map_path = Path(truth["custody_directory"]) / truth["opaque_map_filename"]
    if not raw_root.is_dir() or not map_path.is_file():
        raise SystemExit("A64 external raw/custody paths are absent")
    if Path(truth["restricted_truth_output_directory"]).exists():
        raise SystemExit("A64 restricted truth output already exists")

    external_expected = {
        "raw_root": truth["raw_root"],
        "raw_archive_expected_hashes_from_snapshot_only": True,
        "raw_archive_bytes_read_during_freeze": False,
        "opaque_map_path": map_path.as_posix(),
        "opaque_map_expected_sha256": truth["opaque_map_expected_sha256"],
        "opaque_map_bytes_read_during_freeze": False,
        "restricted_truth_output_directory": truth["restricted_truth_output_directory"],
        "restricted_truth_output_exists_during_freeze": False,
    }
    runtime = base._runtime()
    bundle_payload = {
        "bindings": bindings,
        "evidence_bindings": evidence_bindings,
        "external_expected": external_expected,
        "runtime": runtime,
    }
    bundle_sha256 = hashlib.sha256(base._canonical(bundle_payload)).hexdigest()
    lock = {
        "schema_version": 1,
        "lock_type": "A64_TONGJI_CUSTODY_PAIRWISE_SCORE_IMPLEMENTATION_LOCK",
        "protocol_id": protocol["protocol_id"],
        "protocol_sha256": base._sha(protocol_path),
        "implementation_bundle_sha256": bundle_sha256,
        **bundle_payload,
        "written_at_local": datetime.now().astimezone().isoformat(),
        "sequence": protocol["firewall_and_outputs"]["required_sequence"],
        "engineering_tests": {
            "command": ".venv/Scripts/python.exe -m pytest -q --basetemp .pytest_a64_20260827_a1 tests/test_a64_tongji_custody_pairwise_score.py",
            "result": "5 passed",
            "ruff_command": ".venv/Scripts/python.exe -m ruff check src/lifetwin/experiments/a64_tongji_custody_pairwise_score.py tests/test_a64_tongji_custody_pairwise_score.py scripts/run_a64_tongji_custody_pairwise_score.py scripts/freeze_a64_tongji_custody_pairwise_score.py",
            "tests_are_not_scientific_evidence": True,
        },
    }
    base._write_json(ROOT / LOCK_REL, lock)
    print(ROOT / LOCK_REL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
