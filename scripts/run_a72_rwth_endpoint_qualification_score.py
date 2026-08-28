"""Score the sealed RWTH prefix predictions against later RPT observations."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from lifetwin.experiments.a72_rwth_endpoint_qualification_score import (
    PROTOCOL_ID,
    RUN_BASENAME,
    RUN_ID,
    build_endpoint_ledger,
    score_committed_pairs,
)
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A72_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/A72_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_IMPLEMENTATION_LOCK_20260828.json"
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path: Path, value: object) -> None:
    payload = (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        + "\n"
    ).encode()
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def write_jsonl(path: Path, values: list[dict[str, Any]]) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        for value in values:
            stream.write(
                json.dumps(
                    value,
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                    allow_nan=False,
                )
                + "\n"
            )
        stream.flush()
        os.fsync(stream.fileno())


def validate(
    root: Path, protocol: dict[str, Any], lock: dict[str, Any]
) -> tuple[Path, Path, Path, Path, Path]:
    if (
        protocol.get("protocol_id") != PROTOCOL_ID
        or lock.get("protocol_id") != PROTOCOL_ID
    ):
        raise RuntimeError("A72 protocol/lock identity drift")
    scope = protocol.get("execution_scope", {})
    for key in (
        "execution_authorized",
        "endpoint_or_truth_access_authorized",
        "qualification_counts_authorized",
        "holdout_scoring_authorized",
    ):
        if scope.get(key) is not True:
            raise RuntimeError(f"A72 execution scope drift: {key}")
    if (
        scope.get("model_reselection_authorized") is not False
        or scope.get("development_training_authorized") is not False
        or scope.get("Tongji_access_authorized") is not False
    ):
        raise RuntimeError("A72 model/truth firewall drift")
    if lock.get("protocol_sha256") != sha256(root / PROTOCOL_REL):
        raise RuntimeError("A72 protocol hash drift")
    for role, item in lock.get("bindings", {}).items():
        path = root / item["path"]
        if not path.is_file() or sha256(path) != item["sha256"]:
            raise RuntimeError(f"A72 binding drift: {role}")
    archive = Path(protocol["archive_binding"]["path"])
    if (
        not archive.is_file()
        or archive.stat().st_size != protocol["archive_binding"]["size_bytes"]
    ):
        raise RuntimeError("A72 archive path/size drift")
    parent = protocol["parent_prefix_commitment"]
    parent_dir = root / parent["directory"]
    for name, expected in (
        ("COMPLETE.json", parent["COMPLETE_sha256"]),
        ("PAYLOAD_MANIFEST.json", parent["PAYLOAD_MANIFEST_sha256"]),
        ("rwth_prediction_commitment.json", parent["result_sha256"]),
        (
            "rwth_pairwise_prediction_commitment.jsonl",
            parent["pairwise_predictions_sha256"],
        ),
    ):
        if sha256(parent_dir / name) != expected:
            raise RuntimeError(f"A71R3 parent hash drift: {name}")
    a70 = (
        root
        / "research/early_cycle_shift/q1_v2_outputs/a70_rwth_session_leaf_schema_a1/rwth_session_leaf_schema_inventory.json"
    )
    return (
        archive,
        a70,
        parent_dir / "prefix_access_receipt.jsonl",
        parent_dir / "rwth_pairwise_prediction_commitment.jsonl",
        parent_dir / "rwth_prediction_commitment.json",
    )


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, default=ROOT)
    parser.add_argument(
        "--output-root",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs",
    )
    parser.add_argument(
        "--stdout-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a72_stdout.log",
    )
    parser.add_argument(
        "--stderr-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a72_stderr.log",
    )
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = json.loads((root / PROTOCOL_REL).read_text(encoding="utf-8"))
    lock = json.loads((root / LOCK_REL).read_text(encoding="utf-8"))
    archive, a70_path, prefix_path, pair_path, parent_result_path = validate(
        root, protocol, lock
    )
    reservation = reserve_run(
        args.output_root.resolve(),
        basename=RUN_BASENAME,
        run_id=RUN_ID,
        implementation_sha256=lock["implementation_bundle_sha256"],
        protocol_sha256=lock["protocol_sha256"],
        stdout_path=args.stdout_path,
        stderr_path=args.stderr_path,
        cwd=root,
    )
    try:
        if sha256(archive) != protocol["archive_binding"]["sha256"]:
            raise RuntimeError("A72 archive SHA-256 drift")
        prefix_rows = read_jsonl(prefix_path)
        pair_rows = read_jsonl(pair_path)
        a70_result = json.loads(a70_path.read_text(encoding="utf-8"))
        endpoint_rows, access_rows, endpoint_summary = build_endpoint_ledger(
            archive,
            nested_member_name=protocol["archive_binding"]["nested_member_name"],
            a70_result=a70_result,
            prefix_access_rows=prefix_rows,
        )
        scored_rows, score_summary = score_committed_pairs(pair_rows, endpoint_rows)
        status_counts = endpoint_summary["status_counts"]
        at_risk = (
            status_counts.get("interval_event", 0)
            + status_counts.get("right_censored", 0)
            + status_counts.get("no_post_entry_followup", 0)
        )
        event_count = status_counts.get("interval_event", 0)
        qualification = {
            "minimum_total_cells": len(endpoint_rows)
            >= protocol["qualification_gates"]["minimum_total_cells"],
            "minimum_at_risk": at_risk
            >= protocol["qualification_gates"]["minimum_at_risk"],
            "minimum_interval_events": event_count
            >= protocol["qualification_gates"]["minimum_interval_events"],
            "minimum_accepted_primary_pairs": score_summary["accepted_pair_count"]
            >= protocol["qualification_gates"]["minimum_accepted_primary_pairs"],
            "minimum_identifiable_accepted_pairs": score_summary[
                "identifiable_pair_count"
            ]
            >= protocol["qualification_gates"]["minimum_identifiable_accepted_pairs"],
        }
        qualification_pass = all(qualification.values())
        primary = score_summary["metrics"]["primary"]
        score_gate = (
            qualification_pass
            and primary["accuracy"] is not None
            and primary["accuracy"]
            >= protocol["predeclared_score_descriptors"]["primary_accuracy_threshold"]
            and primary["auc"] is not None
            and primary["auc"]
            >= protocol["predeclared_score_descriptors"]["primary_auc_threshold"]
        )
        out = reservation.inprogress_directory
        endpoint_path = out / "rwth_endpoint_ledger.jsonl"
        access_out = out / "rwth_later_session_access_receipt.jsonl"
        pair_truth_path = out / "rwth_accepted_pair_truth_and_scores.jsonl"
        write_jsonl(endpoint_path, endpoint_rows)
        write_jsonl(access_out, access_rows)
        write_jsonl(pair_truth_path, scored_rows)
        aggregate = {
            "schema_version": "lifetwin.a72.rwth.endpoint_score.result.v1",
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "computation_status": "completed_prospective_process_sealed_holdout_score",
            "endpoint_summary": endpoint_summary,
            "qualification": {
                "stage": qualification,
                "passed": qualification_pass,
                "at_risk_count": at_risk,
                "interval_event_count": event_count,
                "right_censored_count": status_counts.get("right_censored", 0),
            },
            "score_summary": score_summary,
            "primary_score_gate": {
                "passed": score_gate,
                "accuracy_threshold": protocol["predeclared_score_descriptors"][
                    "primary_accuracy_threshold"
                ],
                "auc_threshold": protocol["predeclared_score_descriptors"][
                    "primary_auc_threshold"
                ],
            },
            "endpoint_ledger": {
                "path": endpoint_path.name,
                "sha256": sha256(endpoint_path),
                "row_count": len(endpoint_rows),
            },
            "later_access_receipt": {
                "path": access_out.name,
                "sha256": sha256(access_out),
                "row_count": len(access_rows),
            },
            "pair_truth_and_scores": {
                "path": pair_truth_path.name,
                "sha256": sha256(pair_truth_path),
                "row_count": len(scored_rows),
            },
            "model_reselection": False,
            "development_training": False,
            "tongji_accessed": False,
            "physical_cycle_coordinate_established": False,
            "rwth_external_validation": False,
            "scientific_evidence_increment": 1,
            "current_pointer_before_state_transaction": "A44R2",
        }
        write_json(
            out / "rwth_endpoint_qualification_and_holdout_score.json", aggregate
        )
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": aggregate["computation_status"],
                "qualification_passed": qualification_pass,
                "primary_score_gate_passed": score_gate,
                "at_risk_count": at_risk,
                "event_count": event_count,
                "right_censored_count": status_counts.get("right_censored", 0),
                "accepted_pair_count": score_summary["accepted_pair_count"],
                "identifiable_pair_count": score_summary["identifiable_pair_count"],
                "scientific_evidence_increment": 1,
                "current_state_requires_append_only_transaction": True,
            },
        )
        verify_finalized_run(terminal.parent)
        print(terminal)
        return 0
    except Exception as error:
        if not reservation.final_directory.exists():
            write_json(
                reservation.inprogress_directory / "failure_report.json",
                {
                    "schema_version": 1,
                    "run_id": RUN_ID,
                    "computation_status": "failed_closed",
                    "exception_type": type(error).__name__,
                    "exception_message": str(error),
                    "endpoint_or_truth_accessed": True,
                    "qualification_counts_computed": False,
                    "scientific_evidence_increment": 0,
                },
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed_closed",
                    "endpoint_or_truth_accessed": True,
                    "qualification_counts_computed": False,
                    "scientific_evidence_increment": 0,
                },
            )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
