from __future__ import annotations

import csv
from copy import deepcopy
from pathlib import Path

from scripts.validate_early_cycle_qualification import (
    EXPECTED_COLUMNS,
    MINIMUM_SAMPLE_GATE_ID,
    SCHEMA_VERSION,
    validate_qualification_summary,
)


def _row(prefix: int, *, declared_pass: bool = True) -> dict[str, str]:
    return {
        "qualification_schema_version": SCHEMA_VERSION,
        "campaign_id": "SYNTHETIC_CAMPAIGN",
        "source_family_id": "SYNTHETIC_FAMILY",
        "snapshot_id": "SYNTHETIC_SNAPSHOT",
        "intended_role": "development",
        "prefix_p": str(prefix),
        "physical_cells_total": "40",
        "prefix_complete_count": "38",
        "prefix_incomplete_count": "2",
        "at_risk_at_landmark_count": "32",
        "not_at_risk_at_landmark_count": "4",
        "observed_l80_after_landmark_count": "27",
        "right_censored_count": "4",
        "outcome_missing_count": "1",
        "other_excluded_after_prefix_count": "2",
        "common_p50_p100_observed_l80_count": "26",
        "excluded_count_by_reason_json": (
            '{"prefix_incomplete":2,"not_at_risk":4,'
            '"right_censored":4,"outcome_missing":1,"other":2}'
        ),
        "q_ref_rule_id": "SYNTHETIC_QREF_V1",
        "l80_rule_id": "SYNTHETIC_L80_V1",
        "minimum_sample_gate_id": MINIMUM_SAMPLE_GATE_ID,
        "qualification_pass": str(declared_pass).lower(),
        "manifest_sha256": "a" * 64,
        "generated_at_utc": "2026-08-22T06:00:00Z",
        "gate_executor_id": "synthetic_gate_executor",
    }


def _write_summary(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=EXPECTED_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def test_valid_two_prefix_summary_reaches_review_but_never_authorizes(
    tmp_path: Path,
) -> None:
    summary = tmp_path / "valid.csv"
    _write_summary(summary, [_row(50), _row(100)])

    report = validate_qualification_summary(summary)

    assert report["status"] == (
        "declared_qualified_pending_train_policy_gate"
    )
    assert report["all_count_gates_pass"] is True
    assert report["issues"] == []
    assert report["training_authorized"] is False
    assert report["formal_lodo_authorized"] is False
    assert report["confirmation_scoring_authorized"] is False
    assert report["reads_individual_outcomes"] is False


def test_conservation_failure_is_invalid(tmp_path: Path) -> None:
    summary = tmp_path / "bad-conservation.csv"
    attacked = _row(50)
    attacked["prefix_complete_count"] = "37"
    _write_summary(summary, [attacked, _row(100)])

    report = validate_qualification_summary(summary)

    assert report["status"] == "invalid"
    codes = {issue["code"] for issue in report["issues"]}
    assert "physical_total_conservation_failed" in codes
    assert "prefix_complete_conservation_failed" in codes


def test_below_gate_false_declaration_blocks_without_schema_error(
    tmp_path: Path,
) -> None:
    summary = tmp_path / "blocked.csv"
    rows = [_row(50, declared_pass=False), _row(100, declared_pass=False)]
    for row in rows:
        row["at_risk_at_landmark_count"] = "24"
        row["observed_l80_after_landmark_count"] = "20"
        row["right_censored_count"] = "3"
        row["outcome_missing_count"] = "1"
        row["not_at_risk_at_landmark_count"] = "12"
        row["other_excluded_after_prefix_count"] = "2"
        row["common_p50_p100_observed_l80_count"] = "19"
    _write_summary(summary, rows)

    report = validate_qualification_summary(summary)

    assert report["status"] == "blocked_as_designed"
    assert report["issues"] == []
    assert report["all_count_gates_pass"] is False
    assert report["training_authorized"] is False


def test_declared_pass_below_gate_fails_closed(tmp_path: Path) -> None:
    summary = tmp_path / "false-pass.csv"
    rows = [_row(50), _row(100)]
    for row in rows:
        row["common_p50_p100_observed_l80_count"] = "24"
    _write_summary(summary, rows)

    report = validate_qualification_summary(summary)

    assert report["status"] == "invalid"
    assert any(
        issue["code"] == "declared_pass_below_frozen_count_gate"
        for issue in report["issues"]
    )


def test_duplicate_prefix_and_unstable_manifest_are_invalid(tmp_path: Path) -> None:
    summary = tmp_path / "duplicate.csv"
    second = deepcopy(_row(50))
    second["manifest_sha256"] = "b" * 64
    _write_summary(summary, [_row(50), second])

    report = validate_qualification_summary(summary)

    assert report["status"] == "invalid"
    codes = {issue["code"] for issue in report["issues"]}
    assert "duplicate_campaign_snapshot_prefix" in codes
    assert "campaign_snapshot_field_mismatch" in codes


def test_empty_frozen_template_is_blocked_not_authorized(tmp_path: Path) -> None:
    summary = tmp_path / "empty.csv"
    _write_summary(summary, [])

    report = validate_qualification_summary(summary)

    assert report["status"] == "blocked_no_rows"
    assert report["rows_checked"] == 0
    assert report["issues"] == []
    assert report["all_count_gates_pass"] is False
    assert report["training_authorized"] is False
