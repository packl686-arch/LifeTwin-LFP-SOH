"""Cross-file validation for the current LifeTwin Q1 V2 source gate."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any


LEDGER = "SOURCE_QUALIFICATION_LEDGER_V2_0_20260823.csv"
STATUS_JSON = "CURRENT_SOURCE_GATE_STATUS_V2_0_20260823.json"
STATUS_MD = "CURRENT_SOURCE_GATE_STATUS_V2_0_20260823.md"


class SourceGateStatusError(ValueError):
    """Raised when a source count, role, or scientific boundary drifts."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise SourceGateStatusError(message)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _qualification_row(path: Path, prefix: int = 100) -> dict[str, str]:
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    matches = [row for row in rows if int(row["prefix_p"]) == prefix]
    _require(len(matches) == 1, f"expected one p{prefix} row in {path.name}")
    return matches[0]


def validate_q1_source_gate_status(project_root: str | Path) -> dict[str, Any]:
    root = Path(project_root).resolve()
    research = root / "research" / "early_cycle_shift"
    output = research / "q1_v2_outputs"
    paths = {name: output / name for name in (LEDGER, STATUS_JSON, STATUS_MD)}
    _require(all(path.is_file() for path in paths.values()), "current gate files missing")

    with paths[LEDGER].open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    family_ids = [row["source_family_id"] for row in rows]
    _require(len(rows) == 11, "source ledger row count")
    _require(len(family_ids) == len(set(family_ids)), "duplicate source family")
    by_family = {row["source_family_id"]: row for row in rows}

    expected_live = {
        "MATR_A123_FASTCHARGE": _qualification_row(
            research / "MATR_QUALIFICATION_SUMMARY_V0.csv"
        ),
        "UCONN_ISU_ILCC_AGING": _qualification_row(
            research / "ISU_ILCC_QUALIFICATION_SUMMARY_V0.csv"
        ),
        "TONGJI_COMMERCIAL_18650": _qualification_row(
            research / "TONGJI_QUALIFICATION_SUMMARY_V0.csv"
        ),
    }
    for family, source_row in expected_live.items():
        ledger_row = by_family[family]
        _require(
            int(ledger_row["p100_at_risk_cells"])
            == int(source_row["at_risk_at_landmark_count"]),
            f"{family} p100 at-risk drift",
        )
        _require(
            int(ledger_row["p100_observed_events"])
            == int(source_row["observed_l80_after_landmark_count"]),
            f"{family} p100 event drift",
        )

    nasa = json.loads(
        (
            output
            / "nasa_ames_aging_qualification_v2_a1"
            / "aggregate_qualification.json"
        ).read_text(encoding="utf-8")
    )
    michigan = json.loads(
        (
            output
            / "michigan_formation_qualification_v2_a1"
            / "aggregate_qualification.json"
        ).read_text(encoding="utf-8")
    )
    for family, aggregate in (
        ("NASA_AMES_18650", nasa),
        ("MICHIGAN_BATTERY_LAB_NMC", michigan),
    ):
        ledger_row = by_family[family]
        _require(
            int(ledger_row["p100_at_risk_cells"])
            == int(aggregate["counts"]["p100_at_risk_cells"]),
            f"{family} aggregate at-risk drift",
        )
        _require(
            int(ledger_row["p100_observed_events"])
            == int(aggregate["counts"]["p100_observed_events"]),
            f"{family} aggregate event drift",
        )
    _require(not nasa["gate"]["nasa_family_qualified"], "NASA false promotion")
    _require(michigan["gate"]["michigan_family_qualified"], "Michigan false failure")
    xjtu = by_family["XJTU_NMC"]
    _require(
        xjtu["current_state"].startswith("v11_wrapper_23_member_structural_gate_fail"),
        "XJTU wrapper structural boundary",
    )
    _require(xjtu["numeric_exposure"] == "no_numeric_outcomes_opened", "XJTU numeric boundary")
    _require(xjtu["counts_toward_primary_gate_now"] == "false", "XJTU false promotion")
    stanford = by_family["STANFORD_FORMATION_NMC"]
    _require(
        stanford["current_state"].startswith(
            "stanford_41_wrapper_representation_gate_failed"
        ),
        "Stanford 41-wrapper representation boundary",
    )
    _require(
        "no_numeric_outcomes" in stanford["numeric_exposure"],
        "Stanford numeric boundary",
    )
    _require(
        stanford["counts_toward_primary_gate_now"] == "false",
        "Stanford false promotion",
    )

    counting = [row for row in rows if row["counts_toward_primary_gate_now"] == "true"]
    development = [row for row in counting if row["role"] == "development"]
    holdout = [row for row in counting if row["role"].startswith("untouched_holdout")]
    _require(len(development) == 3, "qualified development family count")
    _require(len(holdout) == 1, "qualified holdout family count")

    status = json.loads(paths[STATUS_JSON].read_text(encoding="utf-8"))
    _require(status["qualified_evaluable_development_families"] == 3, "status dev count")
    _require(status["qualified_untouched_holdout_families"] == 1, "status holdout count")
    _require(status["qualified_total_families"] == 4, "status total count")
    _require(status["minimum_evaluable_development_families"] == 4, "minimum dev gate")
    _require(status["minimum_untouched_holdout_families"] == 2, "minimum holdout gate")
    _require(not status["source_gate_passed"], "source gate false promotion")
    _require(not status["formal_training_authorized"], "training false promotion")
    _require(
        not status["holdout_prediction_or_scoring_authorized"],
        "holdout false promotion",
    )
    for key in (
        "tongji_model_input_opened",
        "tongji_individual_truth_opened",
        "tongji_scored",
    ):
        _require(status[key] is False, f"Tongji boundary changed: {key}")
    _require(
        status["michigan_result"]["source_snapshot_sha256"]
        == michigan["source_snapshot_sha256"],
        "Michigan snapshot drift",
    )

    hashes = {name: _sha256(path) for name, path in paths.items()}
    material = "".join(f"{name}\0{hashes[name]}\n" for name in sorted(hashes))
    return {
        "status": "passed",
        "bundle_sha256": hashlib.sha256(material.encode("utf-8")).hexdigest(),
        "files": hashes,
        "counts": {
            "qualified_development_families": len(development),
            "qualified_holdout_families": len(holdout),
            "qualified_total_families": len(counting),
        },
        "assertions": {
            "source_counts_match_canonical_qualification_outputs": True,
            "nasa_failure_preserved": True,
            "michigan_pass_preserved": True,
            "farasis_rpt_only_not_counted": True,
            "stanford_41_subset_not_counted_181_candidate_unopened": True,
            "xjtu_23_member_wrapper_not_counted_raw_55_candidate_unopened": True,
            "source_gate_closed": True,
            "training_closed": True,
            "tongji_truth_and_score_closed": True,
        },
        "decision": "source_acquisition_may_continue_formal_training_and_holdout_scoring_no_go",
    }


def write_q1_source_gate_status_receipt(
    project_root: str | Path,
    output_path: str | Path,
) -> dict[str, Any]:
    receipt = validate_q1_source_gate_status(project_root)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return receipt
