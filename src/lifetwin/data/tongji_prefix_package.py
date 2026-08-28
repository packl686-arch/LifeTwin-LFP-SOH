from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import hmac
import io
import json
import math
import os
from pathlib import Path
import secrets
import stat
from typing import BinaryIO, Callable, Mapping, Sequence
import unicodedata
import zipfile
from zoneinfo import ZoneInfo

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.tongji_qualification import TONGJI_EXPECTED_HEADER


PACKAGE_SCHEMA_VERSION = "confirmation-prefix-v0.4"
FEATURE_SCHEMA_VERSION = "confirmation-feature-schema-v0.1"
MINIMUM_SAMPLE_GATE_ID = "MAIN_LODO_MIN25_V0_20260822"
MAIN_LANDMARKS = (50, 100)
PREFIX_FILENAMES = {50: "prefix_p050.csv", 100: "prefix_p100.csv"}
PACKAGE_CONTENT_FILENAMES = (
    "feature_schema.json",
    "prefix_p050.csv",
    "prefix_p100.csv",
)
PACKAGE_HASHED_FILENAMES = (
    "feature_schema.json",
    "package_manifest.json",
    "prefix_p050.csv",
    "prefix_p100.csv",
)
PREFIX_COLUMNS = (
    "opaque_cell_id",
    "cycle_index",
    "prefix_p",
    "discharge_capacity_ah",
    "q_ref_ah",
    "soh",
    "chemistry_domain",
)


class TongjiPrefixPackageError(ValueError):
    """Raised when the process-sealed prefix package cannot be built safely."""


@dataclass(frozen=True)
class TongjiPrefixMember:
    prefix_complete: bool
    at_risk_at_landmark: bool
    capacities_mah: tuple[tuple[int, float], ...]
    post_prefix_control_row_seen: bool
    source_drained_to_eof: bool
    parsed_prefix_data_rows: int
    ignored_nonpositive_cycle_rows: int
    ignored_invalid_capacity_rows: int


@dataclass(frozen=True)
class TongjiPrefixPass:
    landmark_cycle: int
    physical_cells_total: int
    prefix_complete_count: int
    prefix_incomplete_count: int
    at_risk_count: int
    not_at_risk_count: int
    released_rows: tuple[tuple[object, ...], ...]
    released_opaque_ids: frozenset[str]
    identity_map: tuple[tuple[str, str], ...]
    audit: Mapping[str, object]


def _normalize(value: str) -> str:
    return unicodedata.normalize("NFC", value).casefold()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parse_positive_integer_cycle(value: str) -> int | None:
    raw = value.strip()
    if not raw:
        return None
    try:
        numeric = float(raw)
    except ValueError:
        return None
    if not math.isfinite(numeric) or not numeric.is_integer():
        return None
    return int(numeric)


def _parse_positive_finite_capacity(value: str) -> float | None:
    raw = value.strip()
    if not raw:
        return None
    try:
        numeric = float(raw)
    except ValueError:
        return None
    if not math.isfinite(numeric) or numeric <= 0.0:
        return None
    return numeric


def opaque_cell_id(
    source_composite_identity: str,
    *,
    namespace: str,
    key: bytes,
) -> str:
    if not source_composite_identity or not namespace:
        raise TongjiPrefixPackageError("opaque identity inputs must not be blank")
    if len(key) < 32:
        raise TongjiPrefixPackageError("opaque identity key must contain at least 32 bytes")
    message = f"{namespace}\x00{source_composite_identity}".encode("utf-8")
    return "tj_" + hmac.new(key, message, hashlib.sha256).hexdigest()


