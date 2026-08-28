from __future__ import annotations

import argparse
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from typing import Any


PACKAGE_SCHEMA_VERSION = "confirmation-prefix-v0.4"
FEATURE_SCHEMA_VERSION = "confirmation-feature-schema-v0.1"
MINIMUM_SAMPLE_GATE_ID = "MAIN_LODO_MIN25_V0_20260822"
MINIMUM_CONFIRMATION_CELLS = 25
PREFIX_FILES = {50: "prefix_p050.csv", 100: "prefix_p100.csv"}
CONTENT_FILES = frozenset({"feature_schema.json", *PREFIX_FILES.values()})
HASHED_FILES = frozenset({"package_manifest.json", *CONTENT_FILES})
REQUIRED_FILES = frozenset({*HASHED_FILES, "hashes.sha256"})

MANIFEST_FIELDS = frozenset(
    {
        "package_schema_version",
        "package_id",
        "role_lock_id",
        "campaign_id",
        "source_family_id",
        "snapshot_id",
        "snapshot_sha256_or_md5",
        "minimum_sample_gate_id",
        "qualification_summary_sha256",
        "rights_record_id",
        "crosswalk_sha256",
        "prefix_definition",
        "feature_schema_id",
        "opaque_id_namespace",
        "physical_cell_count",
        "prefix_p50_row_count",
        "prefix_p100_row_count",
        "prefix_p50_cell_count",
        "prefix_p100_cell_count",
        "common_opaque_cell_count",
        "created_at_utc",
        "created_at_asia_shanghai",
        "gate_executor_id",
        "custody_mode",
        "generator_artifact_sha256",
        "environment_lock_sha256",
        "opaque_id_map_sha256",
        "access_log_sha256",
        "all_file_sha256",
        "access_exposure_record_ids",
        "release_gate_assertions",
    }
)

FEATURE_SCHEMA_FIELDS = frozenset(
    {
        "feature_schema_version",
        "feature_schema_id",
        "file_format",
        "encoding",
        "layout",
        "source_only_transform_fit",
        "target_batch_statistics_included",
        "columns",
    }
)
COLUMN_SCHEMA_FIELDS = frozenset(
    {"name", "dtype", "unit", "role", "source_time_scope"}
)

REQUIRED_ASSERTIONS = frozenset(
    {
        "campaign_family_crosswalk_frozen",
        "rights_record_verified",
        "qualification_gate_passed",
        "access_exposure_record_frozen",
        "source_only_transforms",
        "no_individual_outcomes_in_package",
        "p50_generated_with_direct_read_cap",
        "p100_generated_with_direct_read_cap",
    }
)

ALLOWED_DTYPES = frozenset({"string", "integer", "float", "boolean"})
ALLOWED_ROLES = frozenset(
    {"identifier", "index", "prefix_marker", "feature", "quality", "metadata"}
)
ALLOWED_TIME_SCOPES = frozenset(
    {"identifier", "at_cycle", "at_or_before_cycle", "static_known_at_landmark"}
)

SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
SNAPSHOT_HASH_PATTERN = re.compile(r"^(?:[0-9a-f]{32}|[0-9a-f]{64})$")
OPAQUE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
FORBIDDEN_COLUMN_PATTERN = re.compile(
    r"(?:^|_)(?:"
    r"raw_id|original_id|raw_cell_id|original_cell_id|source_cell_id|"
    r"path|file_path|source_path|filename|file_size|row_count|"
    r"l80|eol|life_label|lifetime|cycle_life|remaining_life|rul|"
    r"total_cycles?|last_cycle|max_cycle|trajectory_length|sequence_length|"
    r"full_trajectory|post_prefix|after_prefix|future|"
    r"final_capacity|end_capacity|min_capacity|"
    r"censor(?:ed|ing)?|event_time|followup_end|outcome"
    r")(?:_|$)",
    re.IGNORECASE,
)


def _issue(code: str, message: str, **context: object) -> dict[str, object]:
    result: dict[str, object] = {"code": code, "message": message}
    result.update({key: value for key, value in context.items() if value is not None})
    return result


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_json(
    path: Path,
    *,
    label: str,
    issues: list[dict[str, object]],
) -> dict[str, Any] | None:
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        issues.append(_issue("invalid_json", f"{label} is not valid UTF-8 JSON: {exc}"))
        return None
    if not isinstance(parsed, dict):
        issues.append(_issue("invalid_json_root", f"{label} must contain a JSON object"))
        return None
    return parsed


