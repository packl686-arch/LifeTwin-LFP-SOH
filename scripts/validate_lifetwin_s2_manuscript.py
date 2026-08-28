"""Validate the S2 JES manuscript package against the frozen A74 claim lock.

This validator is an engineering/provenance gate. It does not add scientific
evidence and it does not re-estimate any metric.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / (
    "research/early_cycle_shift/manuscript/"
    "LIFETWIN_JES_FULL_MANUSCRIPT_A74R2_20260828.md"
)
SUPPLEMENT = ROOT / (
    "research/early_cycle_shift/manuscript/"
    "LIFETWIN_JES_SUPPLEMENT_A74R2_20260828.md"
)
CLAIM_MAP = ROOT / (
    "research/early_cycle_shift/manuscript/"
    "LIFETWIN_JES_CLAIM_EVIDENCE_MAP_A74R2_20260828.json"
)
ASSET_MANIFEST = ROOT / (
    "research/early_cycle_shift/manuscript/a74r2_assets/asset_manifest.json"
)
REFERENCES = ROOT / "research/early_cycle_shift/literature/references.bib"
OUTPUT = ROOT / (
    "research/early_cycle_shift/reproducibility/"
    "S2_MANUSCRIPT_AND_SUPPLEMENT_VALIDATION_A74R2_20260828.json"
)

EXPECTED_CLAIMS = {f"C{i:02d}" for i in range(1, 24)}
EXPECTED_SOURCES = {
    "FARASIS_COMMERCIAL_NMC",
    "MATR_A123_FASTCHARGE",
    "MICHIGAN_BATTERY_LAB_NMC",
    "UCONN_ISU_ILCC_AGING",
    "RWTH_NMC",
}
EXPECTED_MARGINS = {
    "0.00000000",
    "0.05000000",
    "0.10000000",
    "0.15000000",
    "0.20000000",
    "0.25000000",
    "0.30000000",
    "0.40000000",
}


class S2ValidationError(RuntimeError):
    """Raised when the S2 manuscript package violates a frozen contract."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _require(text: str, phrase: str) -> None:
    if phrase not in text:
        raise S2ValidationError(f"required manuscript text missing: {phrase!r}")


def validate_manuscript_text(text: str) -> dict[str, Any]:
    markers = re.findall(r"EVIDENCE:(C\d{2})", text)
    marker_counts = Counter(markers)
    if set(markers) != EXPECTED_CLAIMS:
        raise S2ValidationError(
            f"claim marker set mismatch: {sorted(set(markers) ^ EXPECTED_CLAIMS)}"
        )
    duplicates = {key: value for key, value in marker_counts.items() if value != 1}
    if duplicates:
        raise S2ValidationError(f"claim markers must appear exactly once: {duplicates}")

    required_phrases = [
        "Source-dependent reversals limit transferable early-life battery ranking",
        "does not claim a common physical-cycle L80 endpoint",
        "The score referred to as “primary” is numerically the same pooled-logistic score",
        "direct fifth-capacity comparator",
        "Direct position-5 was better on Farasis",
        "the pooled score was better on MATR",
        "Michigan produced no issued pairs",
        "Primary AUC was 0.9872 versus 0.9849",
        "log loss was worse (0.2173 versus 0.2052)",
        "Brier score was worse (0.0588 versus 0.0565)",
        "different frozen model generations",
        "consumed failed process-sealed internal holdout",
        "not an external, independent-institutional, or blinded validation source",
        "Margin 0.10 was selected after development results were observed",
        "All eight predeclared A74 margins",
        "No pair had a separation of at least four",
        "Empty and degenerate rows were retained",
        "not a winner declaration",
        "not a model-superiority study",
        "No existing source was reassigned as a new holdout",
    ]
    for phrase in required_phrases:
        _require(text, phrase)

    for source_name in ("Farasis", "MATR", "Michigan", "ISU", "RWTH"):
        _require(text, source_name)

    forbidden_patterns = {
        "state_of_the_art": r"\bstate[- ]of[- ]the[- ]art\b",
        "sota": r"\bSOTA\b",
        "general_superiority": r"\b(?:demonstrates?|establishes?|proves?)\s+(?:general\s+)?(?:model\s+)?superiority\b",
        "external_validation_affirmative": r"\b(?:an|the)\s+external validation\b",
        "blinded_validation_affirmative": r"\b(?:an|the)\s+blinded validation\b",
        "physical_cycle_100": r"\bphysical cycle 100\b",
    }
    hits = {
        name: match.group(0)
        for name, pattern in forbidden_patterns.items()
        if (match := re.search(pattern, text, flags=re.IGNORECASE))
    }
    if hits:
        raise S2ValidationError(f"forbidden positioning detected: {hits}")

    figure_links = re.findall(r"\]\((a74r2_assets/fig\d_[^)]+\.png)\)", text)
    if len(figure_links) != 4 or len(set(figure_links)) != 4:
        raise S2ValidationError(f"expected four unique main figures, got {figure_links}")
    return {
        "claim_marker_count": len(markers),
        "required_phrase_count": len(required_phrases),
        "main_figure_count": len(figure_links),
        "forbidden_positioning_hits": hits,
    }