def read_tongji_member_direct_prefix(
    stream: BinaryIO,
    *,
    landmark_cycle: int,
    q_ref_mah: float,
    l80_threshold_mah: float,
    expected_header: Sequence[str] = TONGJI_EXPECTED_HEADER,
) -> TongjiPrefixMember:
    """Scan an unsorted member while numerically projecting features only to p.

    Every valid row contributes its cycle-number control field so an unsorted flat
    CSV can be searched safely. Capacity is parsed only when cycle_index <= p;
    no other field or post-prefix capacity is converted, aggregated, or returned.
    """

    if landmark_cycle not in MAIN_LANDMARKS:
        raise TongjiPrefixPackageError("landmark cycle must be 50 or 100")
    if (
        not math.isfinite(q_ref_mah)
        or not math.isfinite(l80_threshold_mah)
        or q_ref_mah <= 0.0
        or not math.isclose(l80_threshold_mah, 0.8 * q_ref_mah)
    ):
        raise TongjiPrefixPackageError("Q_ref or L80 threshold is invalid")

    capacities: dict[int, float] = {}
    structural_error = False
    post_prefix_control_row_seen = False
    source_drained_to_eof = False
    parsed_rows = 0
    ignored_nonpositive = 0
    ignored_capacity = 0
    text = io.TextIOWrapper(stream, encoding="utf-8-sig", errors="strict", newline="")
    try:
        reader = csv.reader(text, delimiter=",", strict=True)
        try:
            header = next(reader)
        except StopIteration as exc:
            raise TongjiPrefixPackageError("Tongji CSV member is empty") from exc
        if tuple(value.strip() for value in header) != tuple(expected_header):
            raise TongjiPrefixPackageError("Tongji CSV header changed")

        for row in reader:
            if not row or all(not value.strip() for value in row):
                continue
            if len(row) != len(expected_header):
                structural_error = True
                continue
            cycle = _parse_positive_integer_cycle(row[8])
            if cycle is None:
                structural_error = True
                continue
            if cycle <= 0:
                ignored_nonpositive += 1
                continue
            if cycle > landmark_cycle:
                post_prefix_control_row_seen = True
                continue

            parsed_rows += 1
            capacity = _parse_positive_finite_capacity(row[4])
            if capacity is None:
                ignored_capacity += 1
                continue
            previous = capacities.get(cycle)
            if previous is None or capacity > previous:
                capacities[cycle] = capacity
        source_drained_to_eof = text.read(1) == ""
    except (UnicodeDecodeError, csv.Error) as exc:
        raise TongjiPrefixPackageError("Tongji direct-prefix CSV parse failed") from exc
    finally:
        text.close()

    required = set(range(1, landmark_cycle + 1))
    prefix_complete = not structural_error and set(capacities) == required
    at_risk = prefix_complete and all(
        capacities[cycle] > l80_threshold_mah
        for cycle in range(1, landmark_cycle + 1)
    )
    release = ()
    if at_risk:
        release = tuple(
            (cycle, capacities[cycle]) for cycle in range(1, landmark_cycle + 1)
        )
    return TongjiPrefixMember(
        prefix_complete=prefix_complete,
        at_risk_at_landmark=at_risk,
        capacities_mah=release,
        post_prefix_control_row_seen=post_prefix_control_row_seen,
        source_drained_to_eof=source_drained_to_eof,
        parsed_prefix_data_rows=parsed_rows,
        ignored_nonpositive_cycle_rows=ignored_nonpositive,
        ignored_invalid_capacity_rows=ignored_capacity,
    )


