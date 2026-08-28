from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
from typing import Mapping
from zipfile import ZipFile

import pandas as pd

from lifetwin.data.early_cycle_contract import (
    MAIN_LANDMARK_CYCLES,
    EarlyCycleContractError,
    validate_early_cycle_rows,
)
from lifetwin.data.hust_schema_probe import (
    MAX_HUST_UNCOMPRESSED_ENTRY_BYTES,
    load_primitive_pickle,
    probe_hust_object,
)
from lifetwin.data.hust_snapshot import (
    HUST_CAMPAIGN_ID,
    HUST_SOURCE_FAMILY_ID,
    audit_frozen_hust_zenodo_snapshot,
)
from lifetwin.data.integrity import canonical_frame_sha256, canonical_json_sha256


HUST_NOMINAL_CAPACITY_AH = 1.1
HUST_QREF_RULE_ID = "HUST_NOMINAL_1P1AH_RSC_D2EE01676A_V0"
HUST_CAPACITY_RULE_ID = "HUST_MAX_DISCHARGE_CAPACITY_PER_SEQUENCE_CYCLE_V0"
HUST_CYCLE_INDEX_RULE_ID = "HUST_ONE_BASED_SEQUENCE_ORDER_V0"
HUST_L80_RULE_ID = "first_observed_soh_le_0p8_no_interpolation_v1"
HUST_MINIMUM_SAMPLE_GATE_ID = "MAIN_LODO_MIN25_V0_20260822"
HUST_GATE_EXECUTOR_ID = "lifetwin.hust_prefix_guardian.v0.1"
HUST_RULE_SCHEMA_VERSION = "lifetwin.hust_qualification_rule.v0.1"
HUST_RELEASE_SCHEMA_VERSION = "lifetwin.hust_prefix_release.v0.1"
HUST_QUALIFICATION_SCHEMA_VERSION = "early-cycle-qualification-v0.2"
HUST_RELEASE_DATE = "2026-08-22"
HUST_SOURCE_SNAPSHOT_ID = (
    "ZENODO_19688272_HUST_MD5_DE6B6D1B0B20616FBB96C72F3231C082"
)
HUST_SOURCE_ARCHIVE_SHA256 = (
    "d6e0be705b3d74bbac2034feb267a0e50ef28c7ae08392ef4c1d847bd633a73c"
)
HUST_SOURCE_ARCHIVE_URI = "https://zenodo.org/records/19688272/files/HUST.zip"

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


class HustPrefixReleaseError(ValueError):
    """Raised when the guarded HUST qualification or release fails closed."""


@dataclass(frozen=True)
class HustCellEvaluation:
    physical_cell_id: str
    landmark_cycle: int
    prefix_complete: bool
    at_risk_at_landmark: bool
    outcome_status: str
    l80_cycle: int | None
    followup_cycle: int
    released_prefix: tuple[tuple[int, float], ...]


@dataclass(frozen=True)
class HustLandmarkQualification:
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