def validate_claim_map(path: Path, manuscript_text: str) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    claims = payload.get("claims")
    if not isinstance(claims, list):
        raise S2ValidationError("claim map claims must be a list")
    ids = [entry.get("claim_id") for entry in claims]
    if set(ids) != EXPECTED_CLAIMS or len(ids) != len(EXPECTED_CLAIMS):
        raise S2ValidationError("claim map must contain C01-C23 exactly once")
    if set(re.findall(r"EVIDENCE:(C\d{2})", manuscript_text)) != set(ids):
        raise S2ValidationError("manuscript and claim-map markers differ")

    checked = 0
    for claim in claims:
        if not claim.get("summary") or not claim.get("boundary"):
            raise S2ValidationError(f"incomplete claim metadata: {claim.get('claim_id')}")
        evidence = claim.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            raise S2ValidationError(f"claim has no evidence: {claim.get('claim_id')}")
        for item in evidence:
            rel_path = item.get("path")
            expected_hash = item.get("sha256")
            if not isinstance(rel_path, str) or not isinstance(expected_hash, str):
                raise S2ValidationError(
                    f"claim evidence path/hash missing: {claim.get('claim_id')}"
                )
            evidence_path = ROOT / rel_path
            if not evidence_path.is_file():
                raise S2ValidationError(f"claim evidence missing: {rel_path}")
            actual_hash = sha256(evidence_path)
            if actual_hash != expected_hash:
                raise S2ValidationError(
                    f"claim evidence hash mismatch: {rel_path}: "
                    f"expected {expected_hash}, got {actual_hash}"
                )
            checked += 1
    return {"claim_count": len(claims), "evidence_file_checks": checked}


def validate_assets(manifest_path: Path) -> dict[str, Any]:
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    if payload.get("margin_record_count") != 40:
        raise S2ValidationError("margin_record_count must equal 40")
    if payload.get("difficulty_record_count") != 38:
        raise S2ValidationError("difficulty_record_count must equal 38")
    if payload.get("scientific_evidence_increment") != 0:
        raise S2ValidationError("asset generation must not claim scientific increment")

    for item in payload.get("outputs", []):
        output_path = ROOT / item["path"]
        if not output_path.is_file() or sha256(output_path) != item["sha256"]:
            raise S2ValidationError(f"asset missing or changed: {item['path']}")
        if output_path.stat().st_size != item["bytes"]:
            raise S2ValidationError(f"asset size changed: {item['path']}")

    margin_path = ROOT / (
        "research/early_cycle_shift/manuscript/a74r2_assets/"
        "table_s1_all_margin_records.csv"
    )
    with margin_path.open(encoding="utf-8", newline="") as handle:
        margin_rows = list(csv.DictReader(handle))
    if len(margin_rows) != 40:
        raise S2ValidationError("Table S1 must contain 40 source-by-margin records")
    source_margin = Counter((row["source_family_id"], row["margin"]) for row in margin_rows)
    expected_source_margin = {
        (source, margin) for source in EXPECTED_SOURCES for margin in EXPECTED_MARGINS
    }
    if set(source_margin) != expected_source_margin or any(
        count != 1 for count in source_margin.values()
    ):
        raise S2ValidationError("Table S1 lacks complete unique 5-source x 8-margin coverage")
    post_result = [
        row for row in margin_rows if row["margin_0p10_is_post_result"] == "True"
    ]
    if len(post_result) != 5 or {row["margin"] for row in post_result} != {"0.10000000"}:
        raise S2ValidationError("Table S1 must flag margin 0.10 as post-result for every source")

    difficulty_path = ROOT / (
        "research/early_cycle_shift/manuscript/a74r2_assets/"
        "table_s2_all_difficulty_records.csv"
    )
    with difficulty_path.open(encoding="utf-8", newline="") as handle:
        difficulty_rows = list(csv.DictReader(handle))
    if len(difficulty_rows) != 38:
        raise S2ValidationError("Table S2 must contain all 38 difficulty records")
    counts = Counter(row["source_family_id"] for row in difficulty_rows)
    expected_counts = {
        "FARASIS_COMMERCIAL_NMC": 7,
        "MATR_A123_FASTCHARGE": 7,
        "MICHIGAN_BATTERY_LAB_NMC": 5,
        "UCONN_ISU_ILCC_AGING": 7,
        "RWTH_NMC": 12,
    }
    if counts != expected_counts:
        raise S2ValidationError(
            f"Table S2 source difficulty coverage changed: {dict(counts)}"
        )
    if not any(
        row["source_family_id"] == "RWTH_NMC"
        and row["stratum_kind"] == "pair_max_interval_width_at_fixed_margin"
        and row["same_pair_count"] == "0"
        for row in difficulty_rows
    ):
        raise S2ValidationError("Table S2 must retain empty RWTH interval-width strata")

    return {
        "asset_count": len(payload.get("outputs", [])),
        "margin_record_count": len(margin_rows),
        "difficulty_record_count": len(difficulty_rows),
        "difficulty_source_counts": dict(sorted(counts.items())),
    }


