from __future__ import annotations

import argparse
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from lifetwin.experiments import a74_attribution_ablation as a74


EXPECTED_PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A74_ATTRIBUTION_ABLATION_20260828"
EXPECTED_RUN_ID = "A74_ATTRIBUTION_ABLATION_A1_20260828"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _verify_lock(root: Path, receipt_path: Path) -> dict[str, Any]:
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt.get("protocol_id") != EXPECTED_PROTOCOL_ID or receipt.get("run_id") != EXPECTED_RUN_ID:
        raise a74.A74ContractError("implementation lock identity mismatch")
    for record in receipt.get("files", []):
        path = root / record["path"]
        if not path.is_file() or a74.sha256_file(path) != record["sha256"]:
            raise a74.A74ContractError(f"implementation lock drift: {path}")
    return receipt


def _report(result: dict[str, Any]) -> str:
    conclusion = result["holdout_value_add"]
    lines = [
        "# A74 same-pair attribution and ablation",
        "",
        "**Role:** post-A72R2, result-seen attribution; no refit, no new holdout, no Tongji reopening.",
        "",
        f"**Machine conclusion:** `{conclusion['machine_readable_conclusion']}`.",
        "",
        "The A67 primary score is the pooled-logistic score. Therefore primary versus pooled logistic has exactly zero scoring difference on every same-pair comparison; only the acceptance/rejection rule distinguishes the deployed primary procedure from an unselective pooled score.",
        "",
        "## Fixed margin 0.10: source-stratified same-pair results",
        "",
        "Margin 0.10 was selected after development results were seen. It is retained for lineage and is not described as prospective.",
        "",
        "| Dataset / source | Accepted / identifiable | Primary acc | Direct acc | Δ acc | Primary AUC | Direct AUC | Δ AUC | RF acc | RF AUC |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in result["same_pair_source_records"]:
        primary = row["models"]["primary"]
        direct = row["models"]["direct_pos5"]
        forest = row["models"]["random_forest"]
        direct_delta = row["primary_paired_comparisons"]["direct_pos5"]
        lines.append(
            f"| {row['dataset']} / {row['source_family_id']} | {row['accepted_pair_count']} / {row['identifiable_pair_count']} | "
            f"{_fmt(primary['accuracy'])} | {_fmt(direct['accuracy'])} | {_fmt(direct_delta['primary_minus_comparator_accuracy'])} | "
            f"{_fmt(primary['auc'])} | {_fmt(direct['auc'])} | {_fmt(direct_delta['primary_minus_comparator_auc'])} | "
            f"{_fmt(forest['accuracy'])} | {_fmt(forest['auc'])} |"
        )
    lines.extend(
        [
            "",
            "## RWTH multi-margin sensitivity",
            "",
            "All models below use exactly the same truth-identifiable pairs accepted by the primary margin at that row.",
            "",
            "| Margin | Accepted / identifiable | Coverage | Primary acc | Direct acc | Δ acc | Primary AUC | Direct AUC | Δ AUC |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    rwth_margin = [
        row for row in result["margin_sensitivity_records"] if row["dataset"] == "RWTH_holdout"
    ]
    for row in rwth_margin:
        primary = row["models"]["primary"]
        direct = row["models"]["direct_pos5"]
        delta = row["primary_paired_comparisons"]["direct_pos5"]
        lines.append(
            f"| {row['margin']:.2f} | {row['accepted_pair_count']} / {row['identifiable_pair_count']} | "
            f"{row['coverage_of_identifiable_pairs']:.4f} | {_fmt(primary['accuracy'])} | {_fmt(direct['accuracy'])} | "
            f"{_fmt(delta['primary_minus_comparator_accuracy'])} | {_fmt(primary['auc'])} | {_fmt(direct['auc'])} | "
            f"{_fmt(delta['primary_minus_comparator_auc'])} |"
        )
    conditional = conclusion[
        "predeclared_conditional_strata_meeting_both_accuracy_and_auc_rule"
    ]
    lines.extend(
        [
            "",
            "## Pair-difficulty finding",
            "",
            f"Predeclared RWTH strata with at least 25 pairs and simultaneous primary accuracy and AUC gains over direct_pos5: {len(conditional)}.",
        ]
    )
    for row in conditional:
        lines.append(
            f"- `{row['stratum_kind']}={row['stratum_value']}`: n={row['pair_count']}, "
            f"Δaccuracy={row['accuracy_delta']:.6f}, ΔAUC={row['auc_delta']:.6f}."
        )
    if not conditional:
        lines.append("- None under the frozen rule.")
    tongji = result["tongji_failure_attribution"]
    lines.extend(
        [
            "",
            "## Tongji failure attribution without reopening Tongji",
            "",
        ]
    )
    for item in tongji["hypotheses"]:
        lines.append(f"- **{item['hypothesis']} — {item['assessment']}.** {item['reason']}")
    lines.extend(
        [
            "",
            "## Evidence boundary",
            "",
            "This analysis adds no new training, no new holdout, no new truth access and no scientific-evidence increment. It is a result-seen attribution of frozen rows. Every margin and stratum defined by the A74 protocol is retained, including null or unfavorable results.",
            "",
        ]
    )
    return "\n".join(lines)


def _fmt(value: float | None) -> str:
    return "NA" if value is None else f"{value:.6f}"


def _manifest(staging: Path, names: list[str]) -> dict[str, Any]:
    return {
        "schema_version": "lifetwin.a74.payload_manifest.v1",
        "run_id": EXPECTED_RUN_ID,
        "files": [
            {
                "path": name,
                "size_bytes": (staging / name).stat().st_size,
                "sha256": a74.sha256_file(staging / name),
            }
            for name in sorted(names)
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--protocol",
        type=Path,
        default=Path(
            "research/early_cycle_shift/q1_protocol_v2/"
            "PROTOCOL_V2_1_AMENDMENT_A74_ATTRIBUTION_ABLATION_20260828.json"
        ),
    )
    parser.add_argument(
        "--lock-receipt",
        type=Path,
        default=Path(
            "research/early_cycle_shift/q1_protocol_v2/"
            "A74_ATTRIBUTION_ABLATION_IMPLEMENTATION_LOCK_RECEIPT_20260828.json"
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1"),
    )
    args = parser.parse_args()
    root = args.root.resolve()
    protocol_path = args.protocol if args.protocol.is_absolute() else root / args.protocol
    receipt_path = args.lock_receipt if args.lock_receipt.is_absolute() else root / args.lock_receipt
    output = args.output if args.output.is_absolute() else root / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite A74 output: {output}")
    siblings = list(output.parent.glob(output.name + ".inprogress-*"))
    if siblings:
        raise FileExistsError(f"existing A74 in-progress reservation: {siblings}")
    _verify_lock(root, receipt_path)
    protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    if protocol.get("protocol_id") != EXPECTED_PROTOCOL_ID or protocol.get("run_id") != EXPECTED_RUN_ID:
        raise a74.A74ContractError("protocol identity mismatch")
    staging = output.parent / f"{output.name}.inprogress-{os.getpid()}"
    staging.mkdir(parents=True, exist_ok=False)
    started = {
        "schema_version": "lifetwin.a74.run_started.v1",
        "protocol_id": EXPECTED_PROTOCOL_ID,
        "run_id": EXPECTED_RUN_ID,
        "started_at_utc": _utc_now(),
        "pid": os.getpid(),
        "implementation_lock_sha256": a74.sha256_file(receipt_path),
        "protocol_sha256": a74.sha256_file(protocol_path),
        "new_truth_or_raw_payload_access": False,
    }
    _write_json(staging / "RUN_STARTED.json", started)
    try:
        result = a74.run_analysis(protocol_path, root)
        payloads = {
            "attribution_ablation.json": json.dumps(
                result, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False
            )
            + "\n",
            "same_pair_metrics.jsonl": a74.jsonl_text(result["same_pair_source_records"]),
            "margin_sensitivity.jsonl": a74.jsonl_text(result["margin_sensitivity_records"]),
            "pair_difficulty_metrics.jsonl": a74.jsonl_text(result["pair_difficulty_records"]),
            "tongji_failure_attribution.json": json.dumps(
                result["tongji_failure_attribution"],
                indent=2,
                sort_keys=True,
                ensure_ascii=False,
                allow_nan=False,
            )
            + "\n",
            "attribution_ablation_report.md": _report(result) + "\n",
        }
        for name, text in payloads.items():
            (staging / name).write_text(text, encoding="utf-8")
        names = ["RUN_STARTED.json", *payloads]
        manifest = _manifest(staging, names)
        _write_json(staging / "PAYLOAD_MANIFEST.json", manifest)
        complete = {
            "schema_version": "lifetwin.a74.complete.v1",
            "protocol_id": EXPECTED_PROTOCOL_ID,
            "run_id": EXPECTED_RUN_ID,
            "completed_at_utc": _utc_now(),
            "terminal_status": "completed_post_result_attribution",
            "payload_manifest_sha256": a74.sha256_file(staging / "PAYLOAD_MANIFEST.json"),
            "implementation_lock_sha256": a74.sha256_file(receipt_path),
            "machine_readable_conclusion": result["holdout_value_add"][
                "machine_readable_conclusion"
            ],
            "scientific_evidence_increment": 0,
        }
        _write_json(staging / "COMPLETE.json", complete)
        staging.replace(output)
    except Exception:
        failure = staging.with_name(staging.name + ".failed")
        if failure.exists():
            shutil.rmtree(failure)
        staging.replace(failure)
        raise
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
