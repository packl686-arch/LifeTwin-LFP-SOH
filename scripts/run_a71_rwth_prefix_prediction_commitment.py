"""Extract the frozen RWTH first-five prefix and seal A67 predictions."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import joblib

from lifetwin.experiments.a71_rwth_prefix_prediction_commitment import (
    create_prediction_commitment,
    extract_prefix_cells,
)
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A71_RWTH_PREFIX_PREDICTION_COMMITMENT_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A71_RWTH_PREFIX_PREDICTION_COMMITMENT_IMPLEMENTATION_LOCK_20260828.json"
)
RUN_ID = "A71_RWTH_PREFIX_PREDICTION_COMMITMENT_A1_20260828"
RUN_BASENAME = "a71_rwth_prefix_prediction_commitment_a1"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    payload = (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        + "\n"
    ).encode("utf-8")
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _write_jsonl(path: Path, values: list[dict[str, Any]]) -> None:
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


def _write_text(path: Path, value: str) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(value.rstrip() + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def _validate(
    root: Path,
    protocol: dict[str, Any],
    lock: dict[str, Any],
) -> tuple[Path, Path, Path, Path]:
    expected = "LIFETWIN_Q1_V2_1_A71_RWTH_PREFIX_PREDICTION_COMMITMENT_20260828"
    if protocol.get("protocol_id") != expected or lock.get("protocol_id") != expected:
        raise RuntimeError("A71 protocol/lock identity drift")
    if (
        protocol.get("status")
        != "post_A70_schema_pre_first_RWTH_numeric_row_pre_endpoint_prequalification_preexecution"
    ):
        raise RuntimeError("A71 protocol status drift")
    scope = protocol.get("execution_scope", {})
    if (
        scope.get("execution_authorized") is not True
        or scope.get("only_selected_240_prefix_CSV_numeric_rows_authorized") is not True
        or scope.get("prediction_commitment_authorized") is not True
    ):
        raise RuntimeError("A71 prefix/prediction execution is not authorized")
    for forbidden in (
        "sixth_or_later_session_payload_access_authorized",
        "endpoint_or_lifetime_access_authorized",
        "qualification_counts_authorized",
        "holdout_truth_scoring_authorized",
        "Tongji_access_authorized",
    ):
        if scope.get(forbidden) is not False:
            raise RuntimeError(f"A71 firewall drift: {forbidden}")
    if lock.get("protocol_sha256") != _sha256(root / PROTOCOL_REL):
        raise RuntimeError("A71 protocol hash drift")
    for role, item in lock.get("bindings", {}).items():
        path = root / item["path"]
        if not path.is_file() or _sha256(path) != item["sha256"]:
            raise RuntimeError(f"A71 implementation/evidence binding drift: {role}")
    archive = Path(protocol["archive_binding"]["path"])
    if (
        not archive.is_file()
        or archive.stat().st_size != protocol["archive_binding"]["size_bytes"]
    ):
        raise RuntimeError("A71 archive path/size drift")
    model_dir = root / protocol["sealed_model"]["directory"]
    model_path = model_dir / "final_model_commitment.json"
    forest_path = model_dir / "final_random_forest_bundle.joblib"
    a70_path = root / protocol["A70_parent"]["directory"] / "rwth_session_leaf_schema_inventory.json"
    return archive, model_path, forest_path, a70_path


def _report(commitment: dict[str, Any], prefix_qc: dict[str, Any]) -> str:
    return "\n".join(
        [
            "# A71 RWTH prefix-only prediction commitment",
            "",
            "> The A67 four-development-family model was immutable before RWTH access. A71 opened only the exact five predeclared capacity-check sessions for each of 48 cells, generated predictions, and did not open any sixth/later session, endpoint, qualification count, or truth label.",
            "",
            f"- Target cells: {commitment['target_cell_count']}",
            f"- Selected prefix sessions opened: {prefix_qc['opened_session_count']}",
            f"- Committed unordered pairs: {commitment['all_unordered_pair_count']}",
            f"- Accepted pairs at primary margin 0.10: {commitment['accepted_pair_count']}",
            f"- Prefix-only coverage: {commitment['prefix_only_pair_coverage']:.6f}",
            f"- Family decision: **{commitment['source_family_decision']}**",
            f"- Feature matrix SHA-256: `{commitment['feature_matrix_sha256']}`",
            "",
            "This is a prospective prediction commitment, not a score. RWTH is an internal process-sealed holdout, not external, blinded, or independently validated. A separate custody scorer may open endpoints only if the family decision is `issue_selected_pairs`.",
        ]
    )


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
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a71_stdout.log",
    )
    parser.add_argument(
        "--stderr-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a71_stderr.log",
    )
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = json.loads((root / PROTOCOL_REL).read_text(encoding="utf-8"))
    lock = json.loads((root / LOCK_REL).read_text(encoding="utf-8"))
    archive, model_path, forest_path, a70_path = _validate(root, protocol, lock)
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
        actual_hash = _sha256(archive)
        if actual_hash != protocol["archive_binding"]["sha256"]:
            raise RuntimeError("A71 archive SHA-256 drift")
        model_commitment = json.loads(model_path.read_text(encoding="utf-8"))
        if (
            model_commitment.get("logistic_model", {}).get("model_digest")
            != protocol["sealed_model"]["logistic_model_digest"]
        ):
            raise RuntimeError("A71 A67 model digest drift")
        random_forest_bundle = joblib.load(forest_path)
        a70_result = json.loads(a70_path.read_text(encoding="utf-8"))
        prefix_cells, access_rows, prefix_qc = extract_prefix_cells(
            archive,
            nested_member_name=protocol["archive_binding"]["nested_member_name"],
            a70_result=a70_result,
        )
        summary, cell_rows, pair_rows = create_prediction_commitment(
            prefix_cells,
            model_commitment=model_commitment,
            random_forest_bundle=random_forest_bundle,
        )
        access_path = reservation.inprogress_directory / "prefix_access_receipt.jsonl"
        cell_path = reservation.inprogress_directory / "rwth_prefix_features_and_scores.jsonl"
        pair_path = reservation.inprogress_directory / "rwth_pairwise_prediction_commitment.jsonl"
        _write_jsonl(access_path, access_rows)
        _write_jsonl(cell_path, cell_rows)
        _write_jsonl(pair_path, pair_rows)
        commitment = {
            "schema_version": "lifetwin.a71.rwth_prefix_prediction_commitment.result.v1",
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "computation_status": "completed_prefix_only_prediction_commitment_pretruth",
            **summary,
            "archive_sha256": actual_hash,
            "A67_model": {
                "model_digest": protocol["sealed_model"]["logistic_model_digest"],
                "final_model_commitment_sha256": protocol["sealed_model"][
                    "final_model_commitment_sha256"
                ],
                "random_forest_joblib_sha256": protocol["sealed_model"][
                    "random_forest_joblib_sha256"
                ],
            },
            "prefix_qc": prefix_qc,
            "prefix_access_receipt": {
                "path": access_path.name,
                "sha256": _sha256(access_path),
                "row_count": len(access_rows),
            },
            "cell_features_and_scores": {
                "path": cell_path.name,
                "sha256": _sha256(cell_path),
                "row_count": len(cell_rows),
            },
            "pairwise_predictions": {
                "path": pair_path.name,
                "sha256": _sha256(pair_path),
                "row_count": len(pair_rows),
            },
            "model_or_threshold_reselection_after_prefix": False,
            "sixth_or_later_session_payload_opened": False,
            "endpoint_or_truth_accessed": False,
            "qualification_counts_computed": False,
            "scoring_performed": False,
            "scientific_evidence_increment_before_score": 0,
            "current_pointer_unchanged": "A44R2",
        }
        _write_json(
            reservation.inprogress_directory / "rwth_prediction_commitment.json",
            commitment,
        )
        _write_text(
            reservation.inprogress_directory / "rwth_prediction_commitment.md",
            _report(commitment, prefix_qc),
        )
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": commitment["computation_status"],
                "prediction_commitment_created": True,
                "prefix_only_family_decision": commitment["source_family_decision"],
                "truth_scoring_eligible": commitment["source_family_decision"]
                == "issue_selected_pairs",
                "opened_prefix_session_count": prefix_qc["opened_session_count"],
                "sixth_or_later_session_payload_opened": False,
                "endpoint_or_truth_accessed": False,
                "qualification_counts_computed": False,
                "scientific_evidence_increment": 0,
                "current_state_unchanged": True,
            },
        )
        verify_finalized_run(terminal.parent)
        print(terminal)
        return 0
    except Exception as error:
        if not reservation.final_directory.exists():
            _write_json(
                reservation.inprogress_directory / "failure_report.json",
                {
                    "schema_version": 1,
                    "run_id": RUN_ID,
                    "computation_status": "failed_closed",
                    "exception_type": type(error).__name__,
                    "exception_message": str(error),
                    "endpoint_or_truth_accessed": False,
                    "qualification_counts_computed": False,
                    "scientific_evidence_increment": 0,
                },
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed_closed",
                    "prediction_commitment_created": False,
                    "endpoint_or_truth_accessed": False,
                    "qualification_counts_computed": False,
                    "scientific_evidence_increment": 0,
                    "current_state_unchanged": True,
                },
            )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
