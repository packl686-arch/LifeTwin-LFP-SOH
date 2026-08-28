from __future__ import annotations

import csv
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Mapping, Sequence

from lifetwin.data.integrity import canonical_json_sha256


DEVELOPMENT_PACKAGE_SCHEMA_VERSION = "lifetwin-development-release-v0.1"
DEVELOPMENT_RELEASE_PLAN_SCHEMA_VERSION = "lifetwin.development_release_plan.v0.1"
TRAIN_AUTHORIZATION_SCHEMA_VERSION = "lifetwin.train_authorization.v0.1"
MAIN_LANDMARKS = (50, 100)
LABEL_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "snapshot_id",
    "physical_cell_id",
    "prefix_p",
    "event_observed",
    "is_right_censored",
    "l80_cycle",
    "followup_cycle",
    "time_to_event_or_censor",
    "l80_threshold",
    "q_ref_rule_id",
    "l80_rule_id",
)
REQUIRED_PREFIX_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "snapshot_id",
    "physical_cell_id",
    "cycle_index",
    "prefix_p",
)
PREFIX_FILENAMES = {50: "prefix_p050.csv", 100: "prefix_p100.csv"}
LABEL_FILENAMES = {50: "labels_p050.csv", 100: "labels_p100.csv"}
CONTENT_FILENAMES = (
    "feature_schema.json",
    "label_schema.json",
    "prefix_p050.csv",
    "prefix_p100.csv",
    "labels_p050.csv",
    "labels_p100.csv",
)
HASHED_FILENAMES = (*CONTENT_FILENAMES, "package_manifest.json")
REQUIRED_FILENAMES = frozenset((*HASHED_FILENAMES, "hashes.sha256"))
FORBIDDEN_PREFIX_COLUMN = re.compile(
    r"(?:^|_)(?:l80|eol|life|lifetime|rul|event|censor|followup|outcome|"
    r"total_cycles?|last_cycle|max_cycle|future|post_prefix)(?:_|$)",
    re.IGNORECASE,
)


class DevelopmentReleaseError(ValueError):
    """Raised when an authorized development release fails closed."""


@dataclass(frozen=True)
class DevelopmentLandmarkRelease:
    prefix_p: int
    prefix_columns: tuple[str, ...]
    prefix_rows: tuple[Mapping[str, object], ...]
    label_rows: tuple[Mapping[str, object], ...]


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_file(path: str | Path) -> str:
    """Return a streamed SHA-256 digest for a regular project artifact."""

    candidate = Path(path)
    if not candidate.is_file() or candidate.is_symlink():
        raise DevelopmentReleaseError(
            f"planned artifact is not a regular file: {candidate.name}"
        )
    return _sha256_file(candidate)


def generator_bundle_receipt(
    generator_files: Mapping[str, str | Path],
) -> dict[str, object]:
    """Hash every executable input that a campaign plan freezes."""

    if not generator_files:
        raise DevelopmentReleaseError("generator file inventory cannot be empty")
    normalized: dict[str, str] = {}
    for role, path in sorted(generator_files.items()):
        normalized_role = _nonempty(role, context="generator file role")
        if normalized_role in normalized:
            raise DevelopmentReleaseError("duplicate generator file role")
        normalized[normalized_role] = sha256_file(path)
    return {
        "generator_files_sha256": normalized,
        "generator_bundle_sha256": canonical_json_sha256(normalized),
    }


