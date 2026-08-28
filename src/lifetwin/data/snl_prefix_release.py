from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd

from lifetwin.data.early_cycle_contract import (
    MAIN_LANDMARK_CYCLES,
    EarlyCycleContractError,
    validate_early_cycle_rows,
)
from lifetwin.data.integrity import canonical_frame_sha256, canonical_json_sha256
from lifetwin.data.snl_local_snapshot import (
    SNL_CAMPAIGN_ID,
    SNL_LOCAL_SNAPSHOT_ID,
    SNL_SOURCE_FAMILY_ID,
    inventory_snl_lfp_pairs,
)
from lifetwin.data.snapshot_manifest import verify_snapshot_manifest


SNL_MANIFEST_FILE_SHA256 = (
    "b11fc5d258f59c476e008c1491689a0a4fd9ee944b47eb569d6e51b6c0f110cd"
)
SNL_MANIFEST_CONTENT_SHA256 = (
    "bdaefc02f6abbfdfb67889a8649410944efcb70d145d4fe9b7db89608000cdc6"
)
SNL_HEADER_SCHEMA_FILE_SHA256 = (
    "c869ce4578f2375fb62646320a2d7cf173153172d330710438011c74f57ece5d"
)
SNL_RULE_FILE_SHA256 = (
    "24c5cbfdf4c296be70897319c72138cf77cb0e3ac50642a4a8f200d88e5c2039"
)
SNL_NOMINAL_CAPACITY_AH = 1.1
SNL_MIN_VOLTAGE_UPPER_BOUND_V = 2.1
SNL_MAX_VOLTAGE_LOWER_BOUND_V = 3.5
SNL_QREF_RULE_ID = "SNL_PREGER_LFP_NOMINAL_1P1AH_V0"
SNL_CAPACITY_RULE_ID = "SNL_FULL_VOLTAGE_WINDOW_2P0_3P6_TOL0P1_V0"
SNL_CYCLE_INDEX_RULE_ID = "SNL_CYCLE_INDEX_ZERO_OR_ONE_BASED_CONSECUTIVE_V0"
SNL_L80_RULE_ID = "first_observed_full_window_soh_le_0p8_no_interpolation_v0"
SNL_MINIMUM_SAMPLE_GATE_ID = "MAIN_LODO_MIN25_V0_20260822"
SNL_GATE_EXECUTOR_ID = "lifetwin.snl_lfp_local_guardian.v0.1"
SNL_RELEASE_SCHEMA_VERSION = "lifetwin.snl_lfp_prefix_release.v0.1"
SNL_QUALIFICATION_SCHEMA_VERSION = "early-cycle-qualification-v0.2"
SNL_RELEASE_DATE = "2026-08-23"

SOURCE_COLUMNS = (
    "Cycle_Index",
    "Min_Voltage (V)",
    "Max_Voltage (V)",
    "Discharge_Capacity (Ah)",
)

EXPECTED_CYCLE_DATA_HEADER = (
    "Cycle_Index",
    "Start_Time",
    "End_Time",
    "Test_Time (s)",
    "Min_Current (A)",
    "Max_Current (A)",
    "Min_Voltage (V)",
    "Max_Voltage (V)",
    "Charge_Capacity (Ah)",
    "Discharge_Capacity (Ah)",
    "Charge_Energy (Wh)",
    "Discharge_Energy (Wh)",
)

