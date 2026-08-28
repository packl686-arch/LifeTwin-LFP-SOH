from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
from typing import Mapping
from zipfile import ZipFile

import numpy as np
import pandas as pd

from lifetwin.data.early_cycle_contract import (
    MAIN_LANDMARK_CYCLES,
    EarlyCycleContractError,
    validate_early_cycle_rows,
)
from lifetwin.data.hust_original_schema_probe import (
    MAX_HUST_ORIGINAL_UNCOMPRESSED_ENTRY_BYTES,
    load_hust_original_allowlisted_pickle,
    probe_hust_original_object_structure,
)
from lifetwin.data.hust_prefix_release import (
    PREFIX_COLUMNS,
    QUALIFICATION_COLUMNS,
    HustCellEvaluation,
    HustLandmarkQualification,
)
from lifetwin.data.hust_snapshot import (
    HUST_CAMPAIGN_ID,
    HUST_MENDELEY_ARCHIVE_SHA256,
    HUST_SOURCE_FAMILY_ID,
    audit_hust_mendeley_original_transport,
)
from lifetwin.data.integrity import canonical_frame_sha256, canonical_json_sha256


HUST_ORIGINAL_SNAPSHOT_ID = (
    "MENDELEY_V2_HUST_SHA256_"
    "071D24617153693B0D29059568525E620F6AF6512ACC9D00C98C7ADCF15125DB"
)
HUST_ORIGINAL_NOMINAL_CAPACITY_MAH = 1_100.0
HUST_ORIGINAL_NOMINAL_CAPACITY_AH = 1.1
HUST_ORIGINAL_QREF_RULE_ID = "HUST_ORIGINAL_NOMINAL_1100MAH_V0"
HUST_ORIGINAL_DQ_UNIT_RULE_ID = "HUST_ORIGINAL_DQ_MAH_FROM_AUTHOR_CODE_V0"
HUST_ORIGINAL_CAPACITY_RULE_ID = "HUST_ORIGINAL_DQ_BY_EXACT_CYCLE_KEY_V0"
HUST_ORIGINAL_CYCLE_INDEX_RULE_ID = "HUST_ORIGINAL_EXACT_ONE_BASED_DQ_KEY_V0"
HUST_ORIGINAL_L80_RULE_ID = "first_observed_soh_le_0p8_no_interpolation_v1"
HUST_ORIGINAL_MINIMUM_SAMPLE_GATE_ID = "MAIN_LODO_MIN25_V0_20260822"
HUST_ORIGINAL_GATE_EXECUTOR_ID = "lifetwin.hust_original_prefix_guardian.v0.1"
HUST_ORIGINAL_RULE_SCHEMA_VERSION = (
    "lifetwin.hust_original_qualification_rule.v0.1"
)
HUST_ORIGINAL_RELEASE_SCHEMA_VERSION = (
    "lifetwin.hust_original_prefix_release.v0.1"
)
HUST_ORIGINAL_QUALIFICATION_SCHEMA_VERSION = "early-cycle-qualification-v0.2"
HUST_ORIGINAL_RELEASE_DATE = "2026-08-23"


class HustOriginalPrefixReleaseError(ValueError):
    """Raised when the original HUST qualification path fails closed."""


