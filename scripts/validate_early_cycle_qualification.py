from __future__ import annotations

import argparse
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from typing import Any


SCHEMA_VERSION = "early-cycle-qualification-v0.2"
MINIMUM_SAMPLE_GATE_ID = "MAIN_LODO_MIN25_V0_20260822"
MINIMUM_SCOREABLE_CELLS = 25
REQUIRED_PREFIXES = frozenset({50, 100})
ALLOWED_ROLES = frozenset(
    {
        "development",
        "few_shot_calibration",
        "locked_confirmation",
        "supplementary",
    }
)

EXPECTED_COLUMNS = (
    "qualification_schema_version",
    "campaign_id",
    "source_family_id",
    "snapshot_id",
    "intended_role",
    "prefix_p",
    "physical_cells_total",
    "prefix_complete_count",
    "prefix_incomplete_count",
    "at_risk_at_landmark_count",
    "not_at_risk_at_landmark_count",
    "observed_l80_after_landmark_count",
    "right_censored_count",
    "outcome_missing_count",
    "other_excluded_after_prefix_count",
    "common_p50_p100_observed_l80_count",
    "excluded_count_by_reason_json",
    "q_ref_rule_id",
    "l80_rule_id",
    "minimum_sample_gate_id",
    "qualification_pass",
    "manifest_sha256",
    "generated_at_utc",
    "gate_executor_id",
)

COUNT_COLUMNS = (
    "physical_cells_total",
    "prefix_complete_count",
    "prefix_incomplete_count",
    "at_risk_at_landmark_count",
    "not_at_risk_at_landmark_count",
    "observed_l80_after_landmark_count",
    "right_censored_count",
    "outcome_missing_count",
    "other_excluded_after_prefix_count",
    "common_p50_p100_observed_l80_count",
)

REQUIRED_TEXT_COLUMNS = (
    "campaign_id",
    "source_family_id",
    "snapshot_id",
    "q_ref_rule_id",
    "l80_rule_id",
    "gate_executor_id",
)

SHA256_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")


def _input_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _cell(raw: dict[str, str], column: str) -> str:
    value = raw.get(column)
    return value if isinstance(value, str) else ""


def _issue(
    code: str,
    message: str,
    *,
    row_number: int | None = None,
    campaign_id: str | None = None,
    snapshot_id: str | None = None,
) -> dict[str, object]:
    result: dict[str, object] = {"code": code, "message": message}
    if row_number is not None:
        result["row_number"] = row_number
    if campaign_id:
        result["campaign_id"] = campaign_id
    if snapshot_id:
        result["snapshot_id"] = snapshot_id
    return result


def _parse_nonnegative_integer(
    value: str,
    *,
    column: str,
    row_number: int,
    issues: list[dict[str, object]],
) -> int | None:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        issues.append(
            _issue(
                "invalid_integer",
                f"{column} must be an integer",
                row_number=row_number,
            )
        )
        return None
    if str(parsed) != value.strip() or parsed < 0:
        issues.append(
            _issue(
                "invalid_nonnegative_integer",
                f"{column} must be a canonical non-negative integer",
                row_number=row_number,
            )
        )
        return None
    return parsed


def _parse_boolean(
    value: str,
    *,
    row_number: int,
    issues: list[dict[str, object]],
) -> bool | None:
    normalized = value.strip().lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    issues.append(
        _issue(
            "invalid_boolean",
            "qualification_pass must be exactly true or false",
            row_number=row_number,
        )
    )
    return None


def _valid_utc_timestamp(value: str) -> bool:
    if not value.endswith("Z"):
        return False
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        return False
    return parsed.utcoffset() is not None and parsed.utcoffset().total_seconds() == 0


def _parse_exclusion_reasons(
    value: str,
    *,
    row_number: int,
    physical_cells_total: int | None,
    issues: list[dict[str, object]],
) -> dict[str, int] | None:
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        issues.append(
            _issue(
                "invalid_exclusion_json",
                "excluded_count_by_reason_json must be valid JSON",
                row_number=row_number,
            )
        )
        return None
    if not isinstance(parsed, dict):
        issues.append(
            _issue(
                "invalid_exclusion_mapping",
                "excluded_count_by_reason_json must be a JSON object",
                row_number=row_number,
            )
        )
        return None
    normalized: dict[str, int] = {}
    for key, count in parsed.items():
        if (
            not isinstance(key, str)
            or not key.strip()
            or isinstance(count, bool)
            or not isinstance(count, int)
            or count < 0
        ):
            issues.append(
                _issue(
                    "invalid_exclusion_entry",
                    "exclusion reasons require non-empty keys and non-negative counts",
                    row_number=row_number,
                )
            )
            return None
        normalized[key] = count
    if physical_cells_total is not None and sum(normalized.values()) > (
        physical_cells_total
    ):
        issues.append(
            _issue(
                "exclusion_count_exceeds_total",
                "sum of exclusion reason counts exceeds physical_cells_total",
                row_number=row_number,
            )
        )
        return None
    return normalized


