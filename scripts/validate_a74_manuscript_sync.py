from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from lifetwin.experiments.a74_attribution_ablation import sha256_file


class ManuscriptSyncError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ManuscriptSyncError(f"expected JSON object: {path}")
    return value


def validate(result_path: Path, manuscript_path: Path) -> dict[str, Any]:
    result = _load(result_path)
    manuscript = manuscript_path.read_text(encoding="utf-8")
    conclusion = result["holdout_value_add"]["machine_readable_conclusion"]
    fixed = next(
        row
        for row in result["same_pair_source_records"]
        if row["dataset"] == "RWTH_holdout"
    )
    primary = fixed["models"]["primary"]
    direct = fixed["models"]["direct_pos5"]
    required = {
        "A74 identity": "A74",
        "machine conclusion": conclusion,
        "primary equals pooled": "primary score is the pooled-logistic score by construction",
        "post-result margin": "0.10 itself was selected after development results were seen",
        "same-pair count": str(fixed["accepted_pair_count"]),
        "primary accuracy": f"{primary['accuracy']:.4f}",
        "direct accuracy": f"{direct['accuracy']:.4f}",
        "primary AUC": f"{primary['auc']:.4f}",
        "direct AUC": f"{direct['auc']:.4f}",
        "primary log loss": f"{primary['log_loss']:.4f}",
        "direct log loss": f"{direct['log_loss']:.4f}",
        "primary Brier": f"{primary['brier_score']:.4f}",
        "direct Brier": f"{direct['brier_score']:.4f}",
        "Farasis": "Farasis",
        "MATR": "MATR",
        "Michigan": "Michigan",
        "ISU": "ISU",
        "Tongji chemistry boundary": "Chemistry mixture remains unresolved",
        "Tongji not reopened": "Tongji was not reopened",
        "no simultaneous stratum gain": (
            "No predeclared stratum with at least 25 pairs showed simultaneous primary accuracy and AUC gains"
        ),
    }
    missing = [name for name, text in required.items() if text not in manuscript]
    if missing:
        raise ManuscriptSyncError(f"A74 manuscript synchronization missing: {missing}")
    margin_rows = [
        row for row in result["margin_sensitivity_records"] if row["dataset"] == "RWTH_holdout"
    ]
    for row in margin_rows:
        expected = (
            f"| {row['margin']:.2f} | {row['accepted_pair_count']} | "
            f"{row['coverage_of_identifiable_pairs']:.4f} |"
        )
        if expected not in manuscript:
            raise ManuscriptSyncError(f"missing A74 margin table row: {expected}")
    forbidden = [
        "The evidence supports a positive, auditable source-shift ranking result",
        "early trajectory features improved ranking resolution",
        "general model superiority over direct position-5",
    ]
    found_forbidden = [text for text in forbidden if text in manuscript]
    if found_forbidden:
        raise ManuscriptSyncError(f"stale pre-A74 efficacy claim remains: {found_forbidden}")
    return {
        "schema_version": "lifetwin.a74.manuscript_sync_validation.v1",
        "validation_status": "passed",
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": result["run_id"],
        "result_path": result_path.as_posix(),
        "result_sha256": sha256_file(result_path),
        "manuscript_path": manuscript_path.as_posix(),
        "manuscript_sha256": sha256_file(manuscript_path),
        "machine_readable_conclusion": conclusion,
        "checked_margin_row_count": len(margin_rows),
        "result_manuscript_disconnect": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--result",
        type=Path,
        default=Path(
            "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1/"
            "attribution_ablation.json"
        ),
    )
    parser.add_argument(
        "--manuscript",
        type=Path,
        default=Path(
            "research/early_cycle_shift/manuscript/"
            "LIFETWIN_CURRENT_EFFICACY_MANUSCRIPT_A72R2_20260828.md"
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "research/early_cycle_shift/reproducibility/"
            "A74_ATTRIBUTION_ABLATION_MANUSCRIPT_SYNC_20260828.json"
        ),
    )
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"refusing to overwrite manuscript sync audit: {output}")
    result = validate(args.result.resolve(), args.manuscript.resolve())
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