def _csv_members(archive: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    members: dict[str, zipfile.ZipInfo] = {}
    for info in archive.infolist():
        if info.is_dir() or Path(info.filename).suffix.casefold() != ".csv":
            continue
        basename = _normalize(Path(info.filename).stem)
        if basename in members:
            raise TongjiPrefixPackageError(
                "duplicate normalized CSV basename within Tongji archive"
            )
        members[basename] = info
    return members


def run_tongji_direct_prefix_pass(
    archive_paths: Mapping[str, str | Path],
    stratum_rules: Mapping[str, Mapping[str, object]],
    *,
    landmark_cycle: int,
    expected_identity_counts: Mapping[str, int],
    opaque_namespace: str,
    opaque_key: bytes,
    progress: Callable[[int, int], None] | None = None,
) -> TongjiPrefixPass:
    expected_total = sum(expected_identity_counts.values())
    identity_map: dict[str, str] = {}
    rows: list[tuple[object, ...]] = []
    prefix_complete_count = 0
    at_risk_count = 0
    post_prefix_control_member_count = 0
    members_drained_to_eof = 0
    parsed_prefix_rows = 0
    ignored_nonpositive_rows = 0
    ignored_capacity_rows = 0
    member_count_by_archive: dict[str, int] = {}
    ordinal = 0

    for archive_name in sorted(archive_paths):
        rule = stratum_rules.get(archive_name)
        if rule is None:
            raise TongjiPrefixPackageError("missing Tongji stratum rule")
        try:
            stratum_id = str(rule["stratum_id"])
            chemistry_domain = str(rule["chemistry_domain"])
            q_ref_mah = float(rule["q_ref_mah"])
            threshold_mah = float(rule["l80_threshold_mah"])
        except (KeyError, TypeError, ValueError) as exc:
            raise TongjiPrefixPackageError("invalid Tongji stratum rule") from exc
        with zipfile.ZipFile(archive_paths[archive_name], mode="r") as archive:
            members = _csv_members(archive)
            expected_count = expected_identity_counts.get(archive_name)
            if len(members) != expected_count:
                raise TongjiPrefixPackageError(
                    "Tongji archive identity count differs from frozen inventory"
                )
            member_count_by_archive[archive_name] = len(members)
            for basename in sorted(members):
                ordinal += 1
                source_identity = f"{stratum_id}:{basename}"
                opaque_id = opaque_cell_id(
                    source_identity,
                    namespace=opaque_namespace,
                    key=opaque_key,
                )
                if opaque_id in identity_map and identity_map[opaque_id] != source_identity:
                    raise TongjiPrefixPackageError("opaque cell ID collision")
                identity_map[opaque_id] = source_identity
                try:
                    with archive.open(members[basename], mode="r") as stream:
                        item = read_tongji_member_direct_prefix(
                            stream,
                            landmark_cycle=landmark_cycle,
                            q_ref_mah=q_ref_mah,
                            l80_threshold_mah=threshold_mah,
                        )
                except Exception as exc:
                    raise TongjiPrefixPackageError(
                        f"Tongji p{landmark_cycle} direct read failed at "
                        f"deterministic ordinal {ordinal}; identity suppressed"
                    ) from exc
                prefix_complete_count += int(item.prefix_complete)
                at_risk_count += int(item.at_risk_at_landmark)
                post_prefix_control_member_count += int(
                    item.post_prefix_control_row_seen
                )
                members_drained_to_eof += int(item.source_drained_to_eof)
                parsed_prefix_rows += item.parsed_prefix_data_rows
                ignored_nonpositive_rows += item.ignored_nonpositive_cycle_rows
                ignored_capacity_rows += item.ignored_invalid_capacity_rows
                for cycle, capacity_mah in item.capacities_mah:
                    rows.append(
                        (
                            opaque_id,
                            cycle,
                            landmark_cycle,
                            f"{capacity_mah / 1000.0:.12g}",
                            f"{q_ref_mah / 1000.0:.12g}",
                            f"{capacity_mah / q_ref_mah:.12g}",
                            chemistry_domain,
                        )
                    )
                if progress is not None:
                    progress(ordinal, expected_total)

    if ordinal != expected_total or len(identity_map) != expected_total:
        raise TongjiPrefixPackageError("Tongji direct-prefix identity conservation failed")
    if members_drained_to_eof != expected_total:
        raise TongjiPrefixPackageError("Tongji prefix-control scan did not reach EOF")
    released_ids = frozenset(row[0] for row in rows)
    if len(rows) != len(released_ids) * landmark_cycle:
        raise TongjiPrefixPackageError("Tongji released-prefix row conservation failed")
    return TongjiPrefixPass(
        landmark_cycle=landmark_cycle,
        physical_cells_total=expected_total,
        prefix_complete_count=prefix_complete_count,
        prefix_incomplete_count=expected_total - prefix_complete_count,
        at_risk_count=at_risk_count,
        not_at_risk_count=prefix_complete_count - at_risk_count,
        released_rows=tuple(sorted(rows, key=lambda row: (str(row[0]), int(row[1])))),
        released_opaque_ids=released_ids,
        identity_map=tuple(sorted(identity_map.items())),
        audit={
            "member_count_by_archive": member_count_by_archive,
            "member_count": ordinal,
            "members_with_post_prefix_control_row": (
                post_prefix_control_member_count
            ),
            "members_drained_to_eof": members_drained_to_eof,
            "all_members_drained_to_eof": members_drained_to_eof == ordinal,
            "parsed_at_or_before_prefix_data_row_count": parsed_prefix_rows,
            "ignored_nonpositive_cycle_row_count": ignored_nonpositive_rows,
            "ignored_invalid_capacity_row_count": ignored_capacity_rows,
            "post_prefix_capacity_or_other_numeric_value_parsed": False,
            "full_member_byte_stream_scanned_for_cycle_control_only": True,
            "member_drained_to_eof_required": True,
            "full_archive_hash_verified_before_pass": False,
        },
    )


def verify_tongji_snapshot(
    source_root: str | Path,
    snapshot_artifact: str | Path,
) -> dict[str, str]:
    root = Path(source_root)
    snapshot = json.loads(Path(snapshot_artifact).read_text(encoding="utf-8"))
    if snapshot.get("snapshot_id") != "TONGJI_ZENODO_6405084_REVISION_2_RAW_20260823":
        raise TongjiPrefixPackageError("Tongji snapshot ID changed")
    archives = snapshot.get("archives")
    if not isinstance(archives, list) or len(archives) != 3:
        raise TongjiPrefixPackageError("Tongji snapshot archive inventory changed")
    verified: dict[str, str] = {}
    for entry in archives:
        if not isinstance(entry, dict):
            raise TongjiPrefixPackageError("Tongji snapshot entry is invalid")
        name = str(entry.get("name", ""))
        path = root / name
        if not path.is_file() or path.stat().st_size != entry.get("size_bytes"):
            raise TongjiPrefixPackageError("Tongji snapshot byte count changed")
        sha256 = _sha256_file(path)
        if sha256 != entry.get("sha256"):
            raise TongjiPrefixPackageError("Tongji snapshot SHA-256 changed")
        verified[name] = sha256
    return verified


def _feature_schema(feature_schema_id: str) -> dict[str, object]:
    def column(
        name: str,
        dtype: str,
        unit: str | None,
        role: str,
        scope: str,
    ) -> dict[str, object]:
        return {
            "name": name,
            "dtype": dtype,
            "unit": unit,
            "role": role,
            "source_time_scope": scope,
        }

    return {
        "feature_schema_version": FEATURE_SCHEMA_VERSION,
        "feature_schema_id": feature_schema_id,
        "file_format": "csv",
        "encoding": "utf-8",
        "layout": "long_one_row_per_cell_cycle",
        "source_only_transform_fit": True,
        "target_batch_statistics_included": False,
        "columns": [
            column("opaque_cell_id", "string", None, "identifier", "identifier"),
            column("cycle_index", "integer", "cycle", "index", "at_cycle"),
            column(
                "prefix_p",
                "integer",
                "cycle",
                "prefix_marker",
                "at_or_before_cycle",
            ),
            column(
                "discharge_capacity_ah",
                "float",
                "Ah",
                "feature",
                "at_cycle",
            ),
            column(
                "q_ref_ah",
                "float",
                "Ah",
                "metadata",
                "static_known_at_landmark",
            ),
            column("soh", "float", "ratio", "feature", "at_cycle"),
            column(
                "chemistry_domain",
                "string",
                None,
                "metadata",
                "static_known_at_landmark",
            ),
        ],
    }


def _write_json_new(path: Path, value: object) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _write_prefix_csv(path: Path, prefix_pass: TongjiPrefixPass) -> None:
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {path}")
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(PREFIX_COLUMNS)
        writer.writerows(prefix_pass.released_rows)


def _write_custody_material(
    custody_directory: Path,
    *,
    package_id: str,
    namespace: str,
    opaque_key: bytes,
    identity_map: tuple[tuple[str, str], ...],
    created_at_utc: str,
) -> dict[str, object]:
    if custody_directory.exists() and any(custody_directory.iterdir()):
        raise FileExistsError(
            f"refusing to overwrite non-empty custody directory: {custody_directory}"
        )
    custody_directory.mkdir(parents=True, exist_ok=True)
    key_path = custody_directory / "opaque_id_key.bin"
    map_path = custody_directory / "opaque_id_map.csv"
    manifest_path = custody_directory / "custody_manifest.json"
    with key_path.open("xb") as stream:
        stream.write(opaque_key)
    with map_path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("opaque_cell_id", "source_composite_identity"))
        writer.writerows(identity_map)
    key_sha256 = _sha256_file(key_path)
    map_sha256 = _sha256_file(map_path)
    payload = {
        "schema_version": "lifetwin.tongji_prefix_custody.v0.1",
        "package_id": package_id,
        "opaque_id_namespace": namespace,
        "created_at_utc": created_at_utc,
        "opaque_id_count": len(identity_map),
        "opaque_id_key_file": "opaque_id_key.bin",
        "opaque_id_key_size_bytes": len(opaque_key),
        "opaque_id_key_sha256": key_sha256,
        "opaque_id_map_file": "opaque_id_map.csv",
        "opaque_id_map_sha256": map_sha256,
        "individual_outcomes_present": False,
        "mapping_exported_to_modeling_package": False,
        "custody_mode": "process_sealed_same_path",
    }
    manifest = {
        **payload,
        "custody_manifest_content_sha256": canonical_json_sha256(payload),
    }
    _write_json_new(manifest_path, manifest)
    for path in (key_path, map_path, manifest_path):
        os.chmod(path, stat.S_IREAD)
    return {
        "opaque_id_key_sha256": key_sha256,
        "opaque_id_map_sha256": map_sha256,
        "custody_manifest_sha256": _sha256_file(manifest_path),
        "custody_manifest_content_sha256": manifest[
            "custody_manifest_content_sha256"
        ],
        "opaque_id_count": len(identity_map),
    }