PREFIX_COLUMNS = (
    "source_family_id",
    "campaign_id",
    "snapshot_id",
    "physical_cell_id",
    "cycle_index",
    "discharge_capacity_ah",
    "min_voltage_v",
    "max_voltage_v",
    "q_ref_ah",
    "q_ref_rule_id",
    "is_full_window_capacity_check",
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


class SNLPrefixReleaseError(ValueError):
    """Raised when guarded SNL qualification or release fails closed."""


@dataclass(frozen=True)
class SNLCellEvaluation:
    physical_cell_id: str
    landmark_cycle: int
    prefix_complete: bool
    at_risk_at_landmark: bool
    outcome_status: str
    l80_cycle: int | None
    followup_capacity_check_cycle: int | None
    released_prefix: tuple[tuple[int, float, float, float, bool], ...]


@dataclass(frozen=True)
class SNLLandmarkQualification:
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


def verify_snl_rule_artifact(path: str | Path) -> str:
    rule_path = Path(path)
    _, file_sha256 = _sha256_file(rule_path)
    if file_sha256 != SNL_RULE_FILE_SHA256:
        raise SNLPrefixReleaseError("SNL qualification rule bytes changed")
    rule = json.loads(rule_path.read_text(encoding="utf-8"))
    rules = rule.get("rules")
    custody = rule.get("custody")
    if rule.get("rule_id") != "SNL_LFP_LOCAL_PREFIX_AND_L80_V0_20260823":
        raise SNLPrefixReleaseError("SNL qualification rule ID changed")
    if rule.get("source_snapshot_id") != SNL_LOCAL_SNAPSHOT_ID:
        raise SNLPrefixReleaseError("SNL qualification snapshot changed")
    if not isinstance(rules, Mapping) or not isinstance(custody, Mapping):
        raise SNLPrefixReleaseError("SNL rule sections are missing")
    if rules.get("landmark_cycles") != list(MAIN_LANDMARK_CYCLES):
        raise SNLPrefixReleaseError("SNL frozen landmarks changed")
    if rules.get("q_ref_ah") != SNL_NOMINAL_CAPACITY_AH:
        raise SNLPrefixReleaseError("SNL frozen Q_ref changed")
    if rules.get("capacity_check_min_voltage_upper_bound_v") != 2.1:
        raise SNLPrefixReleaseError("SNL minimum-voltage screen changed")
    if rules.get("capacity_check_max_voltage_lower_bound_v") != 3.5:
        raise SNLPrefixReleaseError("SNL maximum-voltage screen changed")
    if custody.get("timeseries_numeric_values_opened") is not False:
        raise SNLPrefixReleaseError("SNL rule opened timeseries values")
    if custody.get("training_authorized_by_rule") is not False:
        raise SNLPrefixReleaseError("SNL rule cannot authorize training")
    return file_sha256


def load_and_verify_snl_manifest(
    root: str | Path,
    artifact: str | Path,
) -> dict[str, Any]:
    manifest_path = Path(artifact)
    _, file_sha256 = _sha256_file(manifest_path)
    if file_sha256 != SNL_MANIFEST_FILE_SHA256:
        raise SNLPrefixReleaseError("SNL snapshot manifest bytes changed")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("manifest_content_sha256") != SNL_MANIFEST_CONTENT_SHA256:
        raise SNLPrefixReleaseError("SNL snapshot manifest content hash changed")
    if manifest.get("snapshot_id") != SNL_LOCAL_SNAPSHOT_ID:
        raise SNLPrefixReleaseError("SNL snapshot ID changed")
    if manifest.get("file_count") != 60:
        raise SNLPrefixReleaseError("SNL snapshot file count changed")
    verify_snapshot_manifest(root, manifest)
    return manifest


def verify_snl_header_artifact(path: str | Path) -> None:
    schema_path = Path(path)
    _, file_sha256 = _sha256_file(schema_path)
    if file_sha256 != SNL_HEADER_SCHEMA_FILE_SHA256:
        raise SNLPrefixReleaseError("SNL header artifact bytes changed")
    report = json.loads(schema_path.read_text(encoding="utf-8"))
    variants = report.get("header_variants")
    if not isinstance(variants, list):
        raise SNLPrefixReleaseError("SNL header variants are missing")
    cycle_variants = [
        item
        for item in variants
        if isinstance(item, Mapping) and item.get("file_kind") == "cycle_data"
    ]
    if cycle_variants != [
        {
            "file_kind": "cycle_data",
            "columns": list(EXPECTED_CYCLE_DATA_HEADER),
            "file_count": 30,
        }
    ]:
        raise SNLPrefixReleaseError("SNL cycle_data header schema changed")
    assertions = report.get("assertions")
    if not isinstance(assertions, Mapping):
        raise SNLPrefixReleaseError("SNL header assertions are missing")
    if assertions.get("csv_data_row_parse_count") != 0:
        raise SNLPrefixReleaseError("SNL header probe read data rows")
    if assertions.get("training_authorized") is not False:
        raise SNLPrefixReleaseError("SNL header probe authorizes training")


def _numeric_source_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if tuple(frame.columns) != SOURCE_COLUMNS:
        raise SNLPrefixReleaseError("SNL selected source columns changed")
    numeric = frame.copy()
    for column in SOURCE_COLUMNS:
        numeric[column] = pd.to_numeric(numeric[column], errors="coerce")
        if numeric[column].isna().any() or (~np.isfinite(numeric[column])).any():
            raise SNLPrefixReleaseError(f"SNL {column} contains non-finite values")
    raw_index = numeric["Cycle_Index"].to_numpy(dtype=float)
    if not np.allclose(raw_index, np.round(raw_index), rtol=0.0, atol=0.0):
        raise SNLPrefixReleaseError("SNL Cycle_Index is not integral")
    integer_index = raw_index.astype(np.int64)
    if len(integer_index) == 0 or int(integer_index[0]) not in {0, 1}:
        raise SNLPrefixReleaseError("SNL Cycle_Index must start at zero or one")
    expected = np.arange(integer_index[0], integer_index[0] + len(integer_index))
    if not np.array_equal(integer_index, expected):
        raise SNLPrefixReleaseError(
            "SNL Cycle_Index must be strictly increasing and consecutive"
        )
    capacity = numeric["Discharge_Capacity (Ah)"].to_numpy(dtype=float)
    if (capacity < 0.0).any():
        raise SNLPrefixReleaseError("SNL discharge capacity cannot be negative")
    min_voltage = numeric["Min_Voltage (V)"].to_numpy(dtype=float)
    max_voltage = numeric["Max_Voltage (V)"].to_numpy(dtype=float)
    if (min_voltage > max_voltage).any():
        raise SNLPrefixReleaseError("SNL minimum voltage exceeds maximum voltage")
    numeric.insert(0, "canonical_cycle_index", np.arange(1, len(numeric) + 1))
    return numeric


def evaluate_snl_cycle_frame(
    frame: pd.DataFrame,
    *,
    physical_cell_id: str,
    landmark_cycle: int,
) -> SNLCellEvaluation:
    """Evaluate one cell in memory without serializing its individual outcome."""

    if landmark_cycle not in MAIN_LANDMARK_CYCLES:
        raise SNLPrefixReleaseError(
            f"landmark_cycle must be one of {MAIN_LANDMARK_CYCLES}"
        )
    numeric = _numeric_source_frame(frame)
    cycle = numeric["canonical_cycle_index"].to_numpy(dtype=int)
    capacity = numeric["Discharge_Capacity (Ah)"].to_numpy(dtype=float)
    min_voltage = numeric["Min_Voltage (V)"].to_numpy(dtype=float)
    max_voltage = numeric["Max_Voltage (V)"].to_numpy(dtype=float)
    full_window = (min_voltage <= SNL_MIN_VOLTAGE_UPPER_BOUND_V) & (
        max_voltage >= SNL_MAX_VOLTAGE_LOWER_BOUND_V
    )
    if (capacity[full_window] <= 0.0).any():
        raise SNLPrefixReleaseError(
            "SNL full-window capacity observations must be positive"
        )

    prefix_complete = len(numeric) >= landmark_cycle and (
        capacity[:landmark_cycle] > 0.0
    ).all()
    selected_cycles = cycle[full_window]
    selected_soh = capacity[full_window] / SNL_NOMINAL_CAPACITY_AH
    crossing_positions = np.flatnonzero(selected_soh <= 0.8)
    crossing = (
        int(selected_cycles[crossing_positions[0]])
        if len(crossing_positions)
        else None
    )
    followup = int(selected_cycles[-1]) if len(selected_cycles) else None

    if not prefix_complete:
        status = "prefix_incomplete"
        at_risk = False
    else:
        before = np.flatnonzero(selected_cycles <= landmark_cycle)
        if not len(before):
            status = "other_excluded_after_prefix"
            at_risk = False
        else:
            latest_soh = float(selected_soh[before[-1]])
            at_risk = latest_soh > 0.8 and (
                crossing is None or crossing > landmark_cycle
            )
            if not at_risk:
                status = "not_at_risk_at_landmark"
            elif crossing is not None:
                status = "observed_l80_after_landmark"
            elif followup is not None and followup > landmark_cycle:
                status = "right_censored"
            else:
                status = "outcome_missing"

    release: tuple[tuple[int, float, float, float, bool], ...] = ()
    if status in {"observed_l80_after_landmark", "right_censored"}:
        release = tuple(
            (
                int(cycle[index]),
                float(capacity[index]),
                float(min_voltage[index]),
                float(max_voltage[index]),
                bool(full_window[index]),
            )
            for index in range(landmark_cycle)
        )
    return SNLCellEvaluation(
        physical_cell_id=physical_cell_id,
        landmark_cycle=landmark_cycle,
        prefix_complete=bool(prefix_complete),
        at_risk_at_landmark=bool(at_risk),
        outcome_status=status,
        l80_cycle=crossing,
        followup_capacity_check_cycle=followup,
        released_prefix=release,
    )


def _release_snapshot_id(landmark_cycle: int) -> str:
    return (
        f"SNL_LFP_PREFIX_P{landmark_cycle}_FROM_BDAEFC02F6AB_"
        f"V0_{SNL_RELEASE_DATE.replace('-', '')}"
    )


def _prefix_frame(
    evaluations: Sequence[SNLCellEvaluation],
    *,
    landmark_cycle: int,
) -> pd.DataFrame:
    records: list[dict[str, object]] = []
    for evaluation in sorted(evaluations, key=lambda item: item.physical_cell_id):
        for cycle_index, capacity, min_voltage, max_voltage, is_check in (
            evaluation.released_prefix
        ):
            records.append(
                {
                    "source_family_id": SNL_SOURCE_FAMILY_ID,
                    "campaign_id": SNL_CAMPAIGN_ID,
                    "snapshot_id": _release_snapshot_id(landmark_cycle),
                    "physical_cell_id": evaluation.physical_cell_id,
                    "cycle_index": cycle_index,
                    "discharge_capacity_ah": capacity,
                    "min_voltage_v": min_voltage,
                    "max_voltage_v": max_voltage,
                    "q_ref_ah": SNL_NOMINAL_CAPACITY_AH,
                    "q_ref_rule_id": SNL_QREF_RULE_ID,
                    "is_full_window_capacity_check": is_check,
                    "capacity_rule_id": SNL_CAPACITY_RULE_ID,
                    "cycle_index_rule_id": SNL_CYCLE_INDEX_RULE_ID,
                    "upstream_snapshot_id": SNL_LOCAL_SNAPSHOT_ID,
                }
            )
    if not records:
        raise SNLPrefixReleaseError("SNL qualification produced an empty release")
    frame = pd.DataFrame.from_records(records, columns=PREFIX_COLUMNS)
    validate_early_cycle_rows(frame)
    return frame.sort_values(
        ["source_family_id", "physical_cell_id", "cycle_index"],
        kind="mergesort",
    ).reset_index(drop=True)


def qualify_snl_directory_landmark(
    source_directory: str | Path,
    *,
    landmark_cycle: int,
    snapshot_manifest_artifact: str | Path,
) -> SNLLandmarkQualification:
    """Verify all frozen bytes, then read only cycle_data numeric columns once."""

    source_root = Path(source_directory)
    load_and_verify_snl_manifest(source_root, snapshot_manifest_artifact)
    identities = inventory_snl_lfp_pairs(source_root)
    cycle_files = [item for item in identities if item.file_kind == "cycle_data"]
    evaluations: list[SNLCellEvaluation] = []
    for identity in cycle_files:
        frame = pd.read_csv(
            source_root / identity.relative_path,
            usecols=list(SOURCE_COLUMNS),
            encoding="utf-8-sig",
        )
        evaluations.append(
            evaluate_snl_cycle_frame(
                frame,
                physical_cell_id=identity.physical_cell_id,
                landmark_cycle=landmark_cycle,
            )
        )
    if len(evaluations) != 30:
        raise SNLPrefixReleaseError("SNL guardian did not evaluate all 30 cells")

    statuses = (
        "prefix_incomplete",
        "not_at_risk_at_landmark",
        "observed_l80_after_landmark",
        "right_censored",
        "outcome_missing",
        "other_excluded_after_prefix",
    )
    counts = {
        status: sum(item.outcome_status == status for item in evaluations)
        for status in statuses
    }
    prefix_complete = len(evaluations) - counts["prefix_incomplete"]
    at_risk = (
        counts["observed_l80_after_landmark"]
        + counts["right_censored"]
        + counts["outcome_missing"]
    )
    if prefix_complete != (
        at_risk
        + counts["not_at_risk_at_landmark"]
        + counts["other_excluded_after_prefix"]
    ):
        raise SNLPrefixReleaseError("SNL prefix count conservation failed")
    if at_risk != (
        counts["observed_l80_after_landmark"]
        + counts["right_censored"]
        + counts["outcome_missing"]
    ):
        raise SNLPrefixReleaseError("SNL at-risk count conservation failed")

    return SNLLandmarkQualification(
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
        other_excluded_after_prefix_count=counts[
            "other_excluded_after_prefix"
        ],
        observed_l80_cell_ids=frozenset(
            item.physical_cell_id
            for item in evaluations
            if item.outcome_status == "observed_l80_after_landmark"
        ),
        prefix_rows=_prefix_frame(evaluations, landmark_cycle=landmark_cycle),
    )


def write_snl_prefix_release(
    qualification: SNLLandmarkQualification,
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
        raise FileExistsError(f"refusing to overwrite SNL release files: {output}")

    qualification.prefix_rows.to_csv(
        prefix_path,
        index=False,
        columns=list(PREFIX_COLUMNS),
        lineterminator="\n",
    )
    size_bytes, file_sha256 = _sha256_file(prefix_path)
    persisted = pd.read_csv(prefix_path)
    if tuple(persisted.columns) != PREFIX_COLUMNS:
        raise SNLPrefixReleaseError("Persisted SNL prefix columns changed")
    validate_early_cycle_rows(persisted)
    frame_sha256 = canonical_frame_sha256(
        persisted,
        columns=sorted(PREFIX_COLUMNS),
        sort_by=["source_family_id", "physical_cell_id", "cycle_index"],
    )
    payload: dict[str, object] = {
        "schema_version": SNL_RELEASE_SCHEMA_VERSION,
        "release_snapshot_id": _release_snapshot_id(
            qualification.landmark_cycle
        ),
        "upstream_snapshot_id": SNL_LOCAL_SNAPSHOT_ID,
        "upstream_snapshot_manifest_sha256": SNL_MANIFEST_CONTENT_SHA256,
        "campaign_id": SNL_CAMPAIGN_ID,
        "source_family_id": SNL_SOURCE_FAMILY_ID,
        "intended_role": "development",
        "landmark_cycle": qualification.landmark_cycle,
        "rule_sha256": rule_sha256,
        "q_ref_rule_id": SNL_QREF_RULE_ID,
        "capacity_rule_id": SNL_CAPACITY_RULE_ID,
        "cycle_index_rule_id": SNL_CYCLE_INDEX_RULE_ID,
        "l80_rule_id": SNL_L80_RULE_ID,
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
            "source_snapshot_verified": True,
            "source_cycle_data_values_inspected": True,
            "source_timeseries_numeric_values_inspected": False,
            "individual_l80_or_followup_exported": False,
            "outcome_columns_absent": True,
            "only_exact_landmark_prefix_released": True,
            "p50_not_derived_from_p100": True,
            "direct_prefix_capable_after_release": True,
            "confirmation_eligible": False,
            "training_authorized_by_release": False,
        },
    }
    manifest = {**payload, "manifest_content_sha256": canonical_json_sha256(payload)}
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return manifest


class SNLReleasedPrefixReader:
    direct_read_capable = True

    def __init__(self, release_directory: str | Path) -> None:
        self._root = Path(release_directory)
        self._manifest = json.loads(
            (self._root / "release_manifest.json").read_text(encoding="utf-8")
        )
        self._validate_manifest()
        self.reader_id = (
            "lifetwin.snl_released_prefix_reader.v0.1:"
            f"p{self._manifest['landmark_cycle']}"
        )
        self.snapshot_id = str(self._manifest["release_snapshot_id"])

    @property
    def landmark_cycle(self) -> int:
        return int(self._manifest["landmark_cycle"])

    def _validate_manifest(self) -> None:
        payload = {
            key: value
            for key, value in self._manifest.items()
            if key != "manifest_content_sha256"
        }
        if self._manifest.get("schema_version") != SNL_RELEASE_SCHEMA_VERSION:
            raise SNLPrefixReleaseError("SNL release schema changed")
        if canonical_json_sha256(payload) != self._manifest.get(
            "manifest_content_sha256"
        ):
            raise SNLPrefixReleaseError("SNL release manifest hash changed")
        if self._manifest.get("upstream_snapshot_id") != SNL_LOCAL_SNAPSHOT_ID:
            raise SNLPrefixReleaseError("SNL release upstream changed")
        landmark = self._manifest.get("landmark_cycle")
        if landmark not in MAIN_LANDMARK_CYCLES or self._manifest.get(
            "release_snapshot_id"
        ) != _release_snapshot_id(int(landmark)):
            raise SNLPrefixReleaseError("SNL release landmark changed")
        assertions = self._manifest.get("assertions")
        if not isinstance(assertions, Mapping):
            raise SNLPrefixReleaseError("SNL release assertions are missing")
        if assertions.get("individual_l80_or_followup_exported") is not False:
            raise SNLPrefixReleaseError("SNL release exported outcomes")
        if assertions.get("source_timeseries_numeric_values_inspected") is not False:
            raise SNLPrefixReleaseError("SNL release inspected timeseries values")
        if assertions.get("training_authorized_by_release") is not False:
            raise SNLPrefixReleaseError("SNL release authorizes training")

    def read_prefix(self, landmark_cycle: int) -> pd.DataFrame:
        if landmark_cycle != self.landmark_cycle:
            raise EarlyCycleContractError(
                "SNL release only permits its exact landmark"
            )
        file_info = self._manifest.get("prefix_file")
        if not isinstance(file_info, Mapping) or file_info.get(
            "relative_path"
        ) != "prefix_rows.csv":
            raise SNLPrefixReleaseError("SNL prefix path changed")
        path = self._root / "prefix_rows.csv"
        size_bytes, sha256 = _sha256_file(path)
        if size_bytes != file_info.get("size_bytes") or sha256 != file_info.get(
            "sha256"
        ):
            raise SNLPrefixReleaseError("SNL prefix bytes changed")
        frame = pd.read_csv(path)
        if tuple(frame.columns) != PREFIX_COLUMNS:
            raise SNLPrefixReleaseError("SNL prefix columns changed")
        validate_early_cycle_rows(frame)
        if set(frame["snapshot_id"].astype(str)) != {self.snapshot_id}:
            raise SNLPrefixReleaseError("SNL release snapshot changed")
        if int(frame["cycle_index"].max()) != landmark_cycle:
            raise SNLPrefixReleaseError("SNL release maximum cycle changed")
        canonical_hash = canonical_frame_sha256(
            frame,
            columns=sorted(PREFIX_COLUMNS),
            sort_by=["source_family_id", "physical_cell_id", "cycle_index"],
        )
        if canonical_hash != file_info.get("canonical_frame_sha256"):
            raise SNLPrefixReleaseError("SNL prefix canonical hash changed")
        return frame


def _utc_timestamp(value: datetime | None = None) -> str:
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise SNLPrefixReleaseError("timestamp must be timezone-aware")
    return current.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace(
        "+00:00", "Z"
    )


def build_snl_qualification_summary(
    qualifications: Mapping[int, SNLLandmarkQualification],
    *,
    release_manifests: Mapping[int, Mapping[str, object]],
    rule_sha256: str,
    generated_at: datetime | None = None,
) -> tuple[pd.DataFrame, dict[str, object]]:
    if set(qualifications) != set(MAIN_LANDMARK_CYCLES) or set(
        release_manifests
    ) != set(MAIN_LANDMARK_CYCLES):
        raise SNLPrefixReleaseError("SNL summary requires independent p50 and p100")
    common_observed = set.intersection(
        *(
            set(qualifications[prefix].observed_l80_cell_ids)
            for prefix in MAIN_LANDMARK_CYCLES
        )
    )
    bundle_payload = {
        "schema_version": "lifetwin.snl_lfp_qualification_bundle.v0.1",
        "source_snapshot_id": SNL_LOCAL_SNAPSHOT_ID,
        "source_manifest_content_sha256": SNL_MANIFEST_CONTENT_SHA256,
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
                "qualification_schema_version": SNL_QUALIFICATION_SCHEMA_VERSION,
                "campaign_id": SNL_CAMPAIGN_ID,
                "source_family_id": SNL_SOURCE_FAMILY_ID,
                "snapshot_id": SNL_LOCAL_SNAPSHOT_ID,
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
                "q_ref_rule_id": SNL_QREF_RULE_ID,
                "l80_rule_id": SNL_L80_RULE_ID,
                "minimum_sample_gate_id": SNL_MINIMUM_SAMPLE_GATE_ID,
                "qualification_pass": str(count_gate_pass).lower(),
                "manifest_sha256": bundle_sha256,
                "generated_at_utc": timestamp,
                "gate_executor_id": SNL_GATE_EXECUTOR_ID,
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


def build_snl_prefix_releases(
    source_directory: str | Path,
    output_root: str | Path,
    *,
    rule_artifact: str | Path,
    snapshot_manifest_artifact: str | Path,
    header_schema_artifact: str | Path,
    generated_at: datetime | None = None,
) -> dict[str, object]:
    rule_sha256 = verify_snl_rule_artifact(rule_artifact)
    verify_snl_header_artifact(header_schema_artifact)
    qualifications: dict[int, SNLLandmarkQualification] = {}
    manifests: dict[int, dict[str, object]] = {}
    receipts: dict[int, dict[str, object]] = {}
    from lifetwin.data.prefix_readers import read_prefix_with_receipt

    root = Path(output_root)
    if root.exists() and any(root.iterdir()):
        raise FileExistsError(f"refusing non-empty SNL output: {root}")
    root.mkdir(parents=True, exist_ok=True)
    for prefix in MAIN_LANDMARK_CYCLES:
        qualification = qualify_snl_directory_landmark(
            source_directory,
            landmark_cycle=prefix,
            snapshot_manifest_artifact=snapshot_manifest_artifact,
        )
        release_directory = root / f"p{prefix}"
        manifest = write_snl_prefix_release(
            qualification,
            release_directory,
            rule_sha256=rule_sha256,
        )
        reader = SNLReleasedPrefixReader(release_directory)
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
    summary, bundle = build_snl_qualification_summary(
        qualifications,
        release_manifests=manifests,
        rule_sha256=rule_sha256,
        generated_at=generated_at,
    )
    return {
        "schema_version": "lifetwin.snl_lfp_prefix_release_audit.v0.1",
        "generated_at_utc": summary.iloc[0]["generated_at_utc"],
        "campaign_id": SNL_CAMPAIGN_ID,
        "source_family_id": SNL_SOURCE_FAMILY_ID,
        "source_snapshot_id": SNL_LOCAL_SNAPSHOT_ID,
        "source_manifest_content_sha256": SNL_MANIFEST_CONTENT_SHA256,
        "rule_sha256": rule_sha256,
        "qualification_summary": summary,
        "qualification_bundle": bundle,
        "release_manifests": manifests,
        "prefix_read_receipts": receipts,
        "access_assertions": {
            "source_snapshot_hash_verification_passes": 2,
            "source_cycle_data_file_parse_count": 60,
            "source_timeseries_numeric_file_parse_count": 0,
            "capacity_and_voltage_values_inspected": True,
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
