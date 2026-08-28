"""G1/G3 final audit for the A74R2 submission package.

This is an outcome-free, read-only audit.  It checks claim/evidence hashes,
the frozen A74 semantic conclusion, source-role language, and the complete
margin/difficulty tables.  It does not fit a model, access a holdout, or
rewrite any frozen artifact.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research" / "early_cycle_shift"
OUT = BASE / "reproducibility" / "S4_G1_G3_FINAL_AUDIT_A74R2_20260828.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(rel: str):
    path = BASE / rel
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    manuscript_path = BASE / "manuscript" / "LIFETWIN_JES_FULL_MANUSCRIPT_A74R2_20260828.md"
    supplement_path = BASE / "manuscript" / "LIFETWIN_JES_SUPPLEMENT_A74R2_20260828.md"
    map_path = BASE / "manuscript" / "LIFETWIN_JES_CLAIM_EVIDENCE_MAP_A74R2_20260828.json"
    current_status_path = BASE / "CURRENT_STATUS.md"
    manuscript = manuscript_path.read_text(encoding="utf-8")
    supplement = supplement_path.read_text(encoding="utf-8")
    all_text = manuscript + "\n" + supplement
    claim_map = json.loads(map_path.read_text(encoding="utf-8"))
    s2 = load("reproducibility/S2_MANUSCRIPT_AND_SUPPLEMENT_VALIDATION_A74R2_20260828.json")
    a74_semantic = load("reproducibility/A74_ATTRIBUTION_ABLATION_SEMANTIC_VALIDATION_20260828.json")

    marker_counts = {
        f"C{i:02d}": all_text.count(f"EVIDENCE:C{i:02d}") for i in range(1, 24)
    }
    marker_check = all(count == 1 for count in marker_counts.values()) and all_text.count("<!-- EVIDENCE:C") == 23

    evidence_checks = []
    for claim in claim_map["claims"]:
        for evidence in claim["evidence"]:
            path = ROOT / evidence["path"]
            exists = path.exists()
            actual = sha256(path) if exists else None
            evidence_checks.append(
                {
                    "claim_id": claim["claim_id"],
                    "path": evidence["path"],
                    "exists": exists,
                    "expected_sha256": evidence["sha256"],
                    "actual_sha256": actual,
                    "passed": exists and actual == evidence["sha256"],
                }
            )

    margin_csv = BASE / "manuscript" / "a74r2_assets" / "table_s1_all_margin_records.csv"
    difficulty_csv = BASE / "manuscript" / "a74r2_assets" / "table_s2_all_difficulty_records.csv"
    with margin_csv.open(encoding="utf-8-sig", newline="") as handle:
        margin_rows = list(csv.DictReader(handle))
    with difficulty_csv.open(encoding="utf-8-sig", newline="") as handle:
        difficulty_rows = list(csv.DictReader(handle))

    margin_values = {0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40}
    margin_by_source: dict[str, set[float]] = {}
    for row in margin_rows:
        margin_by_source.setdefault(row["source_family_id"], set()).add(float(row["margin"]))
    expected_difficulty_counts = {
        "FARASIS_COMMERCIAL_NMC": 7,
        "MATR_A123_FASTCHARGE": 7,
        "MICHIGAN_BATTERY_LAB_NMC": 5,
        "RWTH_NMC": 12,
        "UCONN_ISU_ILCC_AGING": 7,
    }
    difficulty_by_source: dict[str, int] = {}
    for row in difficulty_rows:
        difficulty_by_source[row["source_family_id"]] = difficulty_by_source.get(row["source_family_id"], 0) + 1

    s2_asset_checks = s2["checks"]["assets"]
    positioning_hits = s2["checks"]["manuscript_contract"].get("forbidden_positioning_hits", {})
    required_phrases = {
        "tongji_consumed_failed": "Tongji was an internal process-sealed holdout" in manuscript
        and "permanently consumed" in manuscript,
        "rwth_internal_not_external": "RWTH is a scored process-sealed internal holdout" in manuscript
        and "not an external" in manuscript,
        "direct_comparator": "direct position-5" in manuscript,
        "probability_disadvantages": "log loss was worse" in manuscript and "Brier score was worse" in manuscript,
        "margin_result_informed": "result-informed" in manuscript and "Margin 0.10 is the result-informed" in supplement,
        "no_general_value_add": "no_clear_general_holdout_value_add_over_direct_pos5" in manuscript,
    }

    checks = {
        "claim_marker_check": {
            "passed": marker_check,
            "marker_counts": marker_counts,
            "total_marker_tokens": all_text.count("<!-- EVIDENCE:C"),
        },
        "claim_map_structure": {
            "passed": claim_map["status"] == "s2_full_manuscript_claim_map"
            and len(claim_map["claims"]) == 23
            and len(evidence_checks) == 46,
            "claim_count": len(claim_map["claims"]),
            "evidence_count": len(evidence_checks),
        },
        "claim_evidence_hashes": {
            "passed": all(item["passed"] for item in evidence_checks),
            "checks": evidence_checks,
        },
        "s2_validation": {
            "passed": s2["status"] == "passed"
            and s2_asset_checks["margin_record_count"] == 40
            and s2_asset_checks["difficulty_record_count"] == 38
            and s2["checks"]["citations"]["unresolved_keys"] == [],
            "status": s2["status"],
            "summary": s2["checks"],
        },
        "a74_semantic_result": {
            "passed": a74_semantic["validation_status"] == "passed"
            and a74_semantic["machine_readable_conclusion"] == "no_clear_general_holdout_value_add_over_direct_pos5"
            and a74_semantic["RWTH_fixed_margin_same_pair_count"] == 603,
            "validation_status": a74_semantic["validation_status"],
            "machine_readable_conclusion": a74_semantic["machine_readable_conclusion"],
            "fixed_margin_same_pair_count": a74_semantic["RWTH_fixed_margin_same_pair_count"],
            "primary_minus_direct_accuracy": a74_semantic["RWTH_primary_minus_direct_accuracy"],
            "primary_minus_direct_auc": a74_semantic["RWTH_primary_minus_direct_auc"],
        },
        "margin_sensitivity": {
            "passed": len(margin_rows) == 40
            and set(margin_by_source) == {
                "FARASIS_COMMERCIAL_NMC",
                "MATR_A123_FASTCHARGE",
                "MICHIGAN_BATTERY_LAB_NMC",
                "UCONN_ISU_ILCC_AGING",
                "RWTH_NMC",
            }
            and all(values == margin_values for values in margin_by_source.values()),
            "row_count": len(margin_rows),
            "unique_margins_by_source": {key: sorted(values) for key, values in margin_by_source.items()},
        },
        "difficulty_stratification": {
            "passed": len(difficulty_rows) == 38 and difficulty_by_source == expected_difficulty_counts,
            "row_count": len(difficulty_rows),
            "rows_by_source": difficulty_by_source,
        },
        "source_role_language": {
            "passed": all(required_phrases.values()),
            "checks": required_phrases,
        },
        "no_superiority_positioning": {
            "passed": positioning_hits == {}
            and "does not claim superiority" in manuscript.lower()
            and "model-superiority" in manuscript.lower(),
            "forbidden_positioning_hits": positioning_hits,
        },
        "current_status_and_science_boundary": {
            "passed": "S3 reproduction closure" in current_status_path.read_text(encoding="utf-8")
            and "publication_authorized=false" in current_status_path.read_text(encoding="utf-8")
            and "absolute-L80 comparable=0" in current_status_path.read_text(encoding="utf-8")
            and "S3_reproduction_closure=not_started_waiting_for_user_review" not in current_status_path.read_text(encoding="utf-8"),
        },
    }
    overall = all(item["passed"] for item in checks.values())
    result = {
        "schema_version": "lifetwin.s4.g1_g3_final_audit.v1",
        "audit_id": "S4_G1_G3_FINAL_AUDIT_A74R2_20260828",
        "validation_status": "passed" if overall else "failed",
        "scope": "G1 claim/evidence closure and G3 wording/role/stratification audit; no new science",
        "scientific_evidence_increment": 0,
        "new_model_fit_or_statistical_test": False,
        "files": {
            "manuscript": {"path": str(manuscript_path.relative_to(ROOT)), "sha256": sha256(manuscript_path)},
            "supplement": {"path": str(supplement_path.relative_to(ROOT)), "sha256": sha256(supplement_path)},
            "claim_map": {"path": str(map_path.relative_to(ROOT)), "sha256": sha256(map_path)},
            "current_status": {"path": str(current_status_path.relative_to(ROOT)), "sha256": sha256(current_status_path)},
            "a74_result_index": {
                "path": "research/early_cycle_shift/reproducibility/A74_ATTRIBUTION_ABLATION_RESULT_INDEX_20260828.json",
                "sha256": sha256(BASE / "reproducibility" / "A74_ATTRIBUTION_ABLATION_RESULT_INDEX_20260828.json"),
            },
        },
        "checks": checks,
        "interpretation_boundary": "A passed S4 audit proves traceability and wording consistency only; it is not a new performance result, external validation, or JCR decision.",
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"validation_status": result["validation_status"], "output": str(OUT), "claim_evidence": len(evidence_checks), "margins": len(margin_rows), "difficulty_rows": len(difficulty_rows)}, ensure_ascii=False))
    return 0 if overall else 1


if __name__ == "__main__":
    raise SystemExit(main())