def _parse_row(
    raw: dict[str, str],
    *,
    row_number: int,
    issues: list[dict[str, object]],
) -> dict[str, Any]:
    parsed: dict[str, Any] = {"row_number": row_number}
    for column in REQUIRED_TEXT_COLUMNS:
        value = _cell(raw, column).strip()
        parsed[column] = value
        if not value:
            issues.append(
                _issue(
                    "missing_required_value",
                    f"{column} must not be blank",
                    row_number=row_number,
                )
            )

    parsed["qualification_schema_version"] = _cell(
        raw, "qualification_schema_version"
    ).strip()
    if parsed["qualification_schema_version"] != SCHEMA_VERSION:
        issues.append(
            _issue(
                "unsupported_schema_version",
                f"qualification_schema_version must be {SCHEMA_VERSION}",
                row_number=row_number,
            )
        )

    role = _cell(raw, "intended_role").strip()
    parsed["intended_role"] = role
    if role not in ALLOWED_ROLES:
        issues.append(
            _issue(
                "invalid_intended_role",
                f"intended_role must be one of {sorted(ALLOWED_ROLES)}",
                row_number=row_number,
            )
        )

    prefix = _parse_nonnegative_integer(
        _cell(raw, "prefix_p"),
        column="prefix_p",
        row_number=row_number,
        issues=issues,
    )
    parsed["prefix_p"] = prefix
    if prefix is not None and prefix not in REQUIRED_PREFIXES:
        issues.append(
            _issue(
                "unsupported_prefix",
                "prefix_p must be 50 or 100 for the main qualification gate",
                row_number=row_number,
            )
        )

    for column in COUNT_COLUMNS:
        parsed[column] = _parse_nonnegative_integer(
            _cell(raw, column),
            column=column,
            row_number=row_number,
            issues=issues,
        )

    parsed["excluded_count_by_reason"] = _parse_exclusion_reasons(
        _cell(raw, "excluded_count_by_reason_json"),
        row_number=row_number,
        physical_cells_total=parsed["physical_cells_total"],
        issues=issues,
    )

    parsed["minimum_sample_gate_id"] = _cell(
        raw, "minimum_sample_gate_id"
    ).strip()
    if parsed["minimum_sample_gate_id"] != MINIMUM_SAMPLE_GATE_ID:
        issues.append(
            _issue(
                "minimum_gate_mismatch",
                f"minimum_sample_gate_id must be {MINIMUM_SAMPLE_GATE_ID}",
                row_number=row_number,
            )
        )

    parsed["qualification_pass"] = _parse_boolean(
        _cell(raw, "qualification_pass"),
        row_number=row_number,
        issues=issues,
    )

    parsed["manifest_sha256"] = _cell(raw, "manifest_sha256").strip().lower()
    if not SHA256_PATTERN.fullmatch(parsed["manifest_sha256"]):
        issues.append(
            _issue(
                "invalid_manifest_sha256",
                "manifest_sha256 must contain exactly 64 hexadecimal characters",
                row_number=row_number,
            )
        )

    parsed["generated_at_utc"] = _cell(raw, "generated_at_utc").strip()
    if not _valid_utc_timestamp(parsed["generated_at_utc"]):
        issues.append(
            _issue(
                "invalid_generated_at_utc",
                "generated_at_utc must be an ISO-8601 UTC timestamp ending in Z",
                row_number=row_number,
            )
        )
    return parsed