def validate_citations(texts: list[str], references_path: Path) -> dict[str, Any]:
    cited = set()
    for text in texts:
        cited.update(re.findall(r"@([A-Za-z0-9_:\-]+)", text))
    bib_text = references_path.read_text(encoding="utf-8")
    available = set(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", bib_text))
    missing = sorted(cited - available)
    if missing:
        raise S2ValidationError(f"unresolved citation keys: {missing}")
    if not cited:
        raise S2ValidationError("manuscript package contains no literature citations")
    return {"citation_key_count": len(cited), "unresolved_keys": missing}


def validate_package() -> dict[str, Any]:
    for path in (MANUSCRIPT, SUPPLEMENT, CLAIM_MAP, ASSET_MANIFEST, REFERENCES):
        if not path.is_file():
            raise S2ValidationError(f"required S2 file missing: {path.relative_to(ROOT)}")

    manuscript_text = MANUSCRIPT.read_text(encoding="utf-8")
    supplement_text = SUPPLEMENT.read_text(encoding="utf-8")
    checks = {
        "manuscript_contract": validate_manuscript_text(manuscript_text),
        "claim_map": validate_claim_map(CLAIM_MAP, manuscript_text),
        "assets": validate_assets(ASSET_MANIFEST),
        "citations": validate_citations(
            [manuscript_text, supplement_text], REFERENCES
        ),
    }
    return {
        "schema_version": "lifetwin.s2_manuscript_validation.v1",
        "validation_id": "S2_MANUSCRIPT_AND_SUPPLEMENT_VALIDATION_A74R2_20260828",
        "status": "passed",
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scientific_evidence_increment": 0,
        "new_model_fit_or_statistical_test": False,
        "scope": "S2 manuscript, supplement, provenance map, citations, and generated table/figure assets",
        "files": {
            "manuscript": {
                "path": str(MANUSCRIPT.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256(MANUSCRIPT),
            },
            "supplement": {
                "path": str(SUPPLEMENT.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256(SUPPLEMENT),
            },
            "claim_map": {
                "path": str(CLAIM_MAP.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256(CLAIM_MAP),
            },
            "asset_manifest": {
                "path": str(ASSET_MANIFEST.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256(ASSET_MANIFEST),
            },
            "references": {
                "path": str(REFERENCES.relative_to(ROOT)).replace("\\", "/"),
                "sha256": sha256(REFERENCES),
            },
        },
        "checks": checks,
        "interpretation_boundary": (
            "Passing validates internal consistency and frozen-evidence provenance only; "
            "it does not add a model fit, statistical test, external validation, or "
            "scientific-evidence increment."
        ),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--no-write", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    result = validate_package()
    if not args.no_write:
        output = args.output if args.output.is_absolute() else ROOT / args.output
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
