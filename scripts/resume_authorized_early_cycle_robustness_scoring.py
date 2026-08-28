from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.experiments.early_cycle_authorized_run import (
    AUTHORIZED_RUN_SCHEMA_VERSION,
    _execution_receipt,
    _read_json_with_content_hash,
    _write_json_new,
    authorization_receipts,
    sha256_file,
)
from lifetwin.experiments.early_cycle_h1 import H1_OUTCOME_COLUMNS
from lifetwin.experiments.early_cycle_robustness_authorized import (
    evaluate_authorized_robustness_sensitivity,
)
from lifetwin.experiments.early_cycle_robustness_reporting import (
    ROBUSTNESS_PREDICTION_COLUMNS,
)


def _read_resume_record(path: Path) -> dict[str, object]:
    record = json.loads(path.read_text(encoding="utf-8"))
    payload = dict(record)
    declared = payload.pop("record_content_sha256", None)
    if canonical_json_sha256(payload) != declared:
        raise ValueError("robustness resume record content hash changed")
    if record.get("status") != "authorized_scoring_only_from_frozen_predictions":
        raise ValueError("robustness resume record is not authorized")
    return record


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Resume only the outcome join and descriptive scoring of an already "
            "frozen authorized robustness prediction table."
        )
    )
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--train-authorization", type=Path, required=True)
    parser.add_argument("--development-release-plan", type=Path, required=True)
    parser.add_argument("--protocol-freeze-record", type=Path, required=True)
    parser.add_argument("--analysis-lock-v2", type=Path, required=True)
    parser.add_argument("--execution-lock", type=Path, required=True)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--resume-record", type=Path, required=True)
    args = parser.parse_args()

    root = args.workspace_root.resolve()
    record = _read_resume_record(args.resume_record)
    script_path = Path(__file__).resolve()
    if sha256_file(script_path) != record["resume_script_file_sha256"]:
        raise ValueError("robustness resume script hash changed")

    _, analysis_receipt = authorization_receipts(
        train_authorization=args.train_authorization,
        development_release_plan=args.development_release_plan,
        protocol_freeze_record=args.protocol_freeze_record,
        analysis_lock_v2=args.analysis_lock_v2,
        workspace_root=root,
    )
    execution_receipt = _execution_receipt(
        analysis_receipt,
        execution_lock=args.execution_lock,
        workspace_root=root,
    )

    output = args.output.resolve()
    truth_free = output / "truth_free"
    truth_manifest_path = truth_free / "robustness_truth_free_manifest.json"
    prediction_path = truth_free / "robustness_predictions.csv"
    expected_paths = {
        "truth_free_manifest_file_sha256": truth_manifest_path,
        "frozen_prediction_file_sha256": prediction_path,
        "execution_lock_file_sha256": args.execution_lock.resolve(),
        "authorized_run_code_file_sha256": (
            root / "src/lifetwin/experiments/early_cycle_authorized_run.py"
        ),
        "authorized_robustness_code_file_sha256": (
            root / "src/lifetwin/experiments/early_cycle_robustness_authorized.py"
        ),
    }
    for field, path in expected_paths.items():
        if not path.is_file() or sha256_file(path) != record[field]:
            raise ValueError(f"frozen resume artifact changed: {field}")

    truth_manifest = _read_json_with_content_hash(
        truth_manifest_path, "manifest_content_sha256"
    )
    if (
        truth_manifest["manifest_content_sha256"]
        != record["truth_free_manifest_content_sha256"]
        or truth_manifest["stage"]
        != "truth_free_fixed_pipeline_robustness_prediction_freeze"
    ):
        raise ValueError("truth-free robustness freeze no longer matches resume record")
    if (
        truth_manifest["authorization_receipt"]
        != record["truth_free_authorization_receipt"]
    ):
        raise ValueError("truth-free prediction execution receipt changed")
    if (output / "robustness_report.json").exists() or (
        output / "robustness_manifest.json"
    ).exists():
        raise FileExistsError("refusing to overwrite a persisted robustness result")

    predictions = pd.read_csv(
        prediction_path, float_precision="round_trip"
    ).loc[:, list(ROBUSTNESS_PREDICTION_COLUMNS)]
    if len(predictions) != int(record["frozen_prediction_row_count"]):
        raise ValueError("frozen robustness prediction row count changed")

    prepared_manifest = _read_json_with_content_hash(
        args.prepared / "prepare_manifest.json", "manifest_content_sha256"
    )
    outcomes_path = args.prepared / str(prepared_manifest["outcomes_file"])
    if (
        sha256_file(outcomes_path) != prepared_manifest["outcomes_file_sha256"]
        or sha256_file(outcomes_path) != record["outcomes_file_sha256"]
    ):
        raise ValueError("prepared outcome file hash changed")
    outcomes = pd.read_csv(
        outcomes_path, float_precision="round_trip"
    ).loc[:, list(H1_OUTCOME_COLUMNS)]

    report = evaluate_authorized_robustness_sensitivity(
        predictions,
        outcomes,
        prediction_receipt_by_prefix={
            int(key): value
            for key, value in truth_manifest["prediction_receipts"].items()
        },
        execution_scope="authorized_development_robustness",
        authorization_receipt=execution_receipt,
    )
    _write_json_new(output / "robustness_report.json", report)
    payload: dict[str, object] = {
        "schema_version": AUTHORIZED_RUN_SCHEMA_VERSION,
        "stage": "formal_authorized_week13_robustness",
        "authorization_receipt": execution_receipt,
        "truth_free_prediction_authorization_receipt": truth_manifest[
            "authorization_receipt"
        ],
        "resume_authorization_file_sha256": sha256_file(args.resume_record),
        "truth_free_manifest_content_sha256": truth_manifest[
            "manifest_content_sha256"
        ],
        "robustness_report_file_sha256": sha256_file(
            output / "robustness_report.json"
        ),
        "robustness_report_content_sha256": report["report_content_sha256"],
        "assertions": {
            "binary_robustness_success_claim_defined": False,
            "can_rescue_failed_h1_or_h2": False,
            "sealed_holdout_rows_received": False,
            "resumed_from_immutable_truth_free_predictions": True,
        },
    }
    manifest = {
        **payload,
        "manifest_content_sha256": canonical_json_sha256(payload),
    }
    _write_json_new(output / "robustness_manifest.json", manifest)
    print(
        json.dumps(
            {
                "status": "completed_from_frozen_truth_free_predictions",
                "manifest_content_sha256": manifest["manifest_content_sha256"],
                "report_content_sha256": report["report_content_sha256"],
                "sealed_holdout_opened": False,
            },
            ensure_ascii=False,
        ),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