def _check_row_conservation(
    row: dict[str, Any],
    issues: list[dict[str, object]],
) -> None:
    required = (
        "physical_cells_total",
        "prefix_complete_count",
        "prefix_incomplete_count",
        "at_risk_at_landmark_count",
        "not_at_risk_at_landmark_count",
        "observed_l80_after_landmark_count",
        "right_censored_count",
        "outcome_missing_count",
        "other_excluded_after_prefix_count",
    )
    if any(row[name] is None for name in required):
        return

    context = {
        "row_number": row["row_number"],
        "campaign_id": row["campaign_id"],
        "snapshot_id": row["snapshot_id"],
    }
    if row["physical_cells_total"] != (
        row["prefix_complete_count"] + row["prefix_incomplete_count"]
    ):
        issues.append(
            _issue(
                "physical_total_conservation_failed",
                "physical total must equal prefix complete plus prefix incomplete",
                **context,
            )
        )
    if row["prefix_complete_count"] != (
        row["at_risk_at_landmark_count"]
        + row["not_at_risk_at_landmark_count"]
        + row["other_excluded_after_prefix_count"]
    ):
        issues.append(
            _issue(
                "prefix_complete_conservation_failed",
                "prefix complete count does not satisfy the frozen conservation rule",
                **context,
            )
        )
    if row["at_risk_at_landmark_count"] != (
        row["observed_l80_after_landmark_count"]
        + row["right_censored_count"]
        + row["outcome_missing_count"]
    ):
        issues.append(
            _issue(
                "at_risk_conservation_failed",
                "at-risk count does not satisfy the frozen conservation rule",
                **context,
            )
        )