def load_development_release_plan(
    plan_artifact: str | Path,
    *,
    campaign_id: str,
    generator_files: Mapping[str, str | Path],
) -> dict[str, object]:
    """Verify the frozen release plan and one campaign's executable bundle."""

    path = Path(plan_artifact)
    plan_file_sha256 = sha256_file(path)
    plan = json.loads(path.read_text(encoding="utf-8"))
    expected_fields = {
        "schema_version",
        "plan_id",
        "generated_at_utc",
        "frozen_before_train_authorization",
        "landmarks",
        "package_inventory",
        "campaigns",
        "authorization_contract",
        "policy",
        "plan_content_sha256",
    }
    if set(plan) != expected_fields:
        raise DevelopmentReleaseError("development release plan fields changed")
    payload = dict(plan)
    content_sha256 = payload.pop("plan_content_sha256")
    if not isinstance(content_sha256, str) or (
        canonical_json_sha256(payload) != content_sha256
    ):
        raise DevelopmentReleaseError("development release plan hash changed")
    if plan["schema_version"] != DEVELOPMENT_RELEASE_PLAN_SCHEMA_VERSION:
        raise DevelopmentReleaseError("development release plan schema changed")
    if plan["frozen_before_train_authorization"] is not True:
        raise DevelopmentReleaseError("development release plan was not pre-frozen")
    if plan["landmarks"] != list(MAIN_LANDMARKS):
        raise DevelopmentReleaseError("development release landmarks changed")
    package_inventory = plan["package_inventory"]
    if (
        not isinstance(package_inventory, list)
        or len(package_inventory) != len(REQUIRED_FILENAMES)
        or set(package_inventory) != REQUIRED_FILENAMES
    ):
        raise DevelopmentReleaseError("development package inventory changed")
    campaigns = plan["campaigns"]
    if not isinstance(campaigns, list):
        raise DevelopmentReleaseError("development campaign plan must be a list")
    matches = [
        item
        for item in campaigns
        if isinstance(item, dict) and item.get("campaign_id") == campaign_id
    ]
    if len(matches) != 1:
        raise DevelopmentReleaseError("campaign is not unique in release plan")
    campaign = matches[0]
    expected_campaign_fields = {
        "campaign_id",
        "source_family_id",
        "snapshot_id",
        "intended_role",
        "package_id",
        "source_snapshot_artifact",
        "source_snapshot_file_sha256",
        "source_snapshot_content_sha256",
        "qualification_summary_artifact",
        "qualification_summary_file_sha256",
        "qualification_counts_by_prefix",
        "feature_columns",
        "generator_bundle_sha256",
        "generator_files_sha256",
    }
    if set(campaign) != expected_campaign_fields:
        raise DevelopmentReleaseError("campaign release-plan fields changed")
    if campaign["intended_role"] != "development":
        raise DevelopmentReleaseError("campaign release role changed")
    authorization_contract = plan["authorization_contract"]
    expected_authorization_fields = {
        "schema_version",
        "artifact_name",
        "authorized_campaign_ids",
        "authorized_source_family_ids",
        "required_boolean_values",
    }
    if (
        not isinstance(authorization_contract, dict)
        or set(authorization_contract) != expected_authorization_fields
    ):
        raise DevelopmentReleaseError("plan authorization contract changed")
    if authorization_contract["schema_version"] != (
        TRAIN_AUTHORIZATION_SCHEMA_VERSION
    ):
        raise DevelopmentReleaseError("plan authorization schema changed")
    if authorization_contract["artifact_name"] != "TRAIN_AUTHORIZATION.json":
        raise DevelopmentReleaseError("plan authorization artifact name changed")
    required_booleans = {
        "development_label_release_authorized": True,
        "model_training_authorized": True,
        "formal_lodo_authorized": True,
        "holdout_input_open_authorized": False,
        "holdout_truth_release_authorized": False,
        "holdout_scoring_authorized": False,
    }
    if authorization_contract["required_boolean_values"] != required_booleans:
        raise DevelopmentReleaseError("plan authorization booleans changed")
    if campaign_id not in authorization_contract["authorized_campaign_ids"]:
        raise DevelopmentReleaseError("campaign is absent from plan authorization")
    if campaign["source_family_id"] not in authorization_contract[
        "authorized_source_family_ids"
    ]:
        raise DevelopmentReleaseError("campaign family is absent from plan contract")
    receipt = generator_bundle_receipt(generator_files)
    if campaign["generator_files_sha256"] != receipt["generator_files_sha256"]:
        raise DevelopmentReleaseError("development generator files changed")
    if campaign["generator_bundle_sha256"] != receipt["generator_bundle_sha256"]:
        raise DevelopmentReleaseError("development generator bundle changed")
    return {
        "plan": plan,
        "campaign": campaign,
        "plan_file_sha256": plan_file_sha256,
        "plan_content_sha256": content_sha256,
        **receipt,
    }


