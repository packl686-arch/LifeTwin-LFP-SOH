from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any


ORIGINAL_DIR = Path(
    "research/early_cycle_shift/q1_v2_outputs/source_transport_planning_v2_a1"
)
EXTENSION_DIR = Path(
    "research/early_cycle_shift/q1_v2_outputs/"
    "source_transport_planning_v2_extension_30_40_a1"
)
REPORT = Path(
    "research/early_cycle_shift/q1_protocol_v2/CLAIM_LADDER_V2_1_A5_20260824.md"
)
RECEIPT = Path(
    "research/early_cycle_shift/q1_protocol_v2/CLAIM_LADDER_V2_1_A5_RECEIPT.json"
)


class ClaimLadderA5ValidationError(ValueError):
    """Raised when the claim ladder and planning outputs disagree."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _csv_profile(path: Path, column: str) -> tuple[int, list[int]]:
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    return len(rows), sorted({int(row[column]) for row in rows})


def validate_claim_ladder_a5(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    original_csv = root / ORIGINAL_DIR / "transport_estimand_sensitivity.csv"
    nested_csv = root / ORIGINAL_DIR / "nested_selection_sensitivity.csv"
    extension_csv = root / EXTENSION_DIR / "transport_estimand_sensitivity_30_40.csv"
    original_count, original_families = _csv_profile(original_csv, "family_count")
    extension_count, extension_families = _csv_profile(extension_csv, "family_count")
    with nested_csv.open(encoding="utf-8", newline="") as stream:
        nested_count = sum(1 for _row in csv.DictReader(stream))
    if original_count != 128 or original_families != [5, 8, 10, 20]:
        raise ClaimLadderA5ValidationError("original transport grid drifted")
    if extension_count != 64 or extension_families != [30, 40]:
        raise ClaimLadderA5ValidationError("30/40 transport extension drifted")
    if nested_count != 32:
        raise ClaimLadderA5ValidationError("nested-selection grid drifted")
    original_manifest = root / ORIGINAL_DIR / "source_transport_planning_manifest.json"
    extension_manifest = (
        root / EXTENSION_DIR / "source_transport_planning_extension_manifest.json"
    )
    original_hash = _sha256(original_manifest)
    extension_hash = _sha256(extension_manifest)
    if original_hash != "b9e6dfdb7ad1ce37813ad2b6943a5bdb1023a7cb202b60835047b5e00b1ef07c":
        raise ClaimLadderA5ValidationError("original manifest hash drifted")
    if extension_hash != "8a1da2e9b65cf53ab773be51cd2daa0d9ba08803897fbf124d532e17e5302d0b":
        raise ClaimLadderA5ValidationError("extension manifest hash drifted")
    report_text = (root / REPORT).read_text(encoding="utf-8")
    for text in ("128 scenarios", "64\ntransport scenarios", "192 scenarios"):
        if text not in report_text:
            raise ClaimLadderA5ValidationError(f"claim-ladder count missing: {text}")
    return {
        "decision": "claim_ladder_and_transport_planning_outputs_consistent",
        "original_transport_scenarios": original_count,
        "extension_transport_scenarios": extension_count,
        "combined_transport_scenarios": original_count + extension_count,
        "nested_selection_scenarios": nested_count,
        "family_counts": sorted(set(original_families + extension_families)),
        "original_manifest_sha256": original_hash,
        "extension_manifest_sha256": extension_hash,
        "report_sha256": _sha256(root / REPORT),
        "analysis_role": "planning_only_not_empirical_battery_evidence",
    }


def write_claim_ladder_a5_receipt(workspace_root: Path) -> dict[str, Any]:
    root = workspace_root.resolve()
    result = validate_claim_ladder_a5(root)
    (root / RECEIPT).write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result