def build_tongji_confirmation_prefix_package(
    archive_paths: Mapping[str, str | Path],
    stratum_rules: Mapping[str, Mapping[str, object]],
    *,
    expected_identity_counts: Mapping[str, int],
    expected_at_risk_counts: Mapping[int, int],
    package_directory: str | Path,
    custody_directory: str | Path,
    package_metadata: Mapping[str, object],
    opaque_key: bytes | None = None,
    now: datetime | None = None,
    before_landmark_pass: Callable[[int], object] | None = None,
    progress: Callable[[int, int, int], None] | None = None,
) -> dict[str, object]:
    package_root = Path(package_directory)
    custody_root = Path(custody_directory)
    if package_root.exists() and any(package_root.iterdir()):
        raise FileExistsError(f"refusing to overwrite package: {package_root}")
    if custody_root.exists() and any(custody_root.iterdir()):
        raise FileExistsError(f"refusing to overwrite custody: {custody_root}")
    package_id = str(package_metadata["package_id"])
    if package_root.name != f"confirmation_prefix_{package_id}":
        raise TongjiPrefixPackageError("package directory name does not match package ID")
    namespace = str(package_metadata["opaque_id_namespace"])
    key = opaque_key if opaque_key is not None else secrets.token_bytes(32)
    if len(key) < 32:
        raise TongjiPrefixPackageError("opaque identity key must contain at least 32 bytes")

    passes: dict[int, TongjiPrefixPass] = {}
    for prefix in MAIN_LANDMARKS:
        if before_landmark_pass is not None:
            before_landmark_pass(prefix)
        passes[prefix] = run_tongji_direct_prefix_pass(
            archive_paths,
            stratum_rules,
            landmark_cycle=prefix,
            expected_identity_counts=expected_identity_counts,
            opaque_namespace=namespace,
            opaque_key=key,
            progress=(
                None
                if progress is None
                else lambda current, total, p=prefix: progress(p, current, total)
            ),
        )
        if passes[prefix].at_risk_count != expected_at_risk_counts.get(prefix):
            raise TongjiPrefixPackageError(
                f"Tongji p{prefix} prefix-only at-risk count differs from frozen summary"
            )

    if passes[50].identity_map != passes[100].identity_map:
        raise TongjiPrefixPackageError("Tongji p50 and p100 identity maps differ")
    if not passes[100].released_opaque_ids <= passes[50].released_opaque_ids:
        raise TongjiPrefixPackageError("Tongji p100 at-risk set is not a p50 subset")
    common_count = len(
        passes[50].released_opaque_ids & passes[100].released_opaque_ids
    )
    if common_count < 25:
        raise TongjiPrefixPackageError("Tongji common prefix cohort is below 25")

    timestamp = now or datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        raise TongjiPrefixPackageError("package timestamp must be timezone-aware")
    timestamp_utc = timestamp.astimezone(timezone.utc)
    created_at_utc = timestamp_utc.isoformat(timespec="milliseconds").replace(
        "+00:00", "Z"
    )
    created_at_shanghai = timestamp_utc.astimezone(
        ZoneInfo("Asia/Shanghai")
    ).isoformat(timespec="milliseconds")

    custody_receipt = _write_custody_material(
        custody_root,
        package_id=package_id,
        namespace=namespace,
        opaque_key=key,
        identity_map=passes[50].identity_map,
        created_at_utc=created_at_utc,
    )
    package_root.mkdir(parents=True, exist_ok=True)
    feature_schema = _feature_schema(str(package_metadata["feature_schema_id"]))
    _write_json_new(package_root / "feature_schema.json", feature_schema)
    for prefix in MAIN_LANDMARKS:
        _write_prefix_csv(package_root / PREFIX_FILENAMES[prefix], passes[prefix])
    all_file_sha256 = {
        name: _sha256_file(package_root / name)
        for name in PACKAGE_CONTENT_FILENAMES
    }
    manifest = {
        "package_schema_version": PACKAGE_SCHEMA_VERSION,
        "package_id": package_id,
        "role_lock_id": package_metadata["role_lock_id"],
        "campaign_id": package_metadata["campaign_id"],
        "source_family_id": package_metadata["source_family_id"],
        "snapshot_id": package_metadata["snapshot_id"],
        "snapshot_sha256_or_md5": package_metadata["snapshot_sha256_or_md5"],
        "minimum_sample_gate_id": MINIMUM_SAMPLE_GATE_ID,
        "qualification_summary_sha256": package_metadata[
            "qualification_summary_sha256"
        ],
        "rights_record_id": package_metadata["rights_record_id"],
        "crosswalk_sha256": package_metadata["crosswalk_sha256"],
        "prefix_definition": {
            "p50": "cycles_1_through_50",
            "p100": "cycles_1_through_100",
            "p50_generation_mode": "direct_read_cap_50",
            "p100_generation_mode": "direct_read_cap_100",
        },
        "feature_schema_id": package_metadata["feature_schema_id"],
        "opaque_id_namespace": namespace,
        "physical_cell_count": len(
            passes[50].released_opaque_ids | passes[100].released_opaque_ids
        ),
        "prefix_p50_row_count": len(passes[50].released_rows),
        "prefix_p100_row_count": len(passes[100].released_rows),
        "prefix_p50_cell_count": passes[50].at_risk_count,
        "prefix_p100_cell_count": passes[100].at_risk_count,
        "common_opaque_cell_count": common_count,
        "created_at_utc": created_at_utc,
        "created_at_asia_shanghai": created_at_shanghai,
        "gate_executor_id": package_metadata["gate_executor_id"],
        "custody_mode": "process_sealed_same_path",
        "generator_artifact_sha256": package_metadata[
            "generator_artifact_sha256"
        ],
        "environment_lock_sha256": package_metadata["environment_lock_sha256"],
        "opaque_id_map_sha256": custody_receipt["opaque_id_map_sha256"],
        "access_log_sha256": package_metadata["access_log_sha256"],
        "all_file_sha256": all_file_sha256,
        "access_exposure_record_ids": list(
            package_metadata["access_exposure_record_ids"]
        ),
        "release_gate_assertions": {
            "campaign_family_crosswalk_frozen": True,
            "rights_record_verified": True,
            "qualification_gate_passed": True,
            "access_exposure_record_frozen": True,
            "source_only_transforms": True,
            "no_individual_outcomes_in_package": True,
            "p50_generated_with_direct_read_cap": True,
            "p100_generated_with_direct_read_cap": True,
        },
    }
    _write_json_new(package_root / "package_manifest.json", manifest)
    hash_lines = [
        f"{_sha256_file(package_root / name)}  {name}"
        for name in PACKAGE_HASHED_FILENAMES
    ]
    hashes_path = package_root / "hashes.sha256"
    hashes_path.write_text("\n".join(hash_lines) + "\n", encoding="utf-8")

    return {
        "schema_version": "lifetwin.tongji_prefix_package_build.v0.1",
        "status": "package_built_pending_machine_validation_and_release_gate",
        "package_id": package_id,
        "package_path": str(package_root.resolve()),
        "package_manifest_sha256": _sha256_file(
            package_root / "package_manifest.json"
        ),
        "hashes_file_sha256": _sha256_file(hashes_path),
        "qualification_summary_sha256": package_metadata[
            "qualification_summary_sha256"
        ],
        "prefix_passes": {
            str(prefix): {
                "landmark_cycle": prefix,
                "physical_cells_total": passes[prefix].physical_cells_total,
                "prefix_complete_count": passes[prefix].prefix_complete_count,
                "prefix_incomplete_count": passes[prefix].prefix_incomplete_count,
                "at_risk_count": passes[prefix].at_risk_count,
                "not_at_risk_count": passes[prefix].not_at_risk_count,
                "released_row_count": len(passes[prefix].released_rows),
                "audit": {
                    **passes[prefix].audit,
                    "full_archive_hash_verified_before_pass": (
                        before_landmark_pass is not None
                    ),
                },
            }
            for prefix in MAIN_LANDMARKS
        },
        "common_opaque_cell_count": common_count,
        "custody_receipt": custody_receipt,
        "assertions": {
            "p50_and_p100_independent_source_passes": True,
            "p50_derived_from_p100": False,
            "individual_raw_identity_in_package": False,
            "individual_outcome_in_package": False,
            "post_prefix_capacity_or_other_numeric_value_parsed": False,
            "opaque_mapping_stored_outside_package": True,
            "model_training_performed": False,
            "training_authorized": False,
            "holdout_scoring_authorized": False,
        },
    }