def _check_exact_fields(
    parsed: dict[str, Any],
    expected: frozenset[str],
    *,
    label: str,
    issues: list[dict[str, object]],
) -> None:
    observed = frozenset(parsed)
    missing = sorted(expected - observed)
    extra = sorted(observed - expected)
    if missing or extra:
        issues.append(
            _issue(
                "json_field_mismatch",
                f"{label} fields do not match the frozen schema",
                missing=missing,
                extra=extra,
            )
        )


def _valid_timestamp(value: object, *, expected_offset: str) -> bool:
    if not isinstance(value, str) or not value.endswith(expected_offset):
        return False
    normalized = value[:-1] + "+00:00" if expected_offset == "Z" else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return False
    offset = parsed.utcoffset()
    if offset is None:
        return False
    expected_seconds = 0 if expected_offset == "Z" else 8 * 60 * 60
    return offset.total_seconds() == expected_seconds


def _canonical_positive_integer(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return None
    return value


def _nonempty_text(value: object) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    return value.strip()


def _check_hex_field(
    manifest: dict[str, Any],
    field: str,
    pattern: re.Pattern[str],
    issues: list[dict[str, object]],
) -> None:
    value = manifest.get(field)
    if not isinstance(value, str) or not pattern.fullmatch(value.lower()):
        issues.append(_issue("invalid_hash", f"{field} has an invalid hash value"))


def _validate_manifest(
    manifest: dict[str, Any],
    *,
    package_dir: Path,
    issues: list[dict[str, object]],
) -> None:
    _check_exact_fields(
        manifest,
        MANIFEST_FIELDS,
        label="package_manifest.json",
        issues=issues,
    )
    if manifest.get("package_schema_version") != PACKAGE_SCHEMA_VERSION:
        issues.append(
            _issue(
                "unsupported_package_schema",
                f"package_schema_version must be {PACKAGE_SCHEMA_VERSION}",
            )
        )

    text_fields = (
        "package_id",
        "role_lock_id",
        "campaign_id",
        "source_family_id",
        "snapshot_id",
        "rights_record_id",
        "feature_schema_id",
        "opaque_id_namespace",
        "gate_executor_id",
    )
    for field in text_fields:
        if _nonempty_text(manifest.get(field)) is None:
            issues.append(_issue("missing_manifest_value", f"{field} must not be blank"))

    if manifest.get("custody_mode") not in {
        "process_sealed_same_path",
        "external_custodian",
    }:
        issues.append(
            _issue(
                "invalid_custody_mode",
                "custody_mode must be process_sealed_same_path or external_custodian",
            )
        )

    package_id = manifest.get("package_id")
    if isinstance(package_id, str) and package_dir.name != f"confirmation_prefix_{package_id}":
        issues.append(
            _issue(
                "package_directory_mismatch",
                "directory name must be confirmation_prefix_<package_id>",
            )
        )

    _check_hex_field(
        manifest,
        "snapshot_sha256_or_md5",
        SNAPSHOT_HASH_PATTERN,
        issues,
    )
    for field in (
        "qualification_summary_sha256",
        "crosswalk_sha256",
        "generator_artifact_sha256",
        "environment_lock_sha256",
        "opaque_id_map_sha256",
        "access_log_sha256",
    ):
        _check_hex_field(manifest, field, SHA256_PATTERN, issues)

    if manifest.get("minimum_sample_gate_id") != MINIMUM_SAMPLE_GATE_ID:
        issues.append(
            _issue(
                "minimum_gate_mismatch",
                f"minimum_sample_gate_id must be {MINIMUM_SAMPLE_GATE_ID}",
            )
        )

    for field in (
        "physical_cell_count",
        "prefix_p50_row_count",
        "prefix_p100_row_count",
        "prefix_p50_cell_count",
        "prefix_p100_cell_count",
        "common_opaque_cell_count",
    ):
        if _canonical_positive_integer(manifest.get(field)) is None:
            issues.append(
                _issue("invalid_manifest_count", f"{field} must be a positive integer")
            )

    if not _valid_timestamp(manifest.get("created_at_utc"), expected_offset="Z"):
        issues.append(
            _issue(
                "invalid_created_at_utc",
                "created_at_utc must be an ISO-8601 UTC timestamp ending in Z",
            )
        )
    if not _valid_timestamp(
        manifest.get("created_at_asia_shanghai"), expected_offset="+08:00"
    ):
        issues.append(
            _issue(
                "invalid_created_at_asia_shanghai",
                "created_at_asia_shanghai must be ISO-8601 with +08:00 offset",
            )
        )

    expected_definition = {
        "p50": "cycles_1_through_50",
        "p100": "cycles_1_through_100",
        "p50_generation_mode": "direct_read_cap_50",
        "p100_generation_mode": "direct_read_cap_100",
    }
    if manifest.get("prefix_definition") != expected_definition:
        issues.append(
            _issue(
                "prefix_definition_mismatch",
                "prefix_definition must equal the frozen direct-read definitions",
            )
        )

    declarations = manifest.get("access_exposure_record_ids")
    if (
        not isinstance(declarations, list)
        or len(declarations) < 1
        or len(set(declarations)) != len(declarations)
        or any(_nonempty_text(value) is None for value in declarations)
    ):
        issues.append(
            _issue(
                "invalid_access_exposure_records",
                "at least one unique non-empty access/exposure record ID is required",
            )
        )

    assertions = manifest.get("release_gate_assertions")
    if not isinstance(assertions, dict) or frozenset(assertions) != REQUIRED_ASSERTIONS:
        issues.append(
            _issue(
                "release_assertion_schema_mismatch",
                "release_gate_assertions must exactly match the frozen assertion set",
            )
        )
    elif any(assertions[name] is not True for name in REQUIRED_ASSERTIONS):
        issues.append(
            _issue(
                "release_gate_assertion_false",
                "every release-gate assertion must be exactly true",
            )
        )


def _validate_feature_schema(
    schema: dict[str, Any],
    *,
    manifest: dict[str, Any],
    issues: list[dict[str, object]],
) -> tuple[str, ...]:
    _check_exact_fields(
        schema,
        FEATURE_SCHEMA_FIELDS,
        label="feature_schema.json",
        issues=issues,
    )
    if schema.get("feature_schema_version") != FEATURE_SCHEMA_VERSION:
        issues.append(
            _issue(
                "unsupported_feature_schema",
                f"feature_schema_version must be {FEATURE_SCHEMA_VERSION}",
            )
        )
    if schema.get("feature_schema_id") != manifest.get("feature_schema_id"):
        issues.append(
            _issue(
                "feature_schema_id_mismatch",
                "feature_schema_id must match package_manifest.json",
            )
        )
    expected_values = {
        "file_format": "csv",
        "encoding": "utf-8",
        "layout": "long_one_row_per_cell_cycle",
        "source_only_transform_fit": True,
        "target_batch_statistics_included": False,
    }
    for field, expected in expected_values.items():
        if schema.get(field) != expected:
            issues.append(
                _issue(
                    "feature_schema_value_mismatch",
                    f"{field} must equal {expected!r}",
                )
            )

    columns = schema.get("columns")
    if not isinstance(columns, list) or not columns:
        issues.append(_issue("invalid_columns", "columns must be a non-empty list"))
        return ()

    names: list[str] = []
    by_name: dict[str, dict[str, Any]] = {}
    for index, column in enumerate(columns):
        if not isinstance(column, dict):
            issues.append(
                _issue("invalid_column_schema", "each column entry must be an object", index=index)
            )
            continue
        _check_exact_fields(
            column,
            COLUMN_SCHEMA_FIELDS,
            label=f"columns[{index}]",
            issues=issues,
        )
        name = column.get("name")
        if not isinstance(name, str) or not name.strip():
            issues.append(
                _issue("invalid_column_name", "column name must be non-empty", index=index)
            )
            continue
        name = name.strip()
        names.append(name)
        by_name[name] = column
        if FORBIDDEN_COLUMN_PATTERN.search(name):
            issues.append(
                _issue(
                    "forbidden_column_name",
                    "column name matches a frozen outcome or side-channel pattern",
                    column=name,
                )
            )
        if column.get("dtype") not in ALLOWED_DTYPES:
            issues.append(
                _issue("invalid_column_dtype", "unsupported dtype", column=name)
            )
        if column.get("role") not in ALLOWED_ROLES:
            issues.append(_issue("invalid_column_role", "unsupported role", column=name))
        if column.get("source_time_scope") not in ALLOWED_TIME_SCOPES:
            issues.append(
                _issue("invalid_time_scope", "unsupported source_time_scope", column=name)
            )
        unit = column.get("unit")
        if unit is not None and not isinstance(unit, str):
            issues.append(
                _issue("invalid_column_unit", "unit must be a string or null", column=name)
            )

    if len(names) != len(set(names)):
        issues.append(_issue("duplicate_column_name", "feature column names must be unique"))

    required_specs = {
        "opaque_cell_id": ("string", "identifier", "identifier"),
        "cycle_index": ("integer", "index", "at_cycle"),
        "prefix_p": ("integer", "prefix_marker", "at_or_before_cycle"),
    }
    for name, (dtype, role, scope) in required_specs.items():
        column = by_name.get(name)
        if column is None:
            issues.append(_issue("missing_required_column", f"missing required column {name}"))
            continue
        if (
            column.get("dtype") != dtype
            or column.get("role") != role
            or column.get("source_time_scope") != scope
        ):
            issues.append(
                _issue(
                    "required_column_schema_mismatch",
                    f"{name} does not match its frozen dtype/role/time scope",
                )
            )

    for name, column in by_name.items():
        if name in required_specs:
            continue
        if column.get("source_time_scope") == "identifier":
            issues.append(
                _issue(
                    "unexpected_identifier_scope",
                    "only opaque_cell_id may use identifier time scope",
                    column=name,
                )
            )
    return tuple(names)


def _parse_positive_csv_integer(
    value: str,
    *,
    column: str,
    filename: str,
    row_number: int,
    issues: list[dict[str, object]],
) -> int | None:
    try:
        parsed = int(value)
    except ValueError:
        parsed = -1
    if parsed <= 0 or str(parsed) != value.strip():
        issues.append(
            _issue(
                "invalid_csv_integer",
                f"{column} must be a canonical positive integer",
                filename=filename,
                row_number=row_number,
            )
        )
        return None
    return parsed


def _validate_prefix_csv(
    path: Path,
    *,
    prefix: int,
    expected_columns: tuple[str, ...],
    issues: list[dict[str, object]],
) -> dict[str, object]:
    filename = path.name
    row_count = 0
    cycles_by_cell: dict[str, set[int]] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        observed_header = tuple(reader.fieldnames or ())
        if observed_header != expected_columns:
            issues.append(
                _issue(
                    "prefix_header_mismatch",
                    "prefix CSV header must exactly match feature_schema.json order",
                    filename=filename,
                    expected=list(expected_columns),
                    observed=list(observed_header),
                )
            )
        for row_number, row in enumerate(reader, start=2):
            row_count += 1
            opaque_id = (row.get("opaque_cell_id") or "").strip()
            if not OPAQUE_ID_PATTERN.fullmatch(opaque_id):
                issues.append(
                    _issue(
                        "invalid_opaque_cell_id",
                        "opaque_cell_id must use the frozen opaque identifier syntax",
                        filename=filename,
                        row_number=row_number,
                    )
                )
                continue
            cycle = _parse_positive_csv_integer(
                row.get("cycle_index") or "",
                column="cycle_index",
                filename=filename,
                row_number=row_number,
                issues=issues,
            )
            declared_prefix = _parse_positive_csv_integer(
                row.get("prefix_p") or "",
                column="prefix_p",
                filename=filename,
                row_number=row_number,
                issues=issues,
            )
            if declared_prefix is not None and declared_prefix != prefix:
                issues.append(
                    _issue(
                        "prefix_marker_mismatch",
                        f"prefix_p must be {prefix} in {filename}",
                        filename=filename,
                        row_number=row_number,
                    )
                )
            if cycle is None:
                continue
            if cycle > prefix:
                issues.append(
                    _issue(
                        "post_prefix_cycle_detected",
                        "cycle_index exceeds the file prefix cap",
                        filename=filename,
                        row_number=row_number,
                        opaque_cell_id=opaque_id,
                        cycle_index=cycle,
                    )
                )
            cell_cycles = cycles_by_cell.setdefault(opaque_id, set())
            if cycle in cell_cycles:
                issues.append(
                    _issue(
                        "duplicate_cell_cycle",
                        "opaque_cell_id and cycle_index must be unique",
                        filename=filename,
                        row_number=row_number,
                        opaque_cell_id=opaque_id,
                        cycle_index=cycle,
                    )
                )
            cell_cycles.add(cycle)

    expected_cycles = set(range(1, prefix + 1))
    incomplete_ids = sorted(
        opaque_id
        for opaque_id, observed_cycles in cycles_by_cell.items()
        if observed_cycles != expected_cycles
    )
    if incomplete_ids:
        issues.append(
            _issue(
                "incomplete_prefix_grid",
                "each opaque cell must contain exactly cycles 1 through prefix_p",
                filename=filename,
                affected_cell_count=len(incomplete_ids),
                example_opaque_ids=incomplete_ids[:5],
            )
        )
    return {
        "filename": filename,
        "prefix_p": prefix,
        "row_count": row_count,
        "cell_count": len(cycles_by_cell),
        "opaque_ids": frozenset(cycles_by_cell),
    }


def _parse_hash_file(
    path: Path, issues: list[dict[str, object]]
) -> dict[str, str]:
    entries: dict[str, str] = {}
    pattern = re.compile(r"^([0-9a-fA-F]{64})\s+[*]?([^\\/]+)$")
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        issues.append(_issue("invalid_hash_file", f"cannot read hashes.sha256: {exc}"))
        return entries
    for line_number, line in enumerate(lines, start=1):
        match = pattern.fullmatch(line.strip())
        if match is None:
            issues.append(
                _issue(
                    "invalid_hash_line",
                    "hashes.sha256 line must contain SHA-256 and a package-local filename",
                    line_number=line_number,
                )
            )
            continue
        digest, filename = match.groups()
        if filename in entries:
            issues.append(
                _issue(
                    "duplicate_hash_entry",
                    "hashes.sha256 contains a duplicate filename",
                    filename=filename,
                )
            )
        entries[filename] = digest.lower()
    if frozenset(entries) != HASHED_FILES:
        issues.append(
            _issue(
                "hash_inventory_mismatch",
                "hashes.sha256 must cover exactly the frozen hashed files",
                missing=sorted(HASHED_FILES - frozenset(entries)),
                extra=sorted(frozenset(entries) - HASHED_FILES),
            )
        )
    return entries


def _base_report(package_dir: Path) -> dict[str, object]:
    return {
        "package_schema_version": PACKAGE_SCHEMA_VERSION,
        "status": "invalid",
        "package_path": str(package_dir.resolve()),
        "machine_package_valid": False,
        "individual_outcome_access_intended": False,
        "training_authorized": False,
        "confirmation_prefix_release_authorized": False,
        "confirmation_scoring_authorized": False,
        "human_governance_gate_required": False,
        "release_policy_gate_required": True,
        "prefix_files": [],
        "issues": [],
    }


def validate_confirmation_prefix_package(package_dir: Path) -> dict[str, object]:
    requested_path = package_dir
    package_dir = package_dir.resolve()
    report = _base_report(package_dir)
    issues: list[dict[str, object]] = report["issues"]  # type: ignore[assignment]

    if requested_path.is_symlink():
        issues.append(
            _issue("symlink_forbidden", "package directory must not be a symbolic link")
        )
        return report

    if not package_dir.is_dir():
        issues.append(_issue("not_a_directory", "package path must be a directory"))
        return report

    entries = list(package_dir.iterdir())
    symlinks = sorted(entry.name for entry in entries if entry.is_symlink())
    if symlinks:
        issues.append(
            _issue(
                "symlink_forbidden",
                "package entries must not be symbolic links",
                entries=symlinks,
            )
        )
        return report

    observed_names = frozenset(entry.name for entry in entries)
    if observed_names != REQUIRED_FILES:
        issues.append(
            _issue(
                "package_inventory_mismatch",
                "package must contain exactly the frozen file inventory",
                missing=sorted(REQUIRED_FILES - observed_names),
                extra=sorted(observed_names - REQUIRED_FILES),
            )
        )
    if any(not entry.is_file() for entry in entries):
        issues.append(_issue("non_file_entry", "every package entry must be a regular file"))
    if not REQUIRED_FILES.issubset(observed_names):
        return report

    manifest = _load_json(
        package_dir / "package_manifest.json",
        label="package_manifest.json",
        issues=issues,
    )
    feature_schema = _load_json(
        package_dir / "feature_schema.json",
        label="feature_schema.json",
        issues=issues,
    )
    if manifest is None or feature_schema is None:
        return report

    _validate_manifest(manifest, package_dir=package_dir, issues=issues)
    columns = _validate_feature_schema(
        feature_schema,
        manifest=manifest,
        issues=issues,
    )
    if not columns:
        return report

    prefix_reports: list[dict[str, object]] = []
    try:
        for prefix, filename in PREFIX_FILES.items():
            prefix_reports.append(
                _validate_prefix_csv(
                    package_dir / filename,
                    prefix=prefix,
                    expected_columns=columns,
                    issues=issues,
                )
            )
    except (OSError, UnicodeError, csv.Error) as exc:
        issues.append(_issue("prefix_read_error", f"cannot validate prefix CSV: {exc}"))
        return report

    report["prefix_files"] = [
        {key: value for key, value in item.items() if key != "opaque_ids"}
        for item in prefix_reports
    ]
    by_prefix = {int(item["prefix_p"]): item for item in prefix_reports}
    ids_50 = by_prefix[50]["opaque_ids"]
    ids_100 = by_prefix[100]["opaque_ids"]
    if not isinstance(ids_50, frozenset) or not isinstance(ids_100, frozenset):
        issues.append(_issue("internal_id_set_error", "opaque ID sets were not constructed"))
        return report
    common_count = len(ids_50 & ids_100)
    union_count = len(ids_50 | ids_100)

    count_checks = {
        "physical_cell_count": union_count,
        "prefix_p50_row_count": by_prefix[50]["row_count"],
        "prefix_p100_row_count": by_prefix[100]["row_count"],
        "prefix_p50_cell_count": by_prefix[50]["cell_count"],
        "prefix_p100_cell_count": by_prefix[100]["cell_count"],
        "common_opaque_cell_count": common_count,
    }
    for field, observed in count_checks.items():
        if manifest.get(field) != observed:
            issues.append(
                _issue(
                    "manifest_count_mismatch",
                    f"{field} does not match the prefix files",
                    declared=manifest.get(field),
                    observed=observed,
                )
            )
    if common_count < MINIMUM_CONFIRMATION_CELLS:
        issues.append(
            _issue(
                "common_confirmation_cohort_below_gate",
                f"common opaque-cell cohort must contain at least {MINIMUM_CONFIRMATION_CELLS}",
                observed=common_count,
            )
        )

    hash_entries = _parse_hash_file(package_dir / "hashes.sha256", issues)
    actual_hashes = {name: _sha256(package_dir / name) for name in HASHED_FILES}
    for filename, actual in actual_hashes.items():
        if hash_entries.get(filename) != actual:
            issues.append(
                _issue(
                    "hash_mismatch",
                    "file content does not match hashes.sha256",
                    filename=filename,
                )
            )

    manifest_hashes = manifest.get("all_file_sha256")
    if not isinstance(manifest_hashes, dict) or frozenset(manifest_hashes) != CONTENT_FILES:
        issues.append(
            _issue(
                "manifest_hash_inventory_mismatch",
                "all_file_sha256 must cover exactly feature_schema and both prefix files",
            )
        )
    else:
        for filename in CONTENT_FILES:
            declared = manifest_hashes.get(filename)
            if declared != actual_hashes[filename]:
                issues.append(
                    _issue(
                        "manifest_hash_mismatch",
                        "all_file_sha256 does not match package content",
                        filename=filename,
                    )
                )

    if issues:
        report["status"] = "invalid"
    else:
        report["status"] = "valid_pending_release_policy_gate"
        report["machine_package_valid"] = True
    return report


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
            "Fail-closed validation of a confirmation prefix package without "
            "reading post-prefix trajectories or outcome labels"
        )
    )
    parser.add_argument("package_dir", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    try:
        report = validate_confirmation_prefix_package(args.package_dir)
        if args.output:
            _write_report(report, args.output, args.overwrite)
    except (OSError, UnicodeError, csv.Error, FileExistsError) as exc:
        print(
            json.dumps(
                {
                    "status": "invalid",
                    "error": str(exc),
                    "confirmation_prefix_release_authorized": False,
                    "confirmation_scoring_authorized": False,
                },
                ensure_ascii=False,
            )
        )
        return 1

    print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    return 0 if report["machine_package_valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
