from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
from typing import Mapping, Sequence

import pandas as pd

from lifetwin.data.beep import BeepSummaryRecord, read_beep_summary
from lifetwin.data.early_cycle_contract import (
    MAIN_LANDMARK_CYCLES,
    EarlyCycleContractError,
    validate_early_cycle_rows,
)
from lifetwin.data.integrity import canonical_frame_sha256, canonical_json_sha256
from lifetwin.data.matr_campaign_assignment import ASSIGNMENT_COLUMNS
from lifetwin.data.snapshot_manifest import verify_snapshot_manifest


MATR_CAMPAIGN_ID = "MATR_SEVERSON_FASTCHARGE_2019"
MATR_SOURCE_FAMILY_ID = "MATR_A123_FASTCHARGE"
MATR_SOURCE_SNAPSHOT_ID = "MATR_FASTCHARGE_LOCAL_140_JSON_20260822"
MATR_SOURCE_SNAPSHOT_MANIFEST_SHA256 = (
    "7f4c9bd6c65c344aa73b97cd305ac3e24893195adc75e061d84ba0f315f47416"
)
MATR_ASSIGNMENT_FILE_SHA256 = (
    "1ed7e4f245c0cb3b5a719f9d6e5d309f1d7a97afd572ea74b8e20abbfbbeb458"
)
MATR_RULE_FILE_SHA256 = (
    "0172307c1825676e3ac679b06d85033352005a3eb54a67aa231a4ba7b56ddda9"
)
MATR_NOMINAL_CAPACITY_AH = 1.1
MATR_QREF_RULE_ID = "MATR_NOMINAL_1P1AH_SEVERSON_2019_V0"
MATR_CAPACITY_RULE_ID = "MATR_BEEP_SUMMARY_DISCHARGE_CAPACITY_V0"
MATR_CYCLE_INDEX_RULE_ID = "MATR_ONE_BASED_CONCATENATED_SUMMARY_ORDER_V0"
MATR_L80_RULE_ID = "first_observed_soh_le_0p8_no_interpolation_v1"
MATR_MINIMUM_SAMPLE_GATE_ID = "MAIN_LODO_MIN25_V0_20260822"
MATR_GATE_EXECUTOR_ID = "lifetwin.matr_summary_guardian.v0.1"
MATR_RELEASE_SCHEMA_VERSION = "lifetwin.matr_prefix_release.v0.1"
MATR_QUALIFICATION_SCHEMA_VERSION = "early-cycle-qualification-v0.2"
MATR_RELEASE_DATE = "2026-08-22"

PREFIX_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "snapshot_id",
    "physical_cell_id",
    "cycle_index",
    "discharge_capacity_ah",
    "q_ref_ah",
    "q_ref_rule_id",
    "soh",
    "capacity_rule_id",
    "cycle_index_rule_id",
    "upstream_snapshot_id",
)

