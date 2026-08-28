from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

from lifetwin.data.farasis_rpt_prefix_a58 import canonical_feature_record, load_farasis_rpt_model_rows
from lifetwin.experiments.a58_farasis_source_within_rpt_aft import run_source
from lifetwin.experiments.run_reservation import finalize_run, reserve_run


ROOT = Path(__file__).resolve().parents[1]
RUN_ID = "FARASIS_A58_SOURCE_WITHIN_RPT_AFT_A1_20260827"
RUN_BASENAME = "farasis_a58_source_within_rpt_aft_a1"
LOCK_PATH = ROOT / "research/early_cycle_shift/q1_protocol_v2/FARASIS_A58_SOURCE_WITHIN_RPT_AFT_IMPLEMENTATION_LOCK_20260827.json"


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write(path: Path, value: object) -> None:
    with path.open("xb") as stream:
        stream.write((json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
        stream.flush()
        os.fsync(stream.fileno())


def _write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("xb") as stream:
        for row in rows:
            stream.write((json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8"))
        stream.flush()
        os.fsync(stream.fileno())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--stdout-path", type=Path, required=True)
    parser.add_argument("--stderr-path", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    lock = json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    if lock.get("run_id") != RUN_ID or lock.get("status") != "locked_pre_source_within_numeric_model_access":
        raise RuntimeError("A58 lock identity/status drifted")
    for entry in lock["bound_files"]:
        path = Path(entry["path"])
        candidate = path if path.is_absolute() else root / path
        if candidate.stat().st_size != entry["size_bytes"] or _sha(candidate) != entry["sha256"]:
            raise RuntimeError(f"A58 binding drifted: {entry['key']}")
    reservation = reserve_run(
        args.output_root.resolve(), basename=RUN_BASENAME, run_id=RUN_ID,
        implementation_sha256=lock["implementation_bundle_sha256"],
        protocol_sha256=lock["protocol_sha256"], stdout_path=args.stdout_path,
        stderr_path=args.stderr_path, cwd=root,
    )
    try:
        archive = next(row for row in lock["bound_files"] if row["key"] == "archive")
        rows, terminal = load_farasis_rpt_model_rows(archive["path"])
        result = run_source(rows)
        result.update({
            "run_id": RUN_ID,
            "protocol_id": "LIFETWIN_Q1_V2_1_A58_FARASIS_SOURCE_WITHIN_RPT_AFT_20260827",
            "terminal_flow": terminal,
            "current_scientific_increments": {"support_family": 0, "analysis_eligible_comparable_family": 0, "model_ready_family": 0, "interval_holdout_family": 0},
            "training_authorized": False,
            "tongji_accessed": False,
            "scientific_evidence_increment": 0,
            "input_archive_sha256": archive["sha256"],
        })
        _write(reservation.inprogress_directory / "aggregate_source_within_rpt_aft.json", {key: value for key, value in result.items() if key != "oof_rows"})
        _write_jsonl(reservation.inprogress_directory / "paired_oof_rows.jsonl", result["oof_rows"])
        _write_jsonl(reservation.inprogress_directory / "feature_matrix_records.jsonl", [canonical_feature_record(row) for row in rows])
        report = [
            "# A58 Farasis source-within grouped-RPT AFT diagnostic",
            "",
            "Post-result exploratory source-within diagnostic only; not pooled, LODO, holdout, external validation, current model-ready evidence, or physical-cycle L80.",
            "",
            f"- Flow: `{terminal}`; at-risk model rows: `{len(rows)}`.",
            f"- Interval log-normal AFT NLL: `{result['model_nll']:.8f}`; intercept-only NLL: `{result['baseline_nll']:.8f}`; paired delta: `{result['delta_nll_model_minus_baseline']:.8f}`.",
            f"- Model-better fraction is conditional on paired frozen OOF rows: `{result['model_better_fraction']:.8f}`.",
            "- Coordinate is remaining grouped RPT ordinal after the fifth unique RPT, not p100, physical cycle, or EFC.",
            "- All current scientific increments remain zero; no holdout or Tongji value was accessed.",
        ]
        (reservation.inprogress_directory / "source_within_rpt_aft_report.md").open("xb").write(("\n".join(report) + "\n").encode("utf-8"))
        finalize_run(reservation, status="COMPLETE", details={"computation_status": "completed_post_result_source_within_exploratory_diagnostic", "current_analysis_eligible_comparable_increment": 0, "current_model_ready_increment": 0, "current_holdout_increment": 0, "training_authorized": False, "tongji_accessed": False, "scientific_evidence_increment": 0})
        return 0
    except Exception as error:
        if not reservation.final_directory.exists():
            _write(reservation.inprogress_directory / "failure_report.json", {"run_id": RUN_ID, "computation_status": "failed_closed", "exception_type": type(error).__name__, "exception_message_sha256": hashlib.sha256(str(error).encode()).hexdigest(), "scientific_evidence_increment": 0})
            finalize_run(reservation, status="FAILED", details={"computation_status": "failed_closed", "scientific_evidence_increment": 0})
        raise


if __name__ == "__main__":
    raise SystemExit(main())