def hust_original_qualification_rule() -> dict[str, object]:
    """Return the result-independent rule frozen before raw dq values are read."""

    return {
        "schema_version": HUST_ORIGINAL_RULE_SCHEMA_VERSION,
        "rule_id": "HUST_MENDELEY_ORIGINAL_PREFIX_AND_L80_V0_20260823",
        "campaign_id": HUST_CAMPAIGN_ID,
        "source_family_id": HUST_SOURCE_FAMILY_ID,
        "source_snapshot_id": HUST_ORIGINAL_SNAPSHOT_ID,
        "source_archive_sha256": HUST_MENDELEY_ARCHIVE_SHA256,
        "evidence": {
            "primary_paper_doi": "10.1039/D2EE01676A",
            "primary_dataset_doi": "10.17632/nsc7hnsg4s.2",
            "published_nominal_capacity_ah": HUST_ORIGINAL_NOMINAL_CAPACITY_AH,
            "published_failure_definition": (
                "maximum discharge capacity first reaches 80 percent of nominal"
            ),
            "official_author_code_commit_observed": (
                "8e9073edbc54c2620b5356e601a5d48abf70573d"
            ),
            "official_common_py_sha256": (
                "a7a2f61bbefeb710fc5929ddf35cbe165a079382f3542967eee7fa1759805a6e"
            ),
            "official_wx_notebook_sha256": (
                "cb07ccde4b2755ea8ac4374bf9d280a012ecac39da6d1b3d219a3167edc667dc"
            ),
            "dq_unit_inference": (
                "authors consume A['dq'] as capacity labels; the official notebook "
                "uses q_low=610, q_upp=1190, cap_factor=1190, and the frozen raw "
                "schema names Capacity (mAh); therefore dq is interpreted as mAh"
            ),
            "raw_object_schema_probe_sha256": (
                "3dfd3ec6ecb7b9cc0d750d3e2b754c3de19dd8c06b7b9b9139512d3284f69e91"
            ),
        },
        "rules": {
            "landmark_cycles": list(MAIN_LANDMARK_CYCLES),
            "cycle_index_rule_id": HUST_ORIGINAL_CYCLE_INDEX_RULE_ID,
            "cycle_index_definition": (
                "exact positive integer key shared in identical insertion order "
                "by dq, rul, and data; all 77 schema probes start at one and are "
                "strictly increasing and consecutive"
            ),
            "dq_unit_rule_id": HUST_ORIGINAL_DQ_UNIT_RULE_ID,
            "stored_dq_unit": "mAh",
            "released_capacity_unit": "Ah",
            "unit_conversion": "discharge_capacity_ah = dq_mAh / 1000",
            "q_ref_rule_id": HUST_ORIGINAL_QREF_RULE_ID,
            "q_ref_mah": HUST_ORIGINAL_NOMINAL_CAPACITY_MAH,
            "q_ref_ah": HUST_ORIGINAL_NOMINAL_CAPACITY_AH,
            "capacity_rule_id": HUST_ORIGINAL_CAPACITY_RULE_ID,
            "per_cycle_capacity_definition": (
                "finite positive scalar stored in dq at the exact canonical cycle key"
            ),
            "invalid_capacity_policy": (
                "reject the complete qualification run on bool, non-numeric, "
                "non-finite, or non-positive dq"
            ),
            "rul_field_policy": (
                "rul is reconstructed because it shares the full Pickle object but "
                "its scalar values are never inspected or exported"
            ),
            "soh_definition": "dq_mAh / 1100",
            "l80_rule_id": HUST_ORIGINAL_L80_RULE_ID,
            "l80_definition": "first observed canonical cycle with SOH <= 0.8",
            "threshold_inclusive": True,
            "interpolation": False,
            "extrapolation": False,
            "monotonic_repair": False,
            "recovery_policy": (
                "an earlier observed SOH <= 0.8 remains the event after recovery"
            ),
            "right_censor_definition": (
                "no observed L80 and at least one recorded canonical cycle after p"
            ),
            "outcome_missing_definition": (
                "at risk at p but no recorded canonical cycle after p"
            ),
            "complete_prefix_definition": "exact canonical keys 1 through p",
            "at_risk_definition": (
                "complete prefix, SOH(p) > 0.8, and no observed L80 at or before p"
            ),
            "release_population_definition": (
                "at risk at p with observed post-p L80 or right-censored follow-up"
            ),
            "separate_prefix_rule": (
                "p50 and p100 each reconstruct the frozen source independently and "
                "write different outcome-free packages; p50 is never cut from p100"
            ),
            "minimum_sample_gate_id": HUST_ORIGINAL_MINIMUM_SAMPLE_GATE_ID,
            "minimum_at_risk_per_prefix": 25,
            "minimum_observed_l80_after_landmark_per_prefix": 25,
            "minimum_common_p50_p100_observed_l80": 25,
        },
        "custody": {
            "allowed_role": "development",
            "full_object_allowlisted_reconstruction": True,
            "rul_materialized_but_not_inspected": True,
            "prefix_release_direct_read_capable_after_derivation": True,
            "confirmation_eligible": False,
            "individual_l80_exported": False,
            "training_authorized_by_rule": False,
        },
    }