def _canonical_positive_integer(value: object, *, context: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise DevelopmentReleaseError(f"{context} must be a positive integer")
    return value


def _nonempty(value: object, *, context: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DevelopmentReleaseError(f"{context} must be non-empty text")
    return value.strip()


def validate_train_authorization(
    authorization_artifact: str | Path,
    *,
    campaign_id: str,
    source_family_id: str,
    development_release_plan_sha256: str,
    generator_sha256: str,
) -> dict[str, str]:
    path = Path(authorization_artifact)
    file_sha256 = _sha256_file(path)
    authorization = json.loads(path.read_text(encoding="utf-8"))
    expected_fields = {
        "schema_version",
        "authorization_id",
        "status",
        "issued_at_utc",
        "protocol_freeze_record_sha256",
        "development_release_plan_sha256",
        "authorized_campaign_ids",
        "authorized_source_family_ids",
        "development_release_generator_sha256_by_campaign",
        "development_label_release_authorized",
        "model_training_authorized",
        "formal_lodo_authorized",
        "holdout_input_open_authorized",
        "holdout_truth_release_authorized",
        "holdout_scoring_authorized",
        "authorization_content_sha256",
    }
    if set(authorization) != expected_fields:
        raise DevelopmentReleaseError("TRAIN_AUTHORIZATION fields changed")
    payload = dict(authorization)
    content_sha256 = payload.pop("authorization_content_sha256")
    if canonical_json_sha256(payload) != content_sha256:
        raise DevelopmentReleaseError("TRAIN_AUTHORIZATION content hash changed")
    if authorization["schema_version"] != TRAIN_AUTHORIZATION_SCHEMA_VERSION:
        raise DevelopmentReleaseError("TRAIN_AUTHORIZATION schema changed")
    if authorization["status"] != "authorized":
        raise DevelopmentReleaseError("TRAIN_AUTHORIZATION is not authorized")
    if authorization["development_label_release_authorized"] is not True:
        raise DevelopmentReleaseError("development label release is not authorized")
    if authorization["model_training_authorized"] is not True:
        raise DevelopmentReleaseError("model training is not authorized")
    if authorization["formal_lodo_authorized"] is not True:
        raise DevelopmentReleaseError("formal LODO is not authorized")
    if authorization["holdout_input_open_authorized"] is not False:
        raise DevelopmentReleaseError(
            "source release authorization must not open holdout input"
        )
    if authorization["holdout_truth_release_authorized"] is not False:
        raise DevelopmentReleaseError(
            "source release authorization must not release holdout truth"
        )
    if authorization["holdout_scoring_authorized"] is not False:
        raise DevelopmentReleaseError(
            "source release authorization must not authorize holdout scoring"
        )
    if authorization["development_release_plan_sha256"] != (
        development_release_plan_sha256
    ):
        raise DevelopmentReleaseError("development release plan hash changed")
    campaigns = authorization["authorized_campaign_ids"]
    families = authorization["authorized_source_family_ids"]
    generators = authorization[
        "development_release_generator_sha256_by_campaign"
    ]
    if not isinstance(campaigns, list) or campaign_id not in campaigns:
        raise DevelopmentReleaseError("campaign is absent from TRAIN_AUTHORIZATION")
    if not isinstance(families, list) or source_family_id not in families:
        raise DevelopmentReleaseError(
            "source family is absent from TRAIN_AUTHORIZATION"
        )
    if not isinstance(generators, dict) or generators.get(campaign_id) != (
        generator_sha256
    ):
        raise DevelopmentReleaseError("authorized generator hash changed")
    return {
        "authorization_id": _nonempty(
            authorization["authorization_id"], context="authorization_id"
        ),
        "authorization_file_sha256": file_sha256,
        "authorization_content_sha256": str(content_sha256),
        "protocol_freeze_record_sha256": str(
            authorization["protocol_freeze_record_sha256"]
        ),
    }


def _validate_landmark_release(
    release: DevelopmentLandmarkRelease,
    *,
    campaign_id: str,
    source_family_id: str,
    snapshot_id: str,
) -> dict[str, object]:
    prefix = release.prefix_p
    if prefix not in MAIN_LANDMARKS:
        raise DevelopmentReleaseError("development release prefix must be 50 or 100")
    if release.prefix_columns[: len(REQUIRED_PREFIX_COLUMNS)] != (
        REQUIRED_PREFIX_COLUMNS
    ):
        raise DevelopmentReleaseError("required prefix columns changed order")
    if len(release.prefix_columns) != len(set(release.prefix_columns)):
        raise DevelopmentReleaseError("prefix columns must be unique")
    forbidden = sorted(
        name for name in release.prefix_columns if FORBIDDEN_PREFIX_COLUMN.search(name)
    )
    if forbidden:
        raise DevelopmentReleaseError(
            f"prefix table contains forbidden outcome columns: {forbidden}"
        )

    cycles_by_cell: dict[str, set[int]] = {}
    for row in release.prefix_rows:
        if tuple(row) != release.prefix_columns:
            raise DevelopmentReleaseError("prefix row columns changed")
        if row["campaign_id"] != campaign_id:
            raise DevelopmentReleaseError("prefix campaign changed")
        if row["source_family_id"] != source_family_id:
            raise DevelopmentReleaseError("prefix source family changed")
        if row["snapshot_id"] != snapshot_id:
            raise DevelopmentReleaseError("prefix snapshot changed")
        cell_id = _nonempty(row["physical_cell_id"], context="physical_cell_id")
        cycle = _canonical_positive_integer(
            row["cycle_index"], context="cycle_index"
        )
        if row["prefix_p"] != prefix or cycle > prefix:
            raise DevelopmentReleaseError("prefix row exceeds the active landmark")
        cell_cycles = cycles_by_cell.setdefault(cell_id, set())
        if cycle in cell_cycles:
            raise DevelopmentReleaseError("duplicate physical cell cycle")
        cell_cycles.add(cycle)
    expected_grid = set(range(1, prefix + 1))
    if not cycles_by_cell or any(
        cycles != expected_grid for cycles in cycles_by_cell.values()
    ):
        raise DevelopmentReleaseError("development prefix grid is incomplete")

    labels_by_cell: dict[str, Mapping[str, object]] = {}
    observed_ids: set[str] = set()
    censored_ids: set[str] = set()
    for row in release.label_rows:
        if tuple(row) != LABEL_COLUMNS:
            raise DevelopmentReleaseError("label row columns changed")
        if row["campaign_id"] != campaign_id:
            raise DevelopmentReleaseError("label campaign changed")
        if row["source_family_id"] != source_family_id:
            raise DevelopmentReleaseError("label source family changed")
        if row["snapshot_id"] != snapshot_id or row["prefix_p"] != prefix:
            raise DevelopmentReleaseError("label snapshot or prefix changed")
        cell_id = _nonempty(row["physical_cell_id"], context="label cell ID")
        if cell_id in labels_by_cell:
            raise DevelopmentReleaseError("duplicate development label row")
        labels_by_cell[cell_id] = row
        event = row["event_observed"]
        censored = row["is_right_censored"]
        if not isinstance(event, bool) or not isinstance(censored, bool):
            raise DevelopmentReleaseError("event and censor flags must be boolean")
        if event == censored:
            raise DevelopmentReleaseError("event and censor flags must be exclusive")
        followup = _canonical_positive_integer(
            row["followup_cycle"], context="followup_cycle"
        )
        if followup <= prefix:
            raise DevelopmentReleaseError("label followup must be after landmark")
        l80_cycle = row["l80_cycle"]
        if event:
            l80 = _canonical_positive_integer(l80_cycle, context="l80_cycle")
            if l80 != followup:
                raise DevelopmentReleaseError("observed L80 must equal followup")
            observed_ids.add(cell_id)
        else:
            if l80_cycle is not None:
                raise DevelopmentReleaseError("censored label cannot contain L80")
            censored_ids.add(cell_id)
        if row["time_to_event_or_censor"] != followup - prefix:
            raise DevelopmentReleaseError("time-to-event-or-censor changed")
        threshold = row["l80_threshold"]
        if (
            isinstance(threshold, bool)
            or not isinstance(threshold, (int, float))
            or not math.isclose(float(threshold), 0.8)
        ):
            raise DevelopmentReleaseError("L80 threshold must equal 0.8")
        _nonempty(row["q_ref_rule_id"], context="q_ref_rule_id")
        _nonempty(row["l80_rule_id"], context="l80_rule_id")

    if set(cycles_by_cell) != set(labels_by_cell):
        raise DevelopmentReleaseError("prefix and label physical-cell sets differ")
    if len(observed_ids) < 25:
        raise DevelopmentReleaseError("observed development events are below 25")
    return {
        "prefix_p": prefix,
        "physical_cell_count": len(cycles_by_cell),
        "prefix_row_count": len(release.prefix_rows),
        "label_row_count": len(release.label_rows),
        "observed_event_count": len(observed_ids),
        "right_censored_count": len(censored_ids),
        "cell_ids": frozenset(cycles_by_cell),
        "observed_ids": frozenset(observed_ids),
    }


def _write_json_new(path: Path, value: object) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _write_csv_new(
    path: Path,
    *,
    columns: Sequence[str],
    rows: Sequence[Mapping[str, object]],
) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(columns), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            serialized = {
                name: (
                    "true"
                    if row[name] is True
                    else "false"
                    if row[name] is False
                    else ""
                    if row[name] is None
                    else row[name]
                )
                for name in columns
            }
            writer.writerow(serialized)


def write_development_release_package(
    releases: Mapping[int, DevelopmentLandmarkRelease],
    output_directory: str | Path,
    *,
    package_metadata: Mapping[str, object],
    feature_schema: Mapping[str, object],
    authorization_receipt: Mapping[str, str],
) -> dict[str, object]:
    if set(releases) != set(MAIN_LANDMARKS):
        raise DevelopmentReleaseError("both p50 and p100 releases are required")
    campaign_id = str(package_metadata["campaign_id"])
    source_family_id = str(package_metadata["source_family_id"])
    snapshot_id = str(package_metadata["snapshot_id"])
    reports = {
        prefix: _validate_landmark_release(
            releases[prefix],
            campaign_id=campaign_id,
            source_family_id=source_family_id,
            snapshot_id=snapshot_id,
        )
        for prefix in MAIN_LANDMARKS
    }
    if releases[50].prefix_columns != releases[100].prefix_columns:
        raise DevelopmentReleaseError("p50 and p100 feature schemas differ")
    common_observed = len(
        reports[50]["observed_ids"] & reports[100]["observed_ids"]  # type: ignore[operator]
    )
    if common_observed < 25:
        raise DevelopmentReleaseError("common observed development cohort is below 25")

    output = Path(output_directory)
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"refusing to overwrite development package: {output}")
    package_id = str(package_metadata["package_id"])
    if output.name != f"development_release_{package_id}":
        raise DevelopmentReleaseError("development package directory name changed")
    output.mkdir(parents=True, exist_ok=True)

    feature_payload = dict(feature_schema)
    feature_payload["columns"] = list(releases[50].prefix_columns)
    label_schema = {
        "schema_version": "lifetwin-development-label-schema-v0.1",
        "columns": list(LABEL_COLUMNS),
        "outcome_table_physically_separate_from_prefix": True,
        "right_censored_l80_is_null": True,
        "l80_threshold": 0.8,
    }
    _write_json_new(output / "feature_schema.json", feature_payload)
    _write_json_new(output / "label_schema.json", label_schema)
    for prefix in MAIN_LANDMARKS:
        _write_csv_new(
            output / PREFIX_FILENAMES[prefix],
            columns=releases[prefix].prefix_columns,
            rows=releases[prefix].prefix_rows,
        )
        _write_csv_new(
            output / LABEL_FILENAMES[prefix],
            columns=LABEL_COLUMNS,
            rows=releases[prefix].label_rows,
        )
    all_file_sha256 = {
        filename: _sha256_file(output / filename)
        for filename in CONTENT_FILENAMES
    }
    payload: dict[str, object] = {
        "schema_version": DEVELOPMENT_PACKAGE_SCHEMA_VERSION,
        "package_id": package_id,
        "campaign_id": campaign_id,
        "source_family_id": source_family_id,
        "snapshot_id": snapshot_id,
        "source_snapshot_sha256": package_metadata["source_snapshot_sha256"],
        "qualification_summary_sha256": package_metadata[
            "qualification_summary_sha256"
        ],
        "development_release_plan_sha256": package_metadata[
            "development_release_plan_sha256"
        ],
        "generator_sha256": package_metadata["generator_sha256"],
        "authorization_id": authorization_receipt["authorization_id"],
        "authorization_file_sha256": authorization_receipt[
            "authorization_file_sha256"
        ],
        "authorization_content_sha256": authorization_receipt[
            "authorization_content_sha256"
        ],
        "protocol_freeze_record_sha256": authorization_receipt[
            "protocol_freeze_record_sha256"
        ],
        "created_at_utc": package_metadata["created_at_utc"],
        "feature_columns": list(releases[50].prefix_columns),
        "label_columns": list(LABEL_COLUMNS),
        "landmark_counts": {
            str(prefix): {
                key: value
                for key, value in reports[prefix].items()
                if key not in {"cell_ids", "observed_ids"}
            }
            for prefix in MAIN_LANDMARKS
        },
        "common_observed_event_count": common_observed,
        "all_file_sha256": all_file_sha256,
        "assertions": {
            "authorization_verified_before_source_access": True,
            "prefix_and_label_tables_physically_separate": True,
            "prefix_tables_contain_no_outcome_fields": True,
            "p50_and_p100_independent_source_passes": True,
            "individual_development_labels_released": True,
            "holdout_input_or_truth_in_package": False,
            "package_itself_authorizes_training": False,
        },
    }
    manifest = {
        **payload,
        "manifest_content_sha256": canonical_json_sha256(payload),
    }
    _write_json_new(output / "package_manifest.json", manifest)
    hashes = [
        f"{_sha256_file(output / filename)}  {filename}"
        for filename in HASHED_FILENAMES
    ]
    (output / "hashes.sha256").write_text(
        "\n".join(hashes) + "\n", encoding="utf-8"
    )
    return manifest


def validate_development_release_package(
    package_directory: str | Path,
) -> dict[str, object]:
    package = Path(package_directory)
    issues: list[str] = []
    if not package.is_dir():
        return {
            "status": "invalid",
            "machine_package_valid": False,
            "issues": ["package directory is missing"],
            "training_authorized_by_validation": False,
        }
    observed = frozenset(path.name for path in package.iterdir())
    if observed != REQUIRED_FILENAMES:
        issues.append("package file inventory changed")
    if not REQUIRED_FILENAMES <= observed:
        return {
            "status": "invalid",
            "machine_package_valid": False,
            "issues": issues,
            "training_authorized_by_validation": False,
        }
    manifest = json.loads((package / "package_manifest.json").read_text(encoding="utf-8"))
    payload = dict(manifest)
    manifest_content_sha256 = payload.pop("manifest_content_sha256", None)
    if canonical_json_sha256(payload) != manifest_content_sha256:
        issues.append("manifest canonical hash changed")
    if manifest.get("schema_version") != DEVELOPMENT_PACKAGE_SCHEMA_VERSION:
        issues.append("development package schema changed")
    hashes: dict[str, str] = {}
    for line in (package / "hashes.sha256").read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) != 2:
            issues.append("invalid hashes.sha256 line")
            continue
        hashes[parts[1]] = parts[0]
    if set(hashes) != set(HASHED_FILENAMES):
        issues.append("hash inventory changed")
    for filename in HASHED_FILENAMES:
        if hashes.get(filename) != _sha256_file(package / filename):
            issues.append(f"file hash changed: {filename}")
    declared = manifest.get("all_file_sha256")
    if not isinstance(declared, dict) or set(declared) != set(CONTENT_FILENAMES):
        issues.append("manifest content hash inventory changed")
    else:
        for filename in CONTENT_FILENAMES:
            if declared[filename] != _sha256_file(package / filename):
                issues.append(f"manifest content hash changed: {filename}")

    prefix_columns = tuple(manifest.get("feature_columns", []))
    label_columns = tuple(manifest.get("label_columns", []))
    for prefix in MAIN_LANDMARKS:
        with (package / PREFIX_FILENAMES[prefix]).open(
            "r", encoding="utf-8-sig", newline=""
        ) as stream:
            prefix_rows = list(csv.DictReader(stream))
        with (package / LABEL_FILENAMES[prefix]).open(
            "r", encoding="utf-8-sig", newline=""
        ) as stream:
            label_rows = list(csv.DictReader(stream))
        if not prefix_rows or tuple(prefix_rows[0]) != prefix_columns:
            issues.append(f"p{prefix} prefix columns changed")
            continue
        if not label_rows or tuple(label_rows[0]) != label_columns:
            issues.append(f"p{prefix} label columns changed")
            continue
        cycles_by_cell: dict[str, set[int]] = {}
        for row in prefix_rows:
            try:
                cycle = int(row["cycle_index"])
                declared_prefix = int(row["prefix_p"])
            except ValueError:
                issues.append(f"p{prefix} contains a non-integer cycle")
                continue
            if declared_prefix != prefix or cycle > prefix or cycle <= 0:
                issues.append(f"p{prefix} contains an out-of-range cycle")
            cycles_by_cell.setdefault(row["physical_cell_id"], set()).add(cycle)
        expected_grid = set(range(1, prefix + 1))
        if any(cycles != expected_grid for cycles in cycles_by_cell.values()):
            issues.append(f"p{prefix} prefix grid changed")
        label_ids = {row["physical_cell_id"] for row in label_rows}
        if set(cycles_by_cell) != label_ids:
            issues.append(f"p{prefix} prefix-label identity sets changed")
        counts = manifest["landmark_counts"][str(prefix)]
        if len(prefix_rows) != counts["prefix_row_count"]:
            issues.append(f"p{prefix} prefix row count changed")
        if len(label_rows) != counts["label_row_count"]:
            issues.append(f"p{prefix} label row count changed")
    status = "valid" if not issues else "invalid"
    return {
        "status": status,
        "machine_package_valid": not issues,
        "issues": issues,
        "training_authorized_by_validation": False,
        "holdout_input_open_authorized": False,
        "holdout_truth_release_authorized": False,
        "holdout_scoring_authorized": False,
    }
