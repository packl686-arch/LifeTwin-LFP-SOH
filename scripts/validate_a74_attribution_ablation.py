from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from lifetwin.experiments import a74_attribution_ablation as a74


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise a74.A74ContractError(f"expected object: {path}")
    return value


def _assert_manifest(output: Path) -> None:
    manifest_path = output / "PAYLOAD_MANIFEST.json"
    complete_path = output / "COMPLETE.json"
    manifest = _load(manifest_path)
    complete = _load(complete_path)
    if complete.get("payload_manifest_sha256") != a74.sha256_file(manifest_path):
        raise a74.A74ContractError("COMPLETE does not bind PAYLOAD_MANIFEST")
    expected_names = {
        "RUN_STARTED.json",
        "attribution_ablation.json",
        "same_pair_metrics.jsonl",
        "margin_sensitivity.jsonl",
        "pair_difficulty_metrics.jsonl",
        "tongji_failure_attribution.json",
        "attribution_ablation_report.md",
    }
    records = {item["path"]: item for item in manifest.get("files", [])}
    if set(records) != expected_names:
        raise a74.A74ContractError("A74 payload manifest file set changed")
    for name, record in records.items():
        path = output / name
        if not path.is_file() or path.stat().st_size != record["size_bytes"]:
            raise a74.A74ContractError(f"A74 payload size mismatch: {name}")
        if a74.sha256_file(path) != record["sha256"]:
            raise a74.A74ContractError(f"A74 payload hash mismatch: {name}")


def _assert_jsonl(path: Path, expected: list[dict[str, Any]]) -> None:
    actual = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    if actual != expected:
        raise a74.A74ContractError(f"A74 JSONL semantic mismatch: {path.name}")
    forbidden = {"first_cell", "second_cell", "anonymous_cell_key"}
    if any(forbidden.intersection(row) for row in actual):
        raise a74.A74ContractError(f"individual identities leaked in {path.name}")


def validate(root: Path, protocol: Path, output: Path) -> dict[str, Any]:
    _assert_manifest(output)
    recomputed = a74.run_analysis(protocol, root)
    stored = _load(output / "attribution_ablation.json")
    if stored != recomputed:
        raise a74.A74ContractError("stored A74 aggregate differs from clean recomputation")
    _assert_jsonl(output / "same_pair_metrics.jsonl", recomputed["same_pair_source_records"])
    _assert_jsonl(
        output / "margin_sensitivity.jsonl", recomputed["margin_sensitivity_records"]
    )
    _assert_jsonl(
        output / "pair_difficulty_metrics.jsonl", recomputed["pair_difficulty_records"]
    )
    if _load(output / "tongji_failure_attribution.json") != recomputed[
        "tongji_failure_attribution"
    ]:
        raise a74.A74ContractError("Tongji attribution payload mismatch")
    report = (output / "attribution_ablation_report.md").read_text(encoding="utf-8")
    conclusion = recomputed["holdout_value_add"]["machine_readable_conclusion"]
    required_text = [
        conclusion,
        "no refit, no new holdout, no Tongji reopening",
        "primary versus pooled logistic has exactly zero scoring difference",
        "Margin 0.10 was selected after development results were seen",
        "RWTH_NMC",
        "FARASIS_COMMERCIAL_NMC",
        "MATR_A123_FASTCHARGE",
        "MICHIGAN_BATTERY_LAB_NMC",
        "UCONN_ISU_ILCC_AGING",
    ]
    missing = [text for text in required_text if text not in report]
    if missing:
        raise a74.A74ContractError(f"A74 report is missing required interpretation: {missing}")
    fixed = next(
        row
        for row in recomputed["same_pair_source_records"]
        if row["dataset"] == "RWTH_holdout"
    )
    primary = fixed["models"]["primary"]
    direct = fixed["models"]["direct_pos5"]
    return {
        "schema_version": "lifetwin.a74.attribution_ablation.semantic_audit.v1",
        "validation_status": "passed",
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "protocol_id": recomputed["protocol_id"],
        "run_id": recomputed["run_id"],
        "output_complete_sha256": a74.sha256_file(output / "COMPLETE.json"),
        "output_manifest_sha256": a74.sha256_file(output / "PAYLOAD_MANIFEST.json"),
        "validator_sha256": a74.sha256_file(Path(__file__).resolve()),
        "checks": {
            "payload_hashes": "passed",
            "clean_recomputation_exact_match": "passed",
            "same_pair_JSONL_exact_match": "passed",
            "no_individual_identity_export": "passed",
            "report_semantics": "passed",
        },
        "machine_readable_conclusion": recomputed["holdout_value_add"][
            "machine_readable_conclusion"
        ],
        "RWTH_fixed_margin_same_pair_count": fixed["accepted_pair_count"],
        "RWTH_primary_minus_direct_accuracy": primary["accuracy"] - direct["accuracy"],
        "RWTH_primary_minus_direct_auc": primary["auc"] - direct["auc"],
        "scientific_evidence_increment": 0,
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
        "--output-dir",
        type=Path,
        default=Path("research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1"),
    )
    parser.add_argument(
        "--audit-output",
        type=Path,
        default=Path(
            "research/early_cycle_shift/reproducibility/"
            "A74_ATTRIBUTION_ABLATION_SEMANTIC_VALIDATION_20260828.json"
        ),
    )
    args = parser.parse_args()
    root = args.root.resolve()
    protocol = args.protocol if args.protocol.is_absolute() else root / args.protocol
    output = args.output_dir if args.output_dir.is_absolute() else root / args.output_dir
    audit_output = (
        args.audit_output if args.audit_output.is_absolute() else root / args.audit_output
    )
    if audit_output.exists():
        raise FileExistsError(f"refusing to overwrite A74 semantic audit: {audit_output}")
    result = validate(root, protocol, output)
    audit_output.parent.mkdir(parents=True, exist_ok=True)
    audit_output.write_text(
        json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

