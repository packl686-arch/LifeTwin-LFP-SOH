from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from lifetwin.experiments.a74_attribution_ablation import sha256_file


class Correction4SkeletonError(ValueError):
    pass


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise Correction4SkeletonError(f"expected JSON object: {path}")
    return value


def _check_frozen_evidence(root: Path, claim_lock: dict[str, Any]) -> None:
    for record in claim_lock["frozen_evidence"].values():
        path = root / record["path"]
        if not path.is_file():
            raise Correction4SkeletonError(f"missing frozen evidence: {path}")
        if sha256_file(path) != record["sha256"]:
            raise Correction4SkeletonError(f"frozen evidence hash mismatch: {path}")


def validate(root: Path, lock_path: Path, skeleton_path: Path) -> dict[str, Any]:
    lock = _load(lock_path)
    result_path = root / lock["frozen_evidence"]["A74_result"]["path"]
    result = _load(result_path)
    skeleton = skeleton_path.read_text(encoding="utf-8")
    _check_frozen_evidence(root, lock)
    if result["holdout_value_add"]["machine_readable_conclusion"] != lock[
        "core_empirical_result"
    ]["machine_conclusion"]:
        raise Correction4SkeletonError("claim lock conclusion differs from A74")
    required = {
        "central claim": (
            "The frozen single early-life ranking predictor did not transfer consistently across source families"
        ),
        "JES primary": "**Primary target:** *Journal of Energy Storage*",
        "Energy and AI backup": "**Conditional backup:** *Energy and AI*",
        "fair direct baseline": "`direct_pos5`: normalized fifth capacity only; fair",
        "primary equals pooled": (
            "The primary and pooled-logistic probabilities were identical by construction"
        ),
        "post-result margin": "A66 margin 0.10 was selected after development results were observed",
        "machine conclusion": "`no_clear_general_holdout_value_add_over_direct_pos5`",
        "RWTH log loss disadvantage": "primary log loss was worse",
        "RWTH Brier disadvantage": "its Brier score was worse",
        "different Tongji model": "different frozen model generations; not a head-to-head model comparison",
        "no new writing": "Do not begin full prose until the user approves this skeleton",
        "Farasis core row": (
            "| Farasis | 2,418 / 3,329 | 0.7833 | 0.8404 | -0.0571 | 0.7421 | 0.9092 | -0.1672 | Direct better |"
        ),
        "MATR core row": (
            "| MATR | 5,387 / 7,024 | 0.9844 | 0.1973 | +0.7871 | 0.9960 | 0.1237 | +0.8723 | Pooled score better |"
        ),
        "Michigan core row": "| Michigan | 0 / 777 | NA | NA | NA | NA | NA | NA | Reject at 0.10 |",
        "ISU core row": (
            "| ISU | 6,397 / 14,813 | 0.8493 | 0.8473 | +0.0020 | 0.8964 | 0.8891 | +0.0073 | Near tie |"
        ),
        "RWTH core row": (
            "| RWTH | 603 / 749 | 0.9536 | 0.9536 | 0.0000 | 0.9872 | 0.9849 | +0.0023 | No clear general value-add |"
        ),
        "all margins": "0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40",
        "no favorable stratum": (
            "no n≥25 predeclared stratum had simultaneous primary accuracy and AUC gains"
        ),
    }
    missing = [label for label, text in required.items() if text not in skeleton]
    if missing:
        raise Correction4SkeletonError(f"submission skeleton missing locked content: {missing}")
    forbidden_patterns = {
        "LifeTwin superiority": r"\bLifeTwin\s+(?:clearly\s+)?outperforms\b",
        "primary superiority": r"\bprimary (?:model|score) is superior to\b",
        "SOTA accuracy": r"\b(?:state[- ]of[- ]the[- ]art|SOTA) (?:accuracy|performance)\b",
        "unfair direct baseline": r"\bdirect_pos5 is (?:an )?unfair\b",
        "weak direct baseline": r"\bdirect_pos5 is (?:a )?weak baseline\b",
        "drop Farasis": r"\bexclude Farasis from (?:the )?(?:main|core)\b",
    }
    violations = [
        label
        for label, pattern in forbidden_patterns.items()
        if re.search(pattern, skeleton, flags=re.IGNORECASE)
    ]
    if violations:
        raise Correction4SkeletonError(f"forbidden superiority/flip claim: {violations}")
    primary_occurrences = skeleton.count("Primary / pooled logistic")
    direct_occurrences = skeleton.count("Direct position-5")
    if primary_occurrences < 1 or direct_occurrences < 1:
        raise Correction4SkeletonError("RWTH same-pair table is incomplete")
    return {
        "schema_version": "lifetwin.correction4.manuscript_skeleton_validation.v1",
        "validation_status": "passed",
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "claim_lock_path": lock_path.as_posix(),
        "claim_lock_sha256": sha256_file(lock_path),
        "skeleton_path": skeleton_path.as_posix(),
        "skeleton_sha256": sha256_file(skeleton_path),
        "A74_result_sha256": sha256_file(result_path),
        "central_claim_locked": True,
        "source_reversal_table_complete": True,
        "RWTH_log_loss_and_Brier_disadvantages_present": True,
        "direct_pos5_fair_baseline_present": True,
        "model_superiority_claim_present": False,
        "full_manuscript_writing_started": False,
        "primary_journal": lock["journal_routing"]["primary"],
        "backup_journal": lock["journal_routing"]["backup"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--claim-lock",
        type=Path,
        default=Path(
            "research/early_cycle_shift/q1_protocol_v2/"
            "LIFETWIN_CORRECTION4_MANUSCRIPT_CLAIM_LOCK_A74R1_20260828.json"
        ),
    )
    parser.add_argument(
        "--skeleton",
        type=Path,
        default=Path(
            "research/early_cycle_shift/manuscript/"
            "LIFETWIN_JES_SUBMISSION_SKELETON_A74R1_20260828.md"
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "research/early_cycle_shift/reproducibility/"
            "CORRECTION4_MANUSCRIPT_SKELETON_VALIDATION_A74R1_20260828.json"
        ),
    )
    args = parser.parse_args()
    root = args.root.resolve()
    lock_path = args.claim_lock if args.claim_lock.is_absolute() else root / args.claim_lock
    skeleton_path = args.skeleton if args.skeleton.is_absolute() else root / args.skeleton
    output = args.output if args.output.is_absolute() else root / args.output
    if output.exists():
        raise FileExistsError(f"refusing to overwrite skeleton validation: {output}")
    result = validate(root, lock_path, skeleton_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