QUALIFICATION_COLUMNS = (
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


class MatrPrefixReleaseError(ValueError):
    """Raised when guarded MATR qualification or release fails closed."""


@dataclass(frozen=True)
class MatrExpectedCell:
    physical_cell_id: str
    source_barcode: str
    batch_id: str
    protocol_id: str
    channel_ids: frozenset[int]
    source_files: tuple[str, ...]


@dataclass(frozen=True)
class MatrCellEvaluation:
    physical_cell_id: str
    landmark_cycle: int
    prefix_complete: bool
    at_risk_at_landmark: bool
    outcome_status: str
    l80_cycle: int | None
    followup_cycle: int
    released_prefix: tuple[tuple[int, float], ...]


@dataclass(frozen=True)
class MatrLandmarkQualification:
    landmark_cycle: int
    physical_cells_total: int
    prefix_complete_count: int
    prefix_incomplete_count: int
    at_risk_at_landmark_count: int
    not_at_risk_at_landmark_count: int
    observed_l80_after_landmark_count: int
    right_censored_count: int
    outcome_missing_count: int
    other_excluded_after_prefix_count: int
    observed_l80_cell_ids: frozenset[str]
    prefix_rows: pd.DataFrame


def _sha256_file(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return path.stat().st_size, digest.hexdigest()


def verify_frozen_matr_rule_artifact(path: str | Path) -> str:
    rule_path = Path(path)
    _, file_sha256 = _sha256_file(rule_path)
    if file_sha256 != MATR_RULE_FILE_SHA256:
        raise MatrPrefixReleaseError("MATR rule artifact bytes changed")
    rule = json.loads(rule_path.read_text(encoding="utf-8"))
    if rule.get("rule_id") != "MATR_PREFIX_AND_L80_QUALIFICATION_V0_20260822":
        raise MatrPrefixReleaseError("MATR rule ID changed")
    if rule.get("campaign_id") != MATR_CAMPAIGN_ID:
        raise MatrPrefixReleaseError("MATR rule campaign changed")
    rules = rule.get("rules")
    custody = rule.get("custody")
    if not isinstance(rules, Mapping) or rules.get("q_ref_ah") != 1.1:
        raise MatrPrefixReleaseError("MATR frozen Q_ref changed")
    if rules.get("landmark_cycles") != list(MAIN_LANDMARK_CYCLES):
        raise MatrPrefixReleaseError("MATR frozen landmarks changed")
    if not isinstance(custody, Mapping):
        raise MatrPrefixReleaseError("MATR custody rule is missing")
    if custody.get("training_authorized_by_rule") is not False:
        raise MatrPrefixReleaseError("MATR rule cannot authorize training")
    return file_sha256


def _load_expected_cells(path: str | Path) -> tuple[MatrExpectedCell, ...]:
    assignment_path = Path(path)
    _, file_sha256 = _sha256_file(assignment_path)
    if file_sha256 != MATR_ASSIGNMENT_FILE_SHA256:
        raise MatrPrefixReleaseError("MATR campaign assignment bytes changed")
    frame = pd.read_csv(assignment_path, dtype=str, keep_default_na=False)
    if tuple(frame.columns) != ASSIGNMENT_COLUMNS:
        raise MatrPrefixReleaseError("MATR campaign assignment columns changed")
    if len(frame) != 135 or frame["physical_cell_id"].nunique() != 135:
        raise MatrPrefixReleaseError("MATR assignment population changed")

    cells: list[MatrExpectedCell] = []
    all_files: list[str] = []
    for row in frame.to_dict(orient="records"):
        if row["campaign_id"] != MATR_CAMPAIGN_ID:
            raise MatrPrefixReleaseError("MATR assignment contains another campaign")
        if row["source_family_id"] != MATR_SOURCE_FAMILY_ID:
            raise MatrPrefixReleaseError("MATR assignment source family changed")
        try:
            channel_values = json.loads(row["channel_ids_json"])
            source_files = json.loads(row["source_files_json"])
            segment_count = int(row["segment_count"])
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            raise MatrPrefixReleaseError(
                "MATR assignment contains invalid JSON identity fields"
            ) from exc
        if (
            not isinstance(channel_values, list)
            or not channel_values
            or any(isinstance(value, bool) or not isinstance(value, int) for value in channel_values)
        ):
            raise MatrPrefixReleaseError("MATR assignment channel IDs are invalid")
        if (
            not isinstance(source_files, list)
            or len(source_files) != segment_count
            or any(not isinstance(value, str) or not value for value in source_files)
        ):
            raise MatrPrefixReleaseError("MATR assignment source files are invalid")
        all_files.extend(source_files)
        cells.append(
            MatrExpectedCell(
                physical_cell_id=row["physical_cell_id"],
                source_barcode=row["source_barcode"],
                batch_id=row["transport_batch_id"],
                protocol_id=row["protocol_id"],
                channel_ids=frozenset(channel_values),
                source_files=tuple(sorted(source_files)),
            )
        )
    if len(all_files) != 140 or len(set(all_files)) != 140:
        raise MatrPrefixReleaseError("MATR assignment does not conserve 140 segments")
    return tuple(sorted(cells, key=lambda item: item.physical_cell_id))


def _strict_capacity(value: object, *, context: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MatrPrefixReleaseError(f"{context} must be an exact numeric scalar")
    numeric = float(value)
    if not math.isfinite(numeric) or numeric <= 0.0:
        raise MatrPrefixReleaseError(f"{context} must be finite and positive")
    return numeric


def _segment_sort_key(record: BeepSummaryRecord) -> tuple[str, str]:
    timestamps = record.summary.get("date_time_iso")
    first_timestamp = str(timestamps[0] or "") if timestamps else ""
    return first_timestamp, record.source_file


def _capacities_from_segments(
    records: Sequence[BeepSummaryRecord],
    *,
    expected: MatrExpectedCell,
) -> tuple[float, ...]:
    if not records:
        raise MatrPrefixReleaseError("MATR cell must contain at least one segment")
    observed_files = {record.source_file for record in records}
    if observed_files != set(expected.source_files):
        raise MatrPrefixReleaseError(
            f"MATR source-file assignment changed for {expected.physical_cell_id}"
        )
    if {record.barcode for record in records} != {expected.source_barcode}:
        raise MatrPrefixReleaseError("MATR segment barcode identity changed")
    if {record.batch_id for record in records} != {expected.batch_id}:
        raise MatrPrefixReleaseError("MATR segment batch identity changed")
    if {record.protocol_id for record in records} != {expected.protocol_id}:
        raise MatrPrefixReleaseError("MATR segment protocol identity changed")
    if {record.channel_id for record in records} != set(expected.channel_ids):
        raise MatrPrefixReleaseError("MATR segment channel identity changed")

    capacities: list[float] = []
    for record in sorted(records, key=_segment_sort_key):
        raw_indices = record.summary.get("cycle_index")
        raw_capacities = record.summary.get("discharge_capacity")
        if not isinstance(raw_indices, list) or not isinstance(raw_capacities, list):
            raise MatrPrefixReleaseError("MATR summary arrays are missing")
        if len(raw_indices) != len(raw_capacities) or not raw_indices:
            raise MatrPrefixReleaseError("MATR summary arrays changed length")
        integer_indices: list[int] = []
        for value in raw_indices:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise MatrPrefixReleaseError("MATR raw cycle index is not numeric")
            numeric = float(value)
            if not math.isfinite(numeric) or not numeric.is_integer():
                raise MatrPrefixReleaseError("MATR raw cycle index is not integral")
            integer_indices.append(int(numeric))
        if integer_indices != list(range(len(integer_indices))):
            raise MatrPrefixReleaseError("MATR raw segment cycle index changed")
        capacities.extend(
            _strict_capacity(
                value,
                context=(
                    f"{expected.physical_cell_id}.{record.source_file}."
                    "summary.discharge_capacity"
                ),
            )
            for value in raw_capacities
        )
    return tuple(capacities)


def evaluate_matr_records(
    records: Sequence[BeepSummaryRecord],
    *,
    expected: MatrExpectedCell,
    landmark_cycle: int,
) -> MatrCellEvaluation:
    """Evaluate one cell in memory without serializing its individual outcome."""

    if landmark_cycle not in MAIN_LANDMARK_CYCLES:
        raise MatrPrefixReleaseError(
            f"landmark_cycle must be one of {MAIN_LANDMARK_CYCLES}"
        )
    capacities = _capacities_from_segments(records, expected=expected)
    crossing = next(
        (
            cycle_index
            for cycle_index, capacity in enumerate(capacities, start=1)
            if capacity / MATR_NOMINAL_CAPACITY_AH <= 0.8
        ),
        None,
    )
    followup = len(capacities)
    prefix_complete = followup >= landmark_cycle
    if not prefix_complete:
        return MatrCellEvaluation(
            physical_cell_id=expected.physical_cell_id,
            landmark_cycle=landmark_cycle,
            prefix_complete=False,
            at_risk_at_landmark=False,
            outcome_status="prefix_incomplete",
            l80_cycle=crossing,
            followup_cycle=followup,
            released_prefix=(),
        )

    soh_at_landmark = capacities[landmark_cycle - 1] / MATR_NOMINAL_CAPACITY_AH
    at_risk = soh_at_landmark > 0.8 and (
        crossing is None or crossing > landmark_cycle
    )
    if not at_risk:
        status = "not_at_risk_at_landmark"
    elif crossing is not None:
        status = "observed_l80_after_landmark"
    elif followup > landmark_cycle:
        status = "right_censored"
    else:
        status = "outcome_missing"
    release: tuple[tuple[int, float], ...] = ()
    if status in {"observed_l80_after_landmark", "right_censored"}:
        release = tuple(enumerate(capacities[:landmark_cycle], start=1))
    return MatrCellEvaluation(
        physical_cell_id=expected.physical_cell_id,
        landmark_cycle=landmark_cycle,
        prefix_complete=True,
        at_risk_at_landmark=at_risk,
        outcome_status=status,
        l80_cycle=crossing,
        followup_cycle=followup,
        released_prefix=release,
    )


def _release_snapshot_id(landmark_cycle: int) -> str:
    return (
        f"MATR_PREFIX_P{landmark_cycle}_FROM_7F4C9BD6C65C_"
        f"V0_{MATR_RELEASE_DATE.replace('-', '')}"
    )


def _prefix_frame(
    evaluations: Sequence[MatrCellEvaluation], *, landmark_cycle: int
) -> pd.DataFrame:
    records: list[dict[str, object]] = []
    for evaluation in sorted(evaluations, key=lambda item: item.physical_cell_id):
        for cycle_index, capacity in evaluation.released_prefix:
            records.append(
                {
                    "source_family_id": MATR_SOURCE_FAMILY_ID,
                    "campaign_id": MATR_CAMPAIGN_ID,
                    "snapshot_id": _release_snapshot_id(landmark_cycle),
                    "physical_cell_id": evaluation.physical_cell_id,
                    "cycle_index": cycle_index,
                    "discharge_capacity_ah": capacity,
                    "q_ref_ah": MATR_NOMINAL_CAPACITY_AH,
                    "q_ref_rule_id": MATR_QREF_RULE_ID,
                    "soh": capacity / MATR_NOMINAL_CAPACITY_AH,
                    "capacity_rule_id": MATR_CAPACITY_RULE_ID,
                    "cycle_index_rule_id": MATR_CYCLE_INDEX_RULE_ID,
                    "upstream_snapshot_id": MATR_SOURCE_SNAPSHOT_ID,
                }
            )
    if not records:
        raise MatrPrefixReleaseError("MATR qualification produced an empty release")
    frame = pd.DataFrame.from_records(records, columns=PREFIX_COLUMNS)
    validate_early_cycle_rows(frame)
    return frame.sort_values(
        ["source_family_id", "physical_cell_id", "cycle_index"],
        kind="mergesort",
    ).reset_index(drop=True)


def qualify_matr_directory_landmark(
    source_directory: str | Path,
    *,
    landmark_cycle: int,
    assignment_artifact: str | Path,
) -> MatrLandmarkQualification:
    """Read the summary boundary once for one landmark and never parse curves."""

    source_root = Path(source_directory)
    expected_cells = _load_expected_cells(assignment_artifact)
    evaluations: list[MatrCellEvaluation] = []
    for expected in expected_cells:
        segment_records: list[BeepSummaryRecord] = []
        for filename in expected.source_files:
            path = source_root / filename
            if not path.is_file():
                raise MatrPrefixReleaseError(f"MATR segment is missing: {filename}")
            segment_records.append(read_beep_summary(path, hash_source=False))
        evaluations.append(
            evaluate_matr_records(
                segment_records,
                expected=expected,
                landmark_cycle=landmark_cycle,
            )
        )
        del segment_records

    if len(evaluations) != 135:
        raise MatrPrefixReleaseError("MATR guardian did not evaluate all 135 cells")
    counts = {
        status: sum(item.outcome_status == status for item in evaluations)
        for status in (
            "prefix_incomplete",
            "not_at_risk_at_landmark",
            "observed_l80_after_landmark",
            "right_censored",
            "outcome_missing",
        )
    }
    prefix_complete = len(evaluations) - counts["prefix_incomplete"]
    at_risk = (
        counts["observed_l80_after_landmark"]
        + counts["right_censored"]
        + counts["outcome_missing"]
    )
    if prefix_complete != at_risk + counts["not_at_risk_at_landmark"]:
        raise MatrPrefixReleaseError("MATR landmark count conservation failed")
    return MatrLandmarkQualification(
        landmark_cycle=landmark_cycle,
        physical_cells_total=len(evaluations),
        prefix_complete_count=prefix_complete,
        prefix_incomplete_count=counts["prefix_incomplete"],
        at_risk_at_landmark_count=at_risk,
        not_at_risk_at_landmark_count=counts["not_at_risk_at_landmark"],
        observed_l80_after_landmark_count=counts[
            "observed_l80_after_landmark"
        ],
        right_censored_count=counts["right_censored"],
        outcome_missing_count=counts["outcome_missing"],
        other_excluded_after_prefix_count=0,
        observed_l80_cell_ids=frozenset(
            item.physical_cell_id
            for item in evaluations
            if item.outcome_status == "observed_l80_after_landmark"
        ),
        prefix_rows=_prefix_frame(evaluations, landmark_cycle=landmark_cycle),
    )


def write_matr_prefix_release(
    qualification: MatrLandmarkQualification,
    output_directory: str | Path,
    *,
    rule_sha256: str,
) -> dict[str, object]:
    output = Path(output_directory)
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"refusing to overwrite non-empty release: {output}")
    output.mkdir(parents=True, exist_ok=True)
    prefix_path = output / "prefix_rows.csv"
    manifest_path = output / "release_manifest.json"
    if prefix_path.exists() or manifest_path.exists():
        raise FileExistsError(f"refusing to overwrite MATR release files: {output}")

    qualification.prefix_rows.to_csv(
        prefix_path,
        index=False,
        columns=list(PREFIX_COLUMNS),
        lineterminator="\n",
    )
    size_bytes, file_sha256 = _sha256_file(prefix_path)
    persisted = pd.read_csv(prefix_path)
    if tuple(persisted.columns) != PREFIX_COLUMNS:
        raise MatrPrefixReleaseError("Persisted MATR prefix columns changed")
    validate_early_cycle_rows(persisted)
    frame_sha256 = canonical_frame_sha256(
        persisted,
        columns=sorted(PREFIX_COLUMNS),
        sort_by=["source_family_id", "physical_cell_id", "cycle_index"],
    )
    payload: dict[str, object] = {
        "schema_version": MATR_RELEASE_SCHEMA_VERSION,
        "release_snapshot_id": _release_snapshot_id(
            qualification.landmark_cycle
        ),
        "upstream_snapshot_id": MATR_SOURCE_SNAPSHOT_ID,
        "upstream_snapshot_manifest_sha256": (
            MATR_SOURCE_SNAPSHOT_MANIFEST_SHA256
        ),
        "campaign_assignment_sha256": MATR_ASSIGNMENT_FILE_SHA256,
        "campaign_id": MATR_CAMPAIGN_ID,
        "source_family_id": MATR_SOURCE_FAMILY_ID,
        "intended_role": "development",
        "landmark_cycle": qualification.landmark_cycle,
        "rule_sha256": rule_sha256,
        "q_ref_rule_id": MATR_QREF_RULE_ID,
        "capacity_rule_id": MATR_CAPACITY_RULE_ID,
        "cycle_index_rule_id": MATR_CYCLE_INDEX_RULE_ID,
        "l80_rule_id": MATR_L80_RULE_ID,
        "physical_cell_count": int(
            qualification.prefix_rows["physical_cell_id"].nunique()
        ),
        "row_count": int(len(qualification.prefix_rows)),
        "maximum_released_cycle_index": int(
            qualification.prefix_rows["cycle_index"].max()
        ),
        "prefix_file": {
            "relative_path": "prefix_rows.csv",
            "size_bytes": size_bytes,
            "sha256": file_sha256,
            "canonical_frame_sha256": frame_sha256,
            "columns": list(PREFIX_COLUMNS),
        },
        "assertions": {
            "source_full_summaries_materialized_by_guardian": True,
            "cycles_interpolated_json_parsed": False,
            "cycles_interpolated_materialized": False,
            "source_capacity_values_inspected": True,
            "individual_l80_or_followup_exported": False,
            "outcome_columns_absent": True,
            "only_exact_landmark_prefix_released": True,
            "p50_not_derived_from_p100": True,
            "direct_prefix_capable_after_release": True,
            "confirmation_eligible": False,
            "training_authorized_by_release": False,
        },
    }
    manifest = {
        **payload,
        "manifest_content_sha256": canonical_json_sha256(payload),
    }
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return manifest


class MatrReleasedPrefixReader:
    """Direct-prefix adapter over one physically isolated exact-p release."""

    direct_read_capable = True

    def __init__(self, release_directory: str | Path) -> None:
        self._root = Path(release_directory)
        self._manifest = json.loads(
            (self._root / "release_manifest.json").read_text(encoding="utf-8")
        )
        self._validate_manifest()
        self.reader_id = (
            "lifetwin.matr_released_prefix_reader.v0.1:"
            f"p{self._manifest['landmark_cycle']}"
        )
        self.snapshot_id = str(self._manifest["release_snapshot_id"])

    @property
    def landmark_cycle(self) -> int:
        return int(self._manifest["landmark_cycle"])

    def _validate_manifest(self) -> None:
        manifest = self._manifest
        payload = {
            key: value
            for key, value in manifest.items()
            if key != "manifest_content_sha256"
        }
        if manifest.get("schema_version") != MATR_RELEASE_SCHEMA_VERSION:
            raise MatrPrefixReleaseError("MATR release schema changed")
        if canonical_json_sha256(payload) != manifest.get(
            "manifest_content_sha256"
        ):
            raise MatrPrefixReleaseError("MATR release manifest hash changed")
        if manifest.get("upstream_snapshot_id") != MATR_SOURCE_SNAPSHOT_ID:
            raise MatrPrefixReleaseError("MATR release upstream snapshot changed")
        if manifest.get("upstream_snapshot_manifest_sha256") != (
            MATR_SOURCE_SNAPSHOT_MANIFEST_SHA256
        ):
            raise MatrPrefixReleaseError("MATR release upstream manifest changed")
        if manifest.get("campaign_assignment_sha256") != MATR_ASSIGNMENT_FILE_SHA256:
            raise MatrPrefixReleaseError("MATR release campaign assignment changed")
        if manifest.get("landmark_cycle") not in MAIN_LANDMARK_CYCLES:
            raise MatrPrefixReleaseError("MATR release landmark is unsupported")
        if manifest.get("release_snapshot_id") != _release_snapshot_id(
            int(manifest["landmark_cycle"])
        ):
            raise MatrPrefixReleaseError("MATR release snapshot ID changed")
        assertions = manifest.get("assertions")
        if not isinstance(assertions, Mapping):
            raise MatrPrefixReleaseError("MATR release assertions are missing")
        required_true = (
            "outcome_columns_absent",
            "only_exact_landmark_prefix_released",
            "p50_not_derived_from_p100",
            "direct_prefix_capable_after_release",
        )
        if not all(assertions.get(name) is True for name in required_true):
            raise MatrPrefixReleaseError("MATR release assertions are incomplete")
        if assertions.get("cycles_interpolated_json_parsed") is not False:
            raise MatrPrefixReleaseError("MATR release parsed curve payloads")
        if assertions.get("individual_l80_or_followup_exported") is not False:
            raise MatrPrefixReleaseError("MATR release claims individual outcomes")
        if assertions.get("training_authorized_by_release") is not False:
            raise MatrPrefixReleaseError("MATR release cannot authorize training")

    def read_prefix(self, landmark_cycle: int) -> pd.DataFrame:
        if landmark_cycle != self.landmark_cycle:
            raise EarlyCycleContractError(
                "Released MATR package only permits its exact frozen landmark"
            )
        file_info = self._manifest.get("prefix_file")
        if not isinstance(file_info, Mapping):
            raise MatrPrefixReleaseError("MATR release file metadata is invalid")
        relative_path = PurePosixPath(str(file_info.get("relative_path", "")))
        if relative_path.as_posix() != "prefix_rows.csv":
            raise MatrPrefixReleaseError("MATR release path changed")
        prefix_path = self._root / "prefix_rows.csv"
        size_bytes, sha256 = _sha256_file(prefix_path)
        if size_bytes != file_info.get("size_bytes") or sha256 != file_info.get(
            "sha256"
        ):
            raise MatrPrefixReleaseError("MATR prefix release bytes changed")
        frame = pd.read_csv(prefix_path)
        if tuple(frame.columns) != PREFIX_COLUMNS:
            raise MatrPrefixReleaseError("MATR prefix columns changed")
        validate_early_cycle_rows(frame)
        if set(frame["snapshot_id"].astype(str)) != {self.snapshot_id}:
            raise MatrPrefixReleaseError("MATR prefix snapshot identity changed")
        if set(frame["upstream_snapshot_id"].astype(str)) != {
            MATR_SOURCE_SNAPSHOT_ID
        }:
            raise MatrPrefixReleaseError("MATR prefix upstream identity changed")
        if int(frame["cycle_index"].max()) != landmark_cycle:
            raise MatrPrefixReleaseError("MATR prefix maximum cycle changed")
        canonical_hash = canonical_frame_sha256(
            frame,
            columns=sorted(PREFIX_COLUMNS),
            sort_by=["source_family_id", "physical_cell_id", "cycle_index"],
        )
        if canonical_hash != file_info.get("canonical_frame_sha256"):
            raise MatrPrefixReleaseError("MATR prefix canonical hash changed")
        return frame


def _utc_timestamp(value: datetime | None = None) -> str:
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise MatrPrefixReleaseError("generated timestamp must be timezone-aware")
    return current.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace(
        "+00:00", "Z"
    )


def build_matr_qualification_summary(
    qualifications: Mapping[int, MatrLandmarkQualification],
    *,
    release_manifests: Mapping[int, Mapping[str, object]],
    rule_sha256: str = MATR_RULE_FILE_SHA256,
    generated_at: datetime | None = None,
) -> tuple[pd.DataFrame, dict[str, object]]:
    if set(qualifications) != set(MAIN_LANDMARK_CYCLES):
        raise MatrPrefixReleaseError("MATR summary requires p50 and p100 runs")
    if set(release_manifests) != set(MAIN_LANDMARK_CYCLES):
        raise MatrPrefixReleaseError("MATR summary requires both release manifests")
    common_observed = set.intersection(
        *(
            set(qualifications[prefix].observed_l80_cell_ids)
            for prefix in MAIN_LANDMARK_CYCLES
        )
    )
    bundle_payload = {
        "schema_version": "lifetwin.matr_qualification_bundle.v0.1",
        "source_snapshot_id": MATR_SOURCE_SNAPSHOT_ID,
        "source_snapshot_manifest_sha256": (
            MATR_SOURCE_SNAPSHOT_MANIFEST_SHA256
        ),
        "campaign_assignment_sha256": MATR_ASSIGNMENT_FILE_SHA256,
        "rule_sha256": rule_sha256,
        "release_manifest_sha256": {
            str(prefix): str(release_manifests[prefix]["manifest_content_sha256"])
            for prefix in MAIN_LANDMARK_CYCLES
        },
    }
    bundle_sha256 = canonical_json_sha256(bundle_payload)
    count_gate_pass = all(
        qualifications[prefix].at_risk_at_landmark_count >= 25
        and qualifications[prefix].observed_l80_after_landmark_count >= 25
        for prefix in MAIN_LANDMARK_CYCLES
    ) and len(common_observed) >= 25
    timestamp = _utc_timestamp(generated_at)

    rows: list[dict[str, object]] = []
    for prefix in MAIN_LANDMARK_CYCLES:
        item = qualifications[prefix]
        exclusions = {
            "not_at_risk_at_landmark": item.not_at_risk_at_landmark_count,
            "outcome_missing": item.outcome_missing_count,
            "other_excluded_after_prefix": item.other_excluded_after_prefix_count,
            "prefix_incomplete": item.prefix_incomplete_count,
        }
        rows.append(
            {
                "qualification_schema_version": (
                    MATR_QUALIFICATION_SCHEMA_VERSION
                ),
                "campaign_id": MATR_CAMPAIGN_ID,
                "source_family_id": MATR_SOURCE_FAMILY_ID,
                "snapshot_id": MATR_SOURCE_SNAPSHOT_ID,
                "intended_role": "development",
                "prefix_p": prefix,
                "physical_cells_total": item.physical_cells_total,
                "prefix_complete_count": item.prefix_complete_count,
                "prefix_incomplete_count": item.prefix_incomplete_count,
                "at_risk_at_landmark_count": item.at_risk_at_landmark_count,
                "not_at_risk_at_landmark_count": (
                    item.not_at_risk_at_landmark_count
                ),
                "observed_l80_after_landmark_count": (
                    item.observed_l80_after_landmark_count
                ),
                "right_censored_count": item.right_censored_count,
                "outcome_missing_count": item.outcome_missing_count,
                "other_excluded_after_prefix_count": (
                    item.other_excluded_after_prefix_count
                ),
                "common_p50_p100_observed_l80_count": len(common_observed),
                "excluded_count_by_reason_json": json.dumps(
                    exclusions, sort_keys=True, separators=(",", ":")
                ),
                "q_ref_rule_id": MATR_QREF_RULE_ID,
                "l80_rule_id": MATR_L80_RULE_ID,
                "minimum_sample_gate_id": MATR_MINIMUM_SAMPLE_GATE_ID,
                "qualification_pass": str(count_gate_pass).lower(),
                "manifest_sha256": bundle_sha256,
                "generated_at_utc": timestamp,
                "gate_executor_id": MATR_GATE_EXECUTOR_ID,
            }
        )
    frame = pd.DataFrame.from_records(rows, columns=QUALIFICATION_COLUMNS)
    return frame, {
        **bundle_payload,
        "bundle_manifest_sha256": bundle_sha256,
        "common_p50_p100_observed_l80_count": len(common_observed),
        "count_gate_pass": count_gate_pass,
        "training_authorized": False,
        "confirmation_scoring_authorized": False,
    }


def build_matr_prefix_releases(
    source_directory: str | Path,
    output_root: str | Path,
    *,
    rule_artifact: str | Path,
    snapshot_manifest_artifact: str | Path,
    assignment_artifact: str | Path,
    generated_at: datetime | None = None,
) -> dict[str, object]:
    """Verify bytes, run two independent summary reads, and export aggregates."""

    rule_sha256 = verify_frozen_matr_rule_artifact(rule_artifact)
    _load_expected_cells(assignment_artifact)
    snapshot_manifest = json.loads(
        Path(snapshot_manifest_artifact).read_text(encoding="utf-8")
    )
    if snapshot_manifest.get("manifest_content_sha256") != (
        MATR_SOURCE_SNAPSHOT_MANIFEST_SHA256
    ):
        raise MatrPrefixReleaseError("MATR snapshot manifest identity changed")
    verify_snapshot_manifest(source_directory, snapshot_manifest)

    from lifetwin.data.prefix_readers import read_prefix_with_receipt

    root = Path(output_root)
    if root.exists() and any(root.iterdir()):
        raise FileExistsError(f"refusing to overwrite non-empty MATR output: {root}")
    root.mkdir(parents=True, exist_ok=True)
    qualifications: dict[int, MatrLandmarkQualification] = {}
    manifests: dict[int, dict[str, object]] = {}
    receipts: dict[int, dict[str, object]] = {}
    for prefix in MAIN_LANDMARK_CYCLES:
        qualification = qualify_matr_directory_landmark(
            source_directory,
            landmark_cycle=prefix,
            assignment_artifact=assignment_artifact,
        )
        release_directory = root / f"p{prefix}"
        manifest = write_matr_prefix_release(
            qualification,
            release_directory,
            rule_sha256=rule_sha256,
        )
        reader = MatrReleasedPrefixReader(release_directory)
        _, receipt = read_prefix_with_receipt(reader, landmark_cycle=prefix)
        qualifications[prefix] = qualification
        manifests[prefix] = manifest
        receipts[prefix] = {
            "reader_id": receipt.reader_id,
            "snapshot_id": receipt.snapshot_id,
            "landmark_cycle": receipt.landmark_cycle,
            "direct_read_cap_declared": receipt.direct_read_cap_declared,
            "row_count": receipt.row_count,
            "physical_cell_count": receipt.physical_cell_count,
            "max_cycle_index": receipt.max_cycle_index,
            "complete_grid": receipt.complete_grid,
            "content_sha256": receipt.content_sha256,
        }

    summary, bundle = build_matr_qualification_summary(
        qualifications,
        release_manifests=manifests,
        rule_sha256=rule_sha256,
        generated_at=generated_at,
    )
    return {
        "schema_version": "lifetwin.matr_prefix_release_audit.v0.1",
        "generated_at_utc": summary.iloc[0]["generated_at_utc"],
        "campaign_id": MATR_CAMPAIGN_ID,
        "source_family_id": MATR_SOURCE_FAMILY_ID,
        "source_snapshot_id": MATR_SOURCE_SNAPSHOT_ID,
        "source_snapshot_manifest_sha256": (
            MATR_SOURCE_SNAPSHOT_MANIFEST_SHA256
        ),
        "campaign_assignment_sha256": MATR_ASSIGNMENT_FILE_SHA256,
        "rule_sha256": rule_sha256,
        "qualification_summary": summary,
        "qualification_bundle": bundle,
        "release_manifests": manifests,
        "prefix_read_receipts": receipts,
        "access_assertions": {
            "source_snapshot_hash_verification_passes": 1,
            "source_summary_passes": 2,
            "source_summary_file_parse_count": 280,
            "capacity_values_inspected": True,
            "cycles_interpolated_json_parsed": False,
            "cycles_interpolated_materialized": False,
            "individual_l80_or_followup_exported": False,
            "p50_and_p100_packages_physically_separate": True,
            "p50_derived_from_p100_package": False,
            "confirmation_eligible": False,
            "model_training_performed": False,
            "training_authorized": False,
        },
        "status": (
            "count_gate_passed_pending_project_training_policy"
            if bundle["count_gate_pass"]
            else "blocked_by_frozen_count_gate"
        ),
    }