def hust_original_qualification_rule_sha256() -> str:
    return canonical_json_sha256(hust_original_qualification_rule())


def verify_hust_original_rule_artifact(path: str | Path) -> str:
    observed = json.loads(Path(path).read_text(encoding="utf-8"))
    expected = hust_original_qualification_rule()
    if observed != expected:
        raise HustOriginalPrefixReleaseError(
            "HUST original rule artifact differs from the frozen rule"
        )
    return canonical_json_sha256(observed)


def _strict_dq_mah(value: object, *, context: str) -> float:
    if isinstance(value, (bool, np.bool_)) or not isinstance(
        value, (int, float, np.integer, np.floating)
    ):
        raise HustOriginalPrefixReleaseError(
            f"{context} must be an exact numeric scalar"
        )
    numeric = float(value)
    if not math.isfinite(numeric) or numeric <= 0.0:
        raise HustOriginalPrefixReleaseError(
            f"{context} must be finite and positive"
        )
    return numeric


def evaluate_hust_original_object(
    value: object,
    *,
    expected_cell_id: str,
    landmark_cycle: int,
) -> HustCellEvaluation:
    if landmark_cycle not in MAIN_LANDMARK_CYCLES:
        raise HustOriginalPrefixReleaseError(
            f"landmark_cycle must be one of {MAIN_LANDMARK_CYCLES}"
        )
    probe_hust_original_object_structure(value, expected_cell_id=expected_cell_id)
    outer = value
    assert isinstance(outer, dict)
    cell = outer[expected_cell_id]
    assert isinstance(cell, dict)
    dq = cell["dq"]
    assert isinstance(dq, dict)
    capacities_mah = tuple(
        _strict_dq_mah(item, context=f"{expected_cell_id}.dq[{cycle_key}]")
        for cycle_key, item in dq.items()
    )
    capacities_ah = tuple(value / 1_000.0 for value in capacities_mah)
    crossing = next(
        (
            index
            for index, capacity_mah in enumerate(capacities_mah, start=1)
            if capacity_mah / HUST_ORIGINAL_NOMINAL_CAPACITY_MAH <= 0.8
        ),
        None,
    )
    followup = len(capacities_mah)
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
    soh_at_landmark = (
        capacities_mah[landmark_cycle - 1]
        / HUST_ORIGINAL_NOMINAL_CAPACITY_MAH
    )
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
        release = tuple(enumerate(capacities_ah[:landmark_cycle], start=1))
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
        f"HUST_MENDELEY_PREFIX_P{landmark_cycle}_FROM_071D24617153_"
        f"V0_{HUST_ORIGINAL_RELEASE_DATE.replace('-', '')}"
    )


def _prefix_frame(
    evaluations: list[HustCellEvaluation], *, landmark_cycle: int
) -> pd.DataFrame:
    records: list[dict[str, object]] = []
    for evaluation in sorted(evaluations, key=lambda item: item.physical_cell_id):
        for cycle_index, capacity in evaluation.released_prefix:
            records.append(
                {
                    "source_family_id": HUST_SOURCE_FAMILY_ID,
                    "campaign_id": HUST_CAMPAIGN_ID,
                    "snapshot_id": _release_snapshot_id(landmark_cycle),
                    "physical_cell_id": evaluation.physical_cell_id,
                    "cycle_index": cycle_index,
                    "discharge_capacity_ah": capacity,
                    "q_ref_ah": HUST_ORIGINAL_NOMINAL_CAPACITY_AH,
                    "q_ref_rule_id": HUST_ORIGINAL_QREF_RULE_ID,
                    "soh": capacity / HUST_ORIGINAL_NOMINAL_CAPACITY_AH,
                    "capacity_rule_id": HUST_ORIGINAL_CAPACITY_RULE_ID,
                    "cycle_index_rule_id": HUST_ORIGINAL_CYCLE_INDEX_RULE_ID,
                    "upstream_snapshot_id": HUST_ORIGINAL_SNAPSHOT_ID,
                }
            )
    if not records:
        raise HustOriginalPrefixReleaseError(
            "HUST original qualification produced an empty release"
        )
    frame = pd.DataFrame.from_records(records, columns=PREFIX_COLUMNS)
    validate_early_cycle_rows(frame)
    return frame.sort_values(
        ["source_family_id", "physical_cell_id", "cycle_index"],
        kind="mergesort",
    ).reset_index(drop=True)


