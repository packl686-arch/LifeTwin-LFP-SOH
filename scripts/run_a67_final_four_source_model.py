"""Train and seal the A67 final development model before any RWTH access."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import joblib

from lifetwin.experiments.a65_four_source_pairwise_ood_lodo import (
    load_farasis_common_rows,
    load_p100_common_rows,
)
from lifetwin.experiments.a67_final_four_source_model import train_final_models
from lifetwin.experiments.run_reservation import (
    finalize_run,
    reserve_run,
    verify_finalized_run,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A67_FINAL_FOUR_SOURCE_MODEL_20260828.json"
)
LOCK_REL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "A67_FINAL_FOUR_SOURCE_MODEL_IMPLEMENTATION_LOCK_20260828.json"
)
RUN_ID = "A67_FINAL_FOUR_SOURCE_MODEL_A1_20260828"
RUN_BASENAME = "a67_final_four_source_model_a1"
FARASIS_SOURCE = "FARASIS_COMMERCIAL_NMC"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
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


def _write_text(path: Path, text: str) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text.rstrip() + "\n")
        stream.flush()
        os.fsync(stream.fileno())


def _validate(root: Path, protocol: dict[str, Any], lock: dict[str, Any]) -> None:
    expected = "LIFETWIN_Q1_V2_1_A67_FINAL_FOUR_SOURCE_MODEL_20260828"
    if protocol.get("protocol_id") != expected or lock.get("protocol_id") != expected:
        raise RuntimeError("A67 protocol/lock identity drift")
    if protocol.get("status") != "post_a66_positive_development_gate_final_model_preexecution_pre_RWTH_member_access":
        raise RuntimeError("A67 protocol status drift")
    scope = protocol.get("scientific_scope", {})
    if scope.get("development_training_authorized") is not True:
        raise RuntimeError("A67 development training is not authorized")
    if any(
        scope.get(key) is not False
        for key in (
            "rwth_member_listing_authorized",
            "rwth_payload_or_numeric_access_authorized",
            "rwth_qualification_authorized",
            "rwth_truth_access_authorized",
            "rwth_scoring_authorized",
        )
    ):
        raise RuntimeError("A67 RWTH firewall drift")
    if lock.get("protocol_sha256") != _sha256(root / PROTOCOL_REL):
        raise RuntimeError("A67 protocol hash drift")
    for role, item in lock.get("bindings", {}).items():
        path = root / item["path"]
        if not path.is_file() or _sha256(path) != item["sha256"]:
            raise RuntimeError(f"A67 implementation binding drift: {role}")


def _verify_inputs(root: Path, exact: dict[str, Any]) -> None:
    if len(exact) != 4:
        raise RuntimeError("A67 requires four exact development inputs")
    for source, item in exact.items():
        if source == FARASIS_SOURCE:
            path = Path(item["archive_path"])
            if (
                not path.is_file()
                or path.stat().st_size != item["archive_size_bytes"]
                or _sha256(path) != item["archive_sha256"]
            ):
                raise RuntimeError("A67 Farasis archive drift")
            continue
        for path_key, hash_key in (
            ("prefix_path", "prefix_sha256"),
            ("endpoint_path", "endpoint_sha256"),
        ):
            path = root / item[path_key]
            if not path.is_file() or _sha256(path) != item[hash_key]:
                raise RuntimeError(f"A67 exact input drift: {source}/{path_key}")


def _report(commitment: dict[str, Any]) -> str:
    model = commitment["logistic_model"]
    lines = [
        "# A67 final four-source model commitment",
        "",
        "> The model was trained and sealed before any RWTH member listing, payload access, prefix extraction, qualification, or truth access.",
        "",
        f"- Primary model digest: `{model['model_digest']}`",
        f"- Random-forest bundle SHA-256: `{commitment['random_forest_joblib_sha256']}`",
        f"- C: {model['C']}",
        f"- Acceptance margin: {model['acceptance_margin']}",
        f"- Development families: {', '.join(model['training_source_families'])}",
        f"- Total identifiable training pairs: {model['training_pair_count_total']}",
        "",
        "This artifact is a prediction-model commitment, not holdout evidence. Tongji was not reused and RWTH remained byte-custody-only throughout this run.",
    ]
    return "\n".join(lines)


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
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a67_stdout.log",
    )
    parser.add_argument(
        "--stderr-path",
        type=Path,
        default=ROOT / "research/early_cycle_shift/q1_v2_outputs/a67_stderr.log",
    )
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    protocol = json.loads((root / PROTOCOL_REL).read_text(encoding="utf-8"))
    lock = json.loads((root / LOCK_REL).read_text(encoding="utf-8"))
    _validate(root, protocol, lock)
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
        exact = protocol["exact_development_inputs"]
        _verify_inputs(root, exact)
        rows_by_source = {}
        qc_by_source = {}
        for source, item in exact.items():
            if source == FARASIS_SOURCE:
                rows, qc = load_farasis_common_rows(Path(item["archive_path"]))
            else:
                rows, qc = load_p100_common_rows(
                    root / item["prefix_path"], root / item["endpoint_path"], source
                )
            rows_by_source[source] = rows
            qc_by_source[source] = qc
        summary, random_forest, scaler = train_final_models(rows_by_source)
        joblib_path = reservation.inprogress_directory / "final_random_forest_bundle.joblib"
        joblib.dump(
            {
                "model": random_forest,
                "scaler_mean": tuple(scaler.mean),
                "scaler_scale": tuple(scaler.scale),
                "feature_names": summary["logistic_model"]["feature_names"],
                "model_id": summary["random_forest_model"]["model_id"],
            },
            joblib_path,
            compress=3,
        )
        summary["random_forest_joblib_path"] = joblib_path.name
        summary["random_forest_joblib_sha256"] = _sha256(joblib_path)
        commitment = {
            "schema_version": "lifetwin.a67.final_four_source_model.commitment.v1",
            "protocol_id": protocol["protocol_id"],
            "run_id": RUN_ID,
            "computation_status": "completed_final_development_model_sealed_pre_RWTH_access",
            **summary,
            "source_qc": qc_by_source,
            "development_training_performed": True,
            "tongji_any_access": False,
            "rwth_member_listing_access": False,
            "rwth_payload_or_numeric_access": False,
            "rwth_qualification_or_truth_access": False,
            "scientific_evidence_increment": 0,
            "current_pointer_unchanged": "A44R2",
        }
        _write_json(reservation.inprogress_directory / "final_model_commitment.json", commitment)
        _write_text(reservation.inprogress_directory / "final_model_commitment.md", _report(commitment))
        terminal = finalize_run(
            reservation,
            status="COMPLETE",
            details={
                "computation_status": commitment["computation_status"],
                "model_digest": commitment["logistic_model"]["model_digest"],
                "rwth_any_access": False,
                "tongji_any_access": False,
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
                    "rwth_any_access": False,
                    "tongji_any_access": False,
                    "scientific_evidence_increment": 0,
                },
            )
            finalize_run(
                reservation,
                status="FAILED",
                details={
                    "computation_status": "failed_closed",
                    "rwth_any_access": False,
                    "tongji_any_access": False,
                    "scientific_evidence_increment": 0,
                    "current_state_unchanged": True,
                },
            )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