def hust_qualification_rule() -> dict[str, object]:
    """Return the result-independent HUST rule frozen before capacity access."""

    return {
        "schema_version": HUST_RULE_SCHEMA_VERSION,
        "rule_id": "HUST_PREFIX_AND_L80_QUALIFICATION_V0_20260822",
        "campaign_id": HUST_CAMPAIGN_ID,
        "source_family_id": HUST_SOURCE_FAMILY_ID,
        "source_snapshot_id": HUST_SOURCE_SNAPSHOT_ID,
        "source_archive_sha256": HUST_SOURCE_ARCHIVE_SHA256,
        "evidence": {
            "primary_paper_doi": "10.1039/D2EE01676A",
            "primary_dataset_doi": "10.17632/nsc7hnsg4s.2",
            "processed_snapshot_doi": "10.5281/zenodo.19688272",
            "published_nominal_capacity_ah": HUST_NOMINAL_CAPACITY_AH,
            "published_failure_definition": (
                "maximum discharge capacity first reaches 80 percent of nominal"
            ),
            "official_preprocessor_commit_observed": (
                "3b17bb53202e10711deae0448c91f84144bb3dd9"
            ),
            "official_preprocessor_sha256": (
                "88c2dc696d20b1fe08d56aa0d3f13783567775e72b14bbbfc08f5fa71040bd5e"
            ),
            "exact_zenodo_producer_commit_proven": False,
        },
        "rules": {
            "landmark_cycles": list(MAIN_LANDMARK_CYCLES),
            "cycle_index_rule_id": HUST_CYCLE_INDEX_RULE_ID,
            "cycle_index_definition": (
                "one-based order in processed cycle_data; stored cycle_number is "
                "not used as the canonical coordinate"
            ),
            "q_ref_rule_id": HUST_QREF_RULE_ID,
            "q_ref_ah": HUST_NOMINAL_CAPACITY_AH,
            "q_ref_definition": "fixed published nominal capacity for all 77 cells",
            "capacity_rule_id": HUST_CAPACITY_RULE_ID,
            "per_cycle_capacity_definition": (
                "maximum finite non-negative value in discharge_capacity_in_Ah"
            ),
            "invalid_capacity_policy": (
                "reject the complete qualification run on bool, non-numeric, "
                "non-finite, negative, empty, or non-positive cycle maximum"
            ),
            "soh_definition": "per_cycle_discharge_capacity_ah / 1.1",
            "l80_rule_id": HUST_L80_RULE_ID,
            "l80_definition": "first observed sequence cycle with SOH <= 0.8",
            "threshold_inclusive": True,
            "interpolation": False,
            "extrapolation": False,
            "monotonic_repair": False,
            "recovery_policy": (
                "an earlier observed SOH <= 0.8 remains the L80 event even if a "
                "later recorded capacity recovers"
            ),
            "right_censor_definition": (
                "no observed L80 and at least one recorded sequence cycle after p"
            ),
            "outcome_missing_definition": (
                "at risk at p but no recorded sequence cycle after p"
            ),
            "complete_prefix_definition": "exact sequence positions 1 through p",
            "at_risk_definition": (
                "complete prefix, SOH(p) > 0.8, and no observed L80 at or before p"
            ),
            "release_population_definition": (
                "at risk at p with observed post-p L80 or right-censored post-p "
                "follow-up"
            ),
            "separate_prefix_rule": (
                "p50 and p100 are each reread from the frozen source archive and "
                "written to different prefix-only packages; p50 is never cut from "
                "the p100 package"
            ),
            "minimum_sample_gate_id": HUST_MINIMUM_SAMPLE_GATE_ID,
            "minimum_at_risk_per_prefix": 25,
            "minimum_observed_l80_after_landmark_per_prefix": 25,
            "minimum_common_p50_p100_observed_l80": 25,
        },
        "custody": {
            "allowed_role": "development",
            "full_object_guardian_materialization": True,
            "prefix_release_direct_read_capable_after_derivation": True,
            "confirmation_eligible": False,
            "individual_l80_exported": False,
            "training_authorized_by_rule": False,
        },
    }


def hust_qualification_rule_sha256() -> str:
    return canonical_json_sha256(hust_qualification_rule())


def verify_frozen_hust_rule_artifact(path: str | Path) -> str:
    artifact_path = Path(path)
    observed = json.loads(artifact_path.read_text(encoding="utf-8"))
    expected = hust_qualification_rule()
    if observed != expected:
        raise HustPrefixReleaseError(
            "HUST rule artifact differs from the pre-capacity frozen rule"
        )
    return canonical_json_sha256(observed)