def qualify_hust_original_landmark(
    archive_path: str | Path,
    *,
    landmark_cycle: int,
    frozen_snapshot: Mapping[str, object] | None = None,
) -> HustLandmarkQualification:
    path = Path(archive_path)
    frozen = (
        dict(frozen_snapshot)
        if frozen_snapshot is not None
        else audit_hust_mendeley_original_transport(path)
    )
    if frozen.get("snapshot_id") != HUST_ORIGINAL_SNAPSHOT_ID:
        raise HustOriginalPrefixReleaseError("HUST original snapshot identity changed")
    if frozen.get("archive_sha256") != HUST_MENDELEY_ARCHIVE_SHA256:
        raise HustOriginalPrefixReleaseError("HUST original archive hash changed")

    evaluations: list[HustCellEvaluation] = []
    with ZipFile(path) as archive:
        entries = sorted(
            (info for info in archive.infolist() if not info.is_dir()),
            key=lambda info: info.filename,
        )
        for info in entries:
            if info.file_size > MAX_HUST_ORIGINAL_UNCOMPRESSED_ENTRY_BYTES:
                raise HustOriginalPrefixReleaseError(
                    f"HUST original entry exceeds budget: {info.filename}"
                )
            expected_cell_id = PurePosixPath(info.filename).stem
            with archive.open(info, "r") as stream:
                value = load_hust_original_allowlisted_pickle(stream)
            evaluations.append(
                evaluate_hust_original_object(
                    value,
                    expected_cell_id=expected_cell_id,
                    landmark_cycle=landmark_cycle,
                )
            )
            del value
    expected_total = int(frozen["inventory"]["physical_cell_count"])
    if len(evaluations) != expected_total:
        raise HustOriginalPrefixReleaseError(
            "HUST original guardian did not evaluate every physical cell"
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
    total = len(evaluations)
    prefix_complete = total - counts["prefix_incomplete"]
    at_risk = (
        counts["observed_l80_after_landmark"]
        + counts["right_censored"]
        + counts["outcome_missing"]
    )
    if prefix_complete != at_risk + counts["not_at_risk_at_landmark"]:
        raise HustOriginalPrefixReleaseError(
            "HUST original landmark count conservation failed"
        )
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


def write_hust_original_prefix_release(
    qualification: HustLandmarkQualification,
    output_directory: str | Path,
    *,
    rule_sha256: str,
) -> dict[str, object]:
    output = Path(output_directory)
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"refusing non-empty HUST original release: {output}")
    output.mkdir(parents=True, exist_ok=True)
    prefix_path = output / "prefix_rows.csv"
    manifest_path = output / "release_manifest.json"
    qualification.prefix_rows.to_csv(prefix_path, index=False, lineterminator="\n")
    size_bytes, file_sha256 = _sha256_file(prefix_path)
    persisted = pd.read_csv(prefix_path)
    validate_early_cycle_rows(persisted)
    frame_sha256 = canonical_frame_sha256(
        persisted,
        columns=sorted(PREFIX_COLUMNS),
        sort_by=["source_family_id", "physical_cell_id", "cycle_index"],
    )
    payload: dict[str, object] = {
        "schema_version": HUST_ORIGINAL_RELEASE_SCHEMA_VERSION,
        "release_snapshot_id": _release_snapshot_id(
            qualification.landmark_cycle
        ),
        "upstream_snapshot_id": HUST_ORIGINAL_SNAPSHOT_ID,
        "upstream_archive_sha256": HUST_MENDELEY_ARCHIVE_SHA256,
        "campaign_id": HUST_CAMPAIGN_ID,
        "source_family_id": HUST_SOURCE_FAMILY_ID,
        "intended_role": "development",
        "landmark_cycle": qualification.landmark_cycle,
        "rule_sha256": rule_sha256,
        "q_ref_rule_id": HUST_ORIGINAL_QREF_RULE_ID,
        "capacity_rule_id": HUST_ORIGINAL_CAPACITY_RULE_ID,
        "cycle_index_rule_id": HUST_ORIGINAL_CYCLE_INDEX_RULE_ID,
        "l80_rule_id": HUST_ORIGINAL_L80_RULE_ID,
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
            "source_full_objects_allowlisted_and_materialized": True,
            "source_rul_values_materialized_but_not_inspected": True,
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
    manifest = {**payload, "manifest_content_sha256": canonical_json_sha256(payload)}
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return manifest


class HustOriginalReleasedPrefixReader:
    direct_read_capable = True

    def __init__(self, release_directory: str | Path) -> None:
        self._root = Path(release_directory)
        self._manifest = json.loads(
            (self._root / "release_manifest.json").read_text(encoding="utf-8")
        )
        self._validate_manifest()
        self.reader_id = (
            "lifetwin.hust_original_released_prefix_reader.v0.1:"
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
        if manifest.get("schema_version") != HUST_ORIGINAL_RELEASE_SCHEMA_VERSION:
            raise HustOriginalPrefixReleaseError("HUST original release schema changed")
        if canonical_json_sha256(payload) != manifest.get(
            "manifest_content_sha256"
        ):
            raise HustOriginalPrefixReleaseError("HUST original manifest hash changed")
        if manifest.get("upstream_snapshot_id") != HUST_ORIGINAL_SNAPSHOT_ID:
            raise HustOriginalPrefixReleaseError("HUST original upstream changed")
        if manifest.get("upstream_archive_sha256") != HUST_MENDELEY_ARCHIVE_SHA256:
            raise HustOriginalPrefixReleaseError("HUST original upstream hash changed")
        landmark = manifest.get("landmark_cycle")
        if landmark not in MAIN_LANDMARK_CYCLES or manifest.get(
            "release_snapshot_id"
        ) != _release_snapshot_id(int(landmark)):
            raise HustOriginalPrefixReleaseError("HUST original landmark changed")
        assertions = manifest.get("assertions")
        if not isinstance(assertions, dict):
            raise HustOriginalPrefixReleaseError("HUST original assertions missing")
        if assertions.get("individual_l80_or_followup_exported") is not False:
            raise HustOriginalPrefixReleaseError("HUST original outcomes exported")
        if assertions.get("training_authorized_by_release") is not False:
            raise HustOriginalPrefixReleaseError("HUST release authorizes training")

    def read_prefix(self, landmark_cycle: int) -> pd.DataFrame:
        if landmark_cycle != self.landmark_cycle:
            raise EarlyCycleContractError(
                "HUST original release only permits its exact landmark"
            )
        file_info = self._manifest["prefix_file"]
        if not isinstance(file_info, dict) or file_info.get(
            "relative_path"
        ) != "prefix_rows.csv":
            raise HustOriginalPrefixReleaseError("HUST original prefix path changed")
        path = self._root / "prefix_rows.csv"
        size_bytes, sha256 = _sha256_file(path)
        if size_bytes != file_info.get("size_bytes") or sha256 != file_info.get(
            "sha256"
        ):
            raise HustOriginalPrefixReleaseError("HUST original prefix bytes changed")
        frame = pd.read_csv(path)
        if tuple(frame.columns) != PREFIX_COLUMNS:
            raise HustOriginalPrefixReleaseError("HUST original columns changed")
        validate_early_cycle_rows(frame)
        if set(frame["snapshot_id"].astype(str)) != {self.snapshot_id}:
            raise HustOriginalPrefixReleaseError("HUST release snapshot changed")
        if int(frame["cycle_index"].max()) != landmark_cycle:
            raise HustOriginalPrefixReleaseError("HUST release maximum cycle changed")
        canonical_hash = canonical_frame_sha256(
            frame,
            columns=sorted(PREFIX_COLUMNS),
            sort_by=["source_family_id", "physical_cell_id", "cycle_index"],
        )
        if canonical_hash != file_info.get("canonical_frame_sha256"):
            raise HustOriginalPrefixReleaseError("HUST release canonical hash changed")
        return frame


def _utc_timestamp(value: datetime | None = None) -> str:
    current = value or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise HustOriginalPrefixReleaseError("timestamp must be timezone-aware")
    return current.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace(
        "+00:00", "Z"
    )


def build_hust_original_qualification_summary(
    qualifications: Mapping[int, HustLandmarkQualification],
    *,
    release_manifests: Mapping[int, Mapping[str, object]],
    generated_at: datetime | None = None,
) -> tuple[pd.DataFrame, dict[str, object]]:
    if set(qualifications) != set(MAIN_LANDMARK_CYCLES) or set(
        release_manifests
    ) != set(MAIN_LANDMARK_CYCLES):
        raise HustOriginalPrefixReleaseError(
            "HUST original summary requires independent p50 and p100 runs"
        )
    common_observed = set.intersection(
        *(
            set(qualifications[prefix].observed_l80_cell_ids)
            for prefix in MAIN_LANDMARK_CYCLES
        )
    )
    bundle_payload = {
        "schema_version": "lifetwin.hust_original_qualification_bundle.v0.1",
        "source_snapshot_id": HUST_ORIGINAL_SNAPSHOT_ID,
        "source_archive_sha256": HUST_MENDELEY_ARCHIVE_SHA256,
        "rule_sha256": hust_original_qualification_rule_sha256(),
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
                    HUST_ORIGINAL_QUALIFICATION_SCHEMA_VERSION
                ),
                "campaign_id": HUST_CAMPAIGN_ID,
                "source_family_id": HUST_SOURCE_FAMILY_ID,
                "snapshot_id": HUST_ORIGINAL_SNAPSHOT_ID,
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
                "q_ref_rule_id": HUST_ORIGINAL_QREF_RULE_ID,
                "l80_rule_id": HUST_ORIGINAL_L80_RULE_ID,
                "minimum_sample_gate_id": HUST_ORIGINAL_MINIMUM_SAMPLE_GATE_ID,
                "qualification_pass": str(count_gate_pass).lower(),
                "manifest_sha256": bundle_sha256,
                "generated_at_utc": timestamp,
                "gate_executor_id": HUST_ORIGINAL_GATE_EXECUTOR_ID,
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


def build_hust_original_prefix_releases(
    archive_path: str | Path,
    output_root: str | Path,
    *,
    rule_artifact: str | Path,
    generated_at: datetime | None = None,
) -> dict[str, object]:
    rule_sha256 = verify_hust_original_rule_artifact(rule_artifact)
    frozen = audit_hust_mendeley_original_transport(archive_path)
    qualifications: dict[int, HustLandmarkQualification] = {}
    manifests: dict[int, dict[str, object]] = {}
    receipts: dict[int, dict[str, object]] = {}
    from lifetwin.data.prefix_readers import read_prefix_with_receipt

    root = Path(output_root)
    if root.exists() and any(root.iterdir()):
        raise FileExistsError(f"refusing non-empty HUST original output: {root}")
    root.mkdir(parents=True, exist_ok=True)
    for prefix in MAIN_LANDMARK_CYCLES:
        qualification = qualify_hust_original_landmark(
            archive_path,
            landmark_cycle=prefix,
            frozen_snapshot=frozen,
        )
        release_directory = root / f"p{prefix}"
        manifest = write_hust_original_prefix_release(
            qualification,
            release_directory,
            rule_sha256=rule_sha256,
        )
        reader = HustOriginalReleasedPrefixReader(release_directory)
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
    summary, bundle = build_hust_original_qualification_summary(
        qualifications,
        release_manifests=manifests,
        generated_at=generated_at,
    )
    return {
        "schema_version": "lifetwin.hust_original_prefix_release_audit.v0.1",
        "generated_at_utc": summary.iloc[0]["generated_at_utc"],
        "campaign_id": HUST_CAMPAIGN_ID,
        "source_family_id": HUST_SOURCE_FAMILY_ID,
        "source_snapshot_id": HUST_ORIGINAL_SNAPSHOT_ID,
        "source_archive_sha256": HUST_MENDELEY_ARCHIVE_SHA256,
        "rule_sha256": rule_sha256,
        "qualification_summary": summary,
        "qualification_bundle": bundle,
        "release_manifests": manifests,
        "prefix_read_receipts": receipts,
        "access_assertions": {
            "source_archive_full_object_passes": 2,
            "source_pkl_entries_allowlisted_reconstructed": 154,
            "rul_values_materialized_but_not_inspected": True,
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
