"""Read-only semantic and payload validator for the A51R5 addendum."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class A51PayloadValidationError(ValueError):
    """Raised when a frozen A51R5 payload is inconsistent or unbound."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _display_source(source: str) -> str:
    return {
        "MATR_A123_FASTCHARGE": "MATR",
        "UCONN_ISU_ILCC_AGING": "ISU",
        "MICHIGAN_BATTERY_LAB_NMC": "Michigan",
    }.get(source, source)


def validate_payload(output_dir: Path) -> dict[str, Any]:
    manifest = json.loads((output_dir / "PAYLOAD_MANIFEST.json").read_text(encoding="utf-8"))
    aggregate_path = output_dir / "aggregate_oof_uncertainty.json"
    aggregate = json.loads(aggregate_path.read_text(encoding="utf-8"))
    complete = json.loads((output_dir / "COMPLETE.json").read_text(encoding="utf-8"))
    started = json.loads((output_dir / "RUN_STARTED.json").read_text(encoding="utf-8"))
    if complete["run_id"] != aggregate["run_id"] or started["run_id"] != aggregate["run_id"]:
        raise A51PayloadValidationError("run_id mismatch among payload markers")
    if complete["payload_manifest"]["sha256"] != sha256_file(output_dir / "PAYLOAD_MANIFEST.json"):
        raise A51PayloadValidationError("COMPLETE does not bind PAYLOAD_MANIFEST")
    for entry in manifest["files"]:
        path = output_dir / entry["path"]
        if not path.is_file() or sha256_file(path) != entry["sha256"]:
            raise A51PayloadValidationError(f"payload hash mismatch: {entry['path']}")

    report = (output_dir / "source_within_oof_uncertainty_report.md").read_text(encoding="utf-8")
    display = {
        "MATR_A123_FASTCHARGE": "MATR",
        "UCONN_ISU_ILCC_AGING": "ISU",
        "MICHIGAN_BATTERY_LAB_NMC": "Michigan",
    }
    for source, source_data in aggregate["sources"].items():
        for model, result in source_data["models"].items():
            label = f"{display[source]} / {model}"
            if result["status"] != "complete":
                if f"| {label} | 0 | NA (" not in report:
                    raise A51PayloadValidationError(f"missing NA row: {label}")
                continue
            metrics = result["metrics"]
            ci = result["bootstrap"]["delta_nll_ci_95"]
            expected = (
                f"| {label} | {result['n_oof_rows']} | {metrics['model_nll']:.10f} | "
                f"{metrics['baseline_nll']:.10f} | {metrics['delta_nll']:.10f} "
                f"[{ci[0]:.10f}, {ci[1]:.10f}] | "
                f"{metrics['model_better_fraction']:.10f} |"
            )
            if expected not in report:
                raise A51PayloadValidationError(f"JSON/Markdown mismatch: {label}")

    if any(aggregate.get(key) != 0 for key in (
        "scientific_evidence_increment",
        "source_gate_increment",
        "comparable_family_increment",
        "model_ready_increment",
    )):
        raise A51PayloadValidationError("A51R5 unexpectedly changes scientific counts")
    if aggregate.get("cross_source_ranking_performed") is not False:
        raise A51PayloadValidationError("cross-source ranking must remain false")
    return {
        "validation_status": "passed",
        "run_id": aggregate["run_id"],
        "json_markdown_semantics": "passed",
        "payload_hashes": "passed",
        "scientific_increment": 0,
        "cross_source_ranking_performed": False,
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(validate_payload(args.output_dir), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