def _campaign_snapshot_reports(
    rows: list[dict[str, Any]],
    issues: list[dict[str, object]],
) -> list[dict[str, object]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        key = (row["campaign_id"], row["snapshot_id"])
        grouped.setdefault(key, []).append(row)

    reports: list[dict[str, object]] = []
    for (campaign_id, snapshot_id), group_rows in sorted(grouped.items()):
        prefixes = [row["prefix_p"] for row in group_rows if row["prefix_p"]]
        duplicate_prefixes = sorted(
            {prefix for prefix in prefixes if prefixes.count(prefix) > 1}
        )
        if duplicate_prefixes:
            issues.append(
                _issue(
                    "duplicate_campaign_snapshot_prefix",
                    f"duplicate prefixes found: {duplicate_prefixes}",
                    campaign_id=campaign_id,
                    snapshot_id=snapshot_id,
                )
            )

        stable_fields = (
            "source_family_id",
            "intended_role",
            "common_p50_p100_observed_l80_count",
            "minimum_sample_gate_id",
            "qualification_pass",
            "manifest_sha256",
        )
        for field in stable_fields:
            values = {row[field] for row in group_rows}
            if len(values) > 1:
                issues.append(
                    _issue(
                        "campaign_snapshot_field_mismatch",
                        f"{field} must be identical across prefix rows",
                        campaign_id=campaign_id,
                        snapshot_id=snapshot_id,
                    )
                )

        common_counts = {
            row["common_p50_p100_observed_l80_count"]
            for row in group_rows
            if row["common_p50_p100_observed_l80_count"] is not None
        }
        common_count = next(iter(common_counts)) if len(common_counts) == 1 else None
        observed_counts = [
            row["observed_l80_after_landmark_count"]
            for row in group_rows
            if row["observed_l80_after_landmark_count"] is not None
        ]
        if (
            common_count is not None
            and observed_counts
            and common_count > min(observed_counts)
        ):
            issues.append(
                _issue(
                    "common_cohort_exceeds_prefix_cohort",
                    "common p50/p100 count cannot exceed either prefix observed count",
                    campaign_id=campaign_id,
                    snapshot_id=snapshot_id,
                )
            )

        prefix_set = {prefix for prefix in prefixes if prefix in REQUIRED_PREFIXES}
        missing_prefixes = sorted(REQUIRED_PREFIXES - prefix_set)
        per_prefix_gate = all(
            row["at_risk_at_landmark_count"] is not None
            and row["observed_l80_after_landmark_count"] is not None
            and row["at_risk_at_landmark_count"] >= MINIMUM_SCOREABLE_CELLS
            and row["observed_l80_after_landmark_count"]
            >= MINIMUM_SCOREABLE_CELLS
            for row in group_rows
            if row["prefix_p"] in REQUIRED_PREFIXES
        )
        count_gate_pass = (
            not missing_prefixes
            and not duplicate_prefixes
            and per_prefix_gate
            and common_count is not None
            and common_count >= MINIMUM_SCOREABLE_CELLS
        )

        declared_values = {
            row["qualification_pass"]
            for row in group_rows
            if row["qualification_pass"] is not None
        }
        declared_pass = (
            next(iter(declared_values)) if len(declared_values) == 1 else None
        )
        if declared_pass is True and not count_gate_pass:
            issues.append(
                _issue(
                    "declared_pass_below_frozen_count_gate",
                    "qualification_pass cannot be true below the frozen count gate",
                    campaign_id=campaign_id,
                    snapshot_id=snapshot_id,
                )
            )

        blocking_reasons: list[str] = []
        if missing_prefixes:
            blocking_reasons.append(f"missing_prefixes:{missing_prefixes}")
        if not per_prefix_gate:
            blocking_reasons.append("per_prefix_minimum_25_not_met")
        if common_count is None:
            blocking_reasons.append("common_cohort_count_unavailable")
        elif common_count < MINIMUM_SCOREABLE_CELLS:
            blocking_reasons.append("common_cohort_minimum_25_not_met")
        if declared_pass is not True:
            blocking_reasons.append("gate_executor_did_not_declare_qualification_pass")

        reports.append(
            {
                "campaign_id": campaign_id,
                "source_family_id": group_rows[0]["source_family_id"],
                "snapshot_id": snapshot_id,
                "intended_role": group_rows[0]["intended_role"],
                "prefixes_present": sorted(prefix_set),
                "missing_prefixes": missing_prefixes,
                "common_p50_p100_observed_l80_count": common_count,
                "count_gate_pass": count_gate_pass,
                "gate_executor_declared_qualification_pass": declared_pass,
                "blocking_reasons": blocking_reasons,
            }
        )
    return reports


def validate_qualification_summary(path: Path) -> dict[str, object]:
    input_path = path.resolve()
    input_hash = _input_sha256(input_path)
    issues: list[dict[str, object]] = []
    with input_path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        header = tuple(reader.fieldnames or ())
        if header != EXPECTED_COLUMNS:
            return {
                "schema_version": SCHEMA_VERSION,
                "status": "invalid",
                "input_path": str(input_path),
                "input_sha256": input_hash,
                "reads_individual_outcomes": False,
                "training_authorized": False,
                "formal_lodo_authorized": False,
                "confirmation_scoring_authorized": False,
                "rows_checked": 0,
                "campaign_snapshots": [],
                "issues": [
                    _issue(
                        "header_mismatch",
                        "CSV header does not exactly match the frozen schema",
                    )
                ],
                "expected_columns": list(EXPECTED_COLUMNS),
                "observed_columns": list(header),
            }
        raw_rows = list(reader)

    rows: list[dict[str, Any]] = []
    for row_number, raw in enumerate(raw_rows, start=2):
        parsed = _parse_row(raw, row_number=row_number, issues=issues)
        _check_row_conservation(parsed, issues)
        rows.append(parsed)

    reports = _campaign_snapshot_reports(rows, issues)
    all_count_gates_pass = bool(reports) and all(
        bool(report["count_gate_pass"]) for report in reports
    )
    all_executor_pass = bool(reports) and all(
        report["gate_executor_declared_qualification_pass"] is True
        for report in reports
    )
    if issues:
        status = "invalid"
    elif not reports:
        status = "blocked_no_rows"
    elif all_count_gates_pass and all_executor_pass:
        status = "declared_qualified_pending_train_policy_gate"
    elif all_count_gates_pass:
        status = "count_gate_ready_but_executor_blocked"
    else:
        status = "blocked_as_designed"

    return {
        "schema_version": SCHEMA_VERSION,
        "minimum_sample_gate_id": MINIMUM_SAMPLE_GATE_ID,
        "minimum_scoreable_cells": MINIMUM_SCOREABLE_CELLS,
        "status": status,
        "input_path": str(input_path),
        "input_sha256": input_hash,
        "reads_individual_outcomes": False,
        "training_authorized": False,
        "formal_lodo_authorized": False,
        "confirmation_scoring_authorized": False,
        "rows_checked": len(rows),
        "campaign_snapshots": reports,
        "all_count_gates_pass": all_count_gates_pass,
        "all_gate_executor_declarations_pass": all_executor_pass,
        "issues": issues,
    }


def _write_report(report: dict[str, object], output: Path, overwrite: bool) -> None:
    if output.exists() and not overwrite:
        raise FileExistsError(f"refusing to overwrite existing report: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Validate aggregate early-cycle qualification summaries without "
            "reading per-cell measurements or outcomes"
        )
    )
    parser.add_argument("summary", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument(
        "--require-count-gate",
        action="store_true",
        help="Return a failing exit status unless every campaign passes the count gate",
    )
    args = parser.parse_args()

    try:
        report = validate_qualification_summary(args.summary)
        if args.output:
            _write_report(report, args.output, args.overwrite)
    except (OSError, UnicodeError, csv.Error, FileExistsError) as exc:
        print(
            json.dumps(
                {
                    "status": "invalid",
                    "error": str(exc),
                    "training_authorized": False,
                },
                ensure_ascii=False,
            )
        )
        return 1

    print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    if report["status"] == "invalid":
        return 1
    if args.require_count_gate and not report["all_count_gates_pass"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