def _strict_numeric(value: object, *, context: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise HustPrefixReleaseError(f"{context} must be an exact numeric scalar")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise HustPrefixReleaseError(f"{context} must be finite")
    return numeric


def _cycle_discharge_capacity(cycle: Mapping[str, object], *, context: str) -> float:
    values = cycle.get("discharge_capacity_in_Ah")
    if type(values) is not list or not values:
        raise HustPrefixReleaseError(
            f"{context}.discharge_capacity_in_Ah must be a non-empty exact list"
        )
    numeric = [
        _strict_numeric(value, context=f"{context}.discharge_capacity_in_Ah")
        for value in values
    ]
    if any(value < 0.0 for value in numeric):
        raise HustPrefixReleaseError(f"{context} contains negative capacity")
    maximum = max(numeric)
    if maximum <= 0.0:
        raise HustPrefixReleaseError(
            f"{context} has a non-positive maximum discharge capacity"
        )
    return maximum


def evaluate_hust_object(
    value: object,
    *,
    expected_cell_id: str,
    landmark_cycle: int,
) -> HustCellEvaluation:
    """Evaluate one cell in memory; callers must not serialize per-cell outcomes."""

    if landmark_cycle not in MAIN_LANDMARK_CYCLES:
        raise HustPrefixReleaseError(
            f"landmark_cycle must be one of {MAIN_LANDMARK_CYCLES}"
        )
    probe_hust_object(value, expected_cell_id=expected_cell_id)
    if type(value) is not dict:
        raise HustPrefixReleaseError("HUST object must be an exact dict")
    nominal = _strict_numeric(
        value["nominal_capacity_in_Ah"], context="nominal_capacity_in_Ah"
    )
    if not math.isclose(
        nominal, HUST_NOMINAL_CAPACITY_AH, rel_tol=0.0, abs_tol=1e-12
    ):
        raise HustPrefixReleaseError(
            "stored nominal capacity differs from the frozen 1.1 Ah Q_ref"
        )

    cycle_data = value["cycle_data"]
    assert type(cycle_data) is list
    capacities = tuple(
        _cycle_discharge_capacity(
            cycle,
            context=f"{expected_cell_id}.cycle_data[{sequence_index - 1}]",
        )
        for sequence_index, cycle in enumerate(cycle_data, start=1)
    )
    crossing = next(
        (
            sequence_index
            for sequence_index, capacity in enumerate(capacities, start=1)
            if capacity / HUST_NOMINAL_CAPACITY_AH <= 0.8
        ),
        None,
    )
    followup = len(capacities)
    prefix_complete = followup >= landmark_cycle
    if not prefix_complete:
        return HustCellEvaluation(
            physical_cell_id=expected_cell_id,
            landmark_cycle=landmark_cycle,
            prefix_complete=False,
            at_risk_at_landmark=False,
            outcome_status="prefix_incomplete",
            l80_cycle=crossing,
            followup_cycle=followup,
            released_prefix=(),
        )

    soh_at_landmark = capacities[landmark_cycle - 1] / HUST_NOMINAL_CAPACITY_AH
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

    release = ()
    if status in {"observed_l80_after_landmark", "right_censored"}:
        release = tuple(enumerate(capacities[:landmark_cycle], start=1))
    return HustCellEvaluation(
        physical_cell_id=expected_cell_id,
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
        f"HUST_PREFIX_P{landmark_cycle}_FROM_D6E0BE705B3D_"
        f"V0_{HUST_RELEASE_DATE.replace('-', '')}"
    )


def _prefix_frame(
    evaluations: list[HustCellEvaluation], *, landmark_cycle: int
) -> pd.DataFrame:
    release_snapshot_id = _release_snapshot_id(landmark_cycle)
    records: list[dict[str, object]] = []
    for evaluation in sorted(evaluations, key=lambda item: item.physical_cell_id):
        for cycle_index, capacity in evaluation.released_prefix:
            records.append(
                {
                    "source_family_id": HUST_SOURCE_FAMILY_ID,
                    "campaign_id": HUST_CAMPAIGN_ID,
                    "snapshot_id": release_snapshot_id,
                    "physical_cell_id": evaluation.physical_cell_id,
                    "cycle_index": cycle_index,
                    "discharge_capacity_ah": capacity,
                    "q_ref_ah": HUST_NOMINAL_CAPACITY_AH,
                    "q_ref_rule_id": HUST_QREF_RULE_ID,
                    "soh": capacity / HUST_NOMINAL_CAPACITY_AH,
                    "capacity_rule_id": HUST_CAPACITY_RULE_ID,
                    "cycle_index_rule_id": HUST_CYCLE_INDEX_RULE_ID,
                    "upstream_snapshot_id": HUST_SOURCE_SNAPSHOT_ID,
                }
            )
    if not records:
        raise HustPrefixReleaseError("HUST qualification produced an empty release")
    frame = pd.DataFrame.from_records(records, columns=PREFIX_COLUMNS)
    validate_early_cycle_rows(frame)
    return frame.sort_values(
        ["source_family_id", "physical_cell_id", "cycle_index"],
        kind="mergesort",
    ).reset_index(drop=True)


def qualify_hust_archive_landmark(
    archive_path: str | Path,
    *,
    landmark_cycle: int,
    frozen_snapshot: Mapping[str, object] | None = None,
) -> HustLandmarkQualification:
    """Reread all source objects for exactly one landmark and retain no full curves."""

    path = Path(archive_path)
    frozen = (
        dict(frozen_snapshot)
        if frozen_snapshot is not None
        else audit_frozen_hust_zenodo_snapshot(path)
    )
    if frozen.get("snapshot_id") != HUST_SOURCE_SNAPSHOT_ID:
        raise HustPrefixReleaseError("HUST snapshot identity changed")
    if frozen.get("archive_sha256") != HUST_SOURCE_ARCHIVE_SHA256:
        raise HustPrefixReleaseError("HUST archive SHA-256 changed")

    evaluations: list[HustCellEvaluation] = []
    with ZipFile(path) as archive:
        entries = sorted(
            (info for info in archive.infolist() if not info.is_dir()),
            key=lambda info: info.filename,
        )
        for info in entries:
            if info.file_size > MAX_HUST_UNCOMPRESSED_ENTRY_BYTES:
                raise HustPrefixReleaseError(
                    f"HUST entry exceeds the frozen guardian budget: {info.filename}"
                )
            expected_cell_id = PurePosixPath(info.filename).stem
            with archive.open(info, "r") as stream:
                value = load_primitive_pickle(stream)
            evaluation = evaluate_hust_object(
                value,
                expected_cell_id=expected_cell_id,
                landmark_cycle=landmark_cycle,
            )
            evaluations.append(evaluation)
            del value

    total = len(evaluations)
    expected_total = int(frozen["inventory"]["physical_cell_count"])
    if total != expected_total:
        raise HustPrefixReleaseError(
            "HUST guardian did not evaluate every frozen physical cell"
        )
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
    prefix_complete = total - counts["prefix_incomplete"]
    at_risk = (
        counts["observed_l80_after_landmark"]
        + counts["right_censored"]
        + counts["outcome_missing"]
    )
    if prefix_complete != at_risk + counts["not_at_risk_at_landmark"]:
        raise HustPrefixReleaseError("HUST landmark count conservation failed")
    return HustLandmarkQualification(
        landmark_cycle=landmark_cycle,
        physical_cells_total=total,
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


def _sha256_file(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return path.stat().st_size, digest.hexdigest()


def write_hust_prefix_release(
    qualification: HustLandmarkQualification,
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
        raise FileExistsError(f"refusing to overwrite HUST release files: {output}")

    qualification.prefix_rows.to_csv(
        prefix_path,
        index=False,
        columns=list(PREFIX_COLUMNS),
        lineterminator="\n",
    )
    size_bytes, file_sha256 = _sha256_file(prefix_path)
    persisted_frame = pd.read_csv(prefix_path)
    if tuple(persisted_frame.columns) != PREFIX_COLUMNS:
        raise HustPrefixReleaseError("Persisted HUST prefix columns changed")
    validate_early_cycle_rows(persisted_frame)
    frame_sha256 = canonical_frame_sha256(
        persisted_frame,
        columns=sorted(PREFIX_COLUMNS),
        sort_by=["source_family_id", "physical_cell_id", "cycle_index"],
    )
    payload: dict[str, object] = {
        "schema_version": HUST_RELEASE_SCHEMA_VERSION,
        "release_snapshot_id": _release_snapshot_id(
            qualification.landmark_cycle
        ),
        "upstream_snapshot_id": HUST_SOURCE_SNAPSHOT_ID,
        "upstream_archive_sha256": HUST_SOURCE_ARCHIVE_SHA256,
        "campaign_id": HUST_CAMPAIGN_ID,
        "source_family_id": HUST_SOURCE_FAMILY_ID,
        "intended_role": "development",
        "landmark_cycle": qualification.landmark_cycle,
        "rule_sha256": rule_sha256,
        "q_ref_rule_id": HUST_QREF_RULE_ID,
        "capacity_rule_id": HUST_CAPACITY_RULE_ID,
        "cycle_index_rule_id": HUST_CYCLE_INDEX_RULE_ID,
        "l80_rule_id": HUST_L80_RULE_ID,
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
            "source_full_objects_materialized_by_guardian": True,
            "source_globals_and_persistent_references_denied": True,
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


class HustReleasedPrefixReader:
    """Direct-prefix adapter over a physically isolated exact-p CSV release."""

    direct_read_capable = True

    def __init__(self, release_directory: str | Path) -> None:
        self._root = Path(release_directory)
        manifest_path = self._root / "release_manifest.json"
        self._manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self._validate_manifest()
        self.reader_id = (
            "lifetwin.hust_released_prefix_reader.v0.1:"
            f"p{self._manifest['landmark_cycle']}"
        )
        self.snapshot_id = str(self._manifest["release_snapshot_id"])

    @property
    def landmark_cycle(self) -> int:
        return int(self._manifest["landmark_cycle"])

    def _validate_manifest(self) -> None:
        manifest = self._manifest
        content_hash = manifest.get("manifest_content_sha256")
        payload = {
            key: value
            for key, value in manifest.items()
            if key != "manifest_content_sha256"
        }
        if manifest.get("schema_version") != HUST_RELEASE_SCHEMA_VERSION:
            raise HustPrefixReleaseError("HUST release schema changed")
        if canonical_json_sha256(payload) != content_hash:
            raise HustPrefixReleaseError("HUST release manifest hash changed")
        if manifest.get("upstream_snapshot_id") != HUST_SOURCE_SNAPSHOT_ID:
            raise HustPrefixReleaseError("HUST release upstream snapshot changed")
        if manifest.get("upstream_archive_sha256") != HUST_SOURCE_ARCHIVE_SHA256:
            raise HustPrefixReleaseError("HUST release upstream SHA-256 changed")
        if manifest.get("landmark_cycle") not in MAIN_LANDMARK_CYCLES:
            raise HustPrefixReleaseError("HUST release landmark is unsupported")
        if manifest.get("release_snapshot_id") != _release_snapshot_id(
            int(manifest["landmark_cycle"])
        ):
            raise HustPrefixReleaseError("HUST release snapshot ID changed")
        assertions = manifest.get("assertions")
        if not isinstance(assertions, dict) or not all(
            assertions.get(name) is True
            for name in (
                "individual_l80_or_followup_exported",
                "outcome_columns_absent",
                "only_exact_landmark_prefix_released",
                "p50_not_derived_from_p100",
                "direct_prefix_capable_after_release",
            )
            if name != "individual_l80_or_followup_exported"
        ):
            raise HustPrefixReleaseError("HUST release assertions are incomplete")
        if assertions.get("individual_l80_or_followup_exported") is not False:
            raise HustPrefixReleaseError("HUST release claims individual outcomes")
        if assertions.get("training_authorized_by_release") is not False:
            raise HustPrefixReleaseError("HUST release cannot authorize training")

    def read_prefix(self, landmark_cycle: int) -> pd.DataFrame:
        if landmark_cycle != self.landmark_cycle:
            raise EarlyCycleContractError(
                "Released HUST package only permits its exact frozen landmark"
            )
        file_info = self._manifest["prefix_file"]
        if not isinstance(file_info, dict):
            raise HustPrefixReleaseError("HUST release file metadata is invalid")
        relative_path = PurePosixPath(str(file_info.get("relative_path", "")))
        if relative_path.as_posix() != "prefix_rows.csv":
            raise HustPrefixReleaseError("HUST release path changed")
        prefix_path = self._root / "prefix_rows.csv"
        size_bytes, sha256 = _sha256_file(prefix_path)
        if size_bytes != file_info.get("size_bytes") or sha256 != file_info.get(
            "sha256"
        ):
            raise HustPrefixReleaseError("HUST prefix release bytes changed")
        frame = pd.read_csv(prefix_path)
        if tuple(frame.columns) != PREFIX_COLUMNS:
            raise HustPrefixReleaseError("HUST prefix columns changed")
        validate_early_cycle_rows(frame)
        if set(frame["snapshot_id"].astype(str)) != {self.snapshot_id}:
            raise HustPrefixReleaseError("HUST prefix snapshot identity changed")
        if set(frame["upstream_snapshot_id"].astype(str)) != {
            HUST_SOURCE_SNAPSHOT_ID
        }:
            raise HustPrefixReleaseError("HUST prefix upstream identity changed")
        if int(frame["cycle_index"].max()) != landmark_cycle:
            raise HustPrefixReleaseError("HUST prefix maximum cycle changed")
        canonical_hash = canonical_frame_sha256(
            frame,
            columns=sorted(PREFIX_COLUMNS),
            sort_by=["source_family_id", "physical_cell_id", "cycle_index"],
        )
        if canonical_hash != file_info.get("canonical_frame_sha256"):
            raise HustPrefixReleaseError("HUST prefix canonical hash changed")
        return frame


def _utc_timestamp(value: datetime | None = None) -> str:
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise HustPrefixReleaseError("generated timestamp must be timezone-aware")
    return current.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace(
        "+00:00", "Z"
    )


def build_hust_qualification_summary(
    qualifications: Mapping[int, HustLandmarkQualification],
    *,
    release_manifests: Mapping[int, Mapping[str, object]],
    generated_at: datetime | None = None,
) -> tuple[pd.DataFrame, dict[str, object]]:
    if set(qualifications) != set(MAIN_LANDMARK_CYCLES):
        raise HustPrefixReleaseError("HUST summary requires separate p50 and p100 runs")
    if set(release_manifests) != set(MAIN_LANDMARK_CYCLES):
        raise HustPrefixReleaseError("HUST summary requires both release manifests")

    common_observed = set.intersection(
        *(
            set(qualifications[prefix].observed_l80_cell_ids)
            for prefix in MAIN_LANDMARK_CYCLES
        )
    )
    bundle_payload = {
        "schema_version": "lifetwin.hust_qualification_bundle.v0.1",
        "source_snapshot_id": HUST_SOURCE_SNAPSHOT_ID,
        "source_archive_sha256": HUST_SOURCE_ARCHIVE_SHA256,
        "rule_sha256": hust_qualification_rule_sha256(),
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
                "qualification_schema_version": HUST_QUALIFICATION_SCHEMA_VERSION,
                "campaign_id": HUST_CAMPAIGN_ID,
                "source_family_id": HUST_SOURCE_FAMILY_ID,
                "snapshot_id": HUST_SOURCE_SNAPSHOT_ID,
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
                "q_ref_rule_id": HUST_QREF_RULE_ID,
                "l80_rule_id": HUST_L80_RULE_ID,
                "minimum_sample_gate_id": HUST_MINIMUM_SAMPLE_GATE_ID,
                "qualification_pass": str(count_gate_pass).lower(),
                "manifest_sha256": bundle_sha256,
                "generated_at_utc": timestamp,
                "gate_executor_id": HUST_GATE_EXECUTOR_ID,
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


def build_hust_prefix_releases(
    archive_path: str | Path,
    output_root: str | Path,
    *,
    rule_artifact: str | Path,
    generated_at: datetime | None = None,
) -> dict[str, object]:
    """Run two independent source reads and return aggregate-only audit material."""

    rule_sha256 = verify_frozen_hust_rule_artifact(rule_artifact)
    frozen = audit_frozen_hust_zenodo_snapshot(archive_path)
    qualifications: dict[int, HustLandmarkQualification] = {}
    manifests: dict[int, dict[str, object]] = {}
    receipts: dict[int, dict[str, object]] = {}

    from lifetwin.data.prefix_readers import read_prefix_with_receipt

    root = Path(output_root)
    if root.exists() and any(root.iterdir()):
        raise FileExistsError(f"refusing to overwrite non-empty HUST output: {root}")
    root.mkdir(parents=True, exist_ok=True)
    for prefix in MAIN_LANDMARK_CYCLES:
        qualification = qualify_hust_archive_landmark(
            archive_path,
            landmark_cycle=prefix,
            frozen_snapshot=frozen,
        )
        release_directory = root / f"p{prefix}"
        manifest = write_hust_prefix_release(
            qualification,
            release_directory,
            rule_sha256=rule_sha256,
        )
        reader = HustReleasedPrefixReader(release_directory)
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

    summary, bundle = build_hust_qualification_summary(
        qualifications,
        release_manifests=manifests,
        generated_at=generated_at,
    )
    return {
        "schema_version": "lifetwin.hust_prefix_release_audit.v0.1",
        "generated_at_utc": summary.iloc[0]["generated_at_utc"],
        "campaign_id": HUST_CAMPAIGN_ID,
        "source_family_id": HUST_SOURCE_FAMILY_ID,
        "source_snapshot_id": HUST_SOURCE_SNAPSHOT_ID,
        "source_archive_sha256": HUST_SOURCE_ARCHIVE_SHA256,
        "rule_sha256": rule_sha256,
        "qualification_summary": summary,
        "qualification_bundle": bundle,
        "release_manifests": manifests,
        "prefix_read_receipts": receipts,
        "access_assertions": {
            "source_archive_full_object_passes": 2,
            "source_pkl_entries_primitive_deserialized": 154,
            "capacity_values_inspected": True,
            "individual_full_curve_exported": False,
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
