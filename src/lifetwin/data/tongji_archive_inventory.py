from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
from typing import Any, Mapping
import unicodedata
import zipfile

from lifetwin.data.integrity import canonical_json_sha256


TONGJI_RAW_SNAPSHOT_SCHEMA_VERSION = (
    "lifetwin.tongji_raw_archive_snapshot.v0.1"
)
TONGJI_INVENTORY_RULE_SCHEMA_VERSION = (
    "lifetwin.tongji_archive_inventory_rule.v0.1"
)
TONGJI_ARCHIVE_INVENTORY_SCHEMA_VERSION = (
    "lifetwin.tongji_archive_inventory.v0.1"
)
_REQUIRED_ARCHIVES = frozenset(
    {
        "Dataset_1_NCA_battery.zip",
        "Dataset_2_NCM_battery.zip",
        "Dataset_3_NCM_NCA_battery.zip",
    }
)


class TongjiArchiveInventoryError(ValueError):
    """Raised when Tongji archive identity or safety checks cannot be trusted."""


def _file_hashes(path: Path) -> tuple[str, str]:
    md5_digest = hashlib.md5(usedforsecurity=False)
    sha256_digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            md5_digest.update(chunk)
            sha256_digest.update(chunk)
    return md5_digest.hexdigest(), sha256_digest.hexdigest()


def load_tongji_raw_snapshot(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema_version") != TONGJI_RAW_SNAPSHOT_SCHEMA_VERSION:
        raise TongjiArchiveInventoryError("unsupported Tongji raw snapshot schema")
    expected_digest = payload.get("snapshot_content_sha256")
    content = {
        key: value
        for key, value in payload.items()
        if key != "snapshot_content_sha256"
    }
    if (
        not isinstance(expected_digest, str)
        or canonical_json_sha256(content) != expected_digest
    ):
        raise TongjiArchiveInventoryError("Tongji raw snapshot digest mismatch")
    return payload


def load_tongji_inventory_rule(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema_version") != TONGJI_INVENTORY_RULE_SCHEMA_VERSION:
        raise TongjiArchiveInventoryError("unsupported Tongji inventory rule schema")
    expected_digest = payload.get("rule_content_sha256")
    content = {
        key: value for key, value in payload.items() if key != "rule_content_sha256"
    }
    if (
        not isinstance(expected_digest, str)
        or canonical_json_sha256(content) != expected_digest
    ):
        raise TongjiArchiveInventoryError("Tongji inventory rule digest mismatch")
    return payload


def verify_tongji_raw_snapshot(
    root: str | Path, snapshot: Mapping[str, Any]
) -> dict[str, Path]:
    source_root = Path(root)
    archives = snapshot.get("archives")
    if not isinstance(archives, list) or len(archives) != 3:
        raise TongjiArchiveInventoryError("snapshot must contain exactly three archives")
    names = {
        str(item.get("name", "")) for item in archives if isinstance(item, Mapping)
    }
    if names != _REQUIRED_ARCHIVES:
        raise TongjiArchiveInventoryError("snapshot archive names are not canonical")

    verified: dict[str, Path] = {}
    for item in archives:
        if not isinstance(item, Mapping):
            raise TongjiArchiveInventoryError("invalid Tongji snapshot archive entry")
        name = str(item["name"])
        archive_path = source_root / name
        partial_path = source_root / f"{name}.part"
        if partial_path.exists():
            raise TongjiArchiveInventoryError(
                f"resumable partial still exists: {partial_path.name}"
            )
        if not archive_path.is_file() or archive_path.is_symlink():
            raise TongjiArchiveInventoryError(f"missing regular archive: {name}")
        if archive_path.stat().st_size != item.get("size_bytes"):
            raise TongjiArchiveInventoryError(f"archive size changed: {name}")
        actual_md5, actual_sha256 = _file_hashes(archive_path)
        if actual_md5 != item.get("md5"):
            raise TongjiArchiveInventoryError(f"archive MD5 changed: {name}")
        if actual_sha256 != item.get("sha256"):
            raise TongjiArchiveInventoryError(f"archive SHA-256 changed: {name}")
        verified[name] = archive_path
    return verified


def _validate_member_path(name: str) -> PurePosixPath:
    if not name or "\x00" in name or "\\" in name:
        raise TongjiArchiveInventoryError("unsafe or empty archive member path")
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        raise TongjiArchiveInventoryError("unsafe archive member path")
    if path.parts and ":" in path.parts[0]:
        raise TongjiArchiveInventoryError("drive-qualified archive member path")
    return path


def _normalize(value: str) -> str:
    return unicodedata.normalize("NFC", value).casefold()


def _central_directory_inventory(
    path: Path, *, archive_stratum: str, identity_extension: str
) -> tuple[dict[str, Any], set[str], set[str]]:
    try:
        with zipfile.ZipFile(path, mode="r") as archive:
            infos = archive.infolist()
            archive_comment_bytes = len(archive.comment)
    except (OSError, zipfile.BadZipFile, zipfile.LargeZipFile) as exc:
        raise TongjiArchiveInventoryError(
            f"invalid ZIP central directory: {path.name}"
        ) from exc

    directory_count = 0
    csv_file_count = 0
    encrypted_file_count = 0
    symbolic_link_count = 0
    total_compressed_bytes = 0
    total_uncompressed_bytes = 0
    maximum_compressed_member_bytes = 0
    maximum_uncompressed_member_bytes = 0
    extensions: Counter[str] = Counter()
    compression_types: Counter[str] = Counter()
    normalized_basenames: list[str] = []
    normalized_composite_identities: list[str] = []
    normalized_paths: list[str] = []
    digest_rows: list[dict[str, Any]] = []

    for info in infos:
        member_path = _validate_member_path(info.filename)
        if info.is_dir():
            directory_count += 1
            continue
        suffix = member_path.suffix.casefold() or "<none>"
        extensions[suffix] += 1
        if suffix == identity_extension:
            csv_file_count += 1
            basename = _normalize(member_path.stem)
            if not basename:
                raise TongjiArchiveInventoryError("empty normalized CSV basename")
            normalized_basenames.append(basename)
            normalized_composite_identities.append(f"{archive_stratum}:{basename}")
        if info.flag_bits & 0x1:
            encrypted_file_count += 1
        unix_mode = (info.external_attr >> 16) & 0xFFFF
        if stat.S_ISLNK(unix_mode):
            symbolic_link_count += 1
        compression_types[str(info.compress_type)] += 1
        total_compressed_bytes += info.compress_size
        total_uncompressed_bytes += info.file_size
        maximum_compressed_member_bytes = max(
            maximum_compressed_member_bytes, info.compress_size
        )
        maximum_uncompressed_member_bytes = max(
            maximum_uncompressed_member_bytes, info.file_size
        )
        normalized_paths.append(_normalize(member_path.as_posix()))
        digest_rows.append(
            {
                "path": info.filename,
                "crc32": info.CRC,
                "compressed_bytes": info.compress_size,
                "uncompressed_bytes": info.file_size,
                "compression_type": info.compress_type,
                "flag_bits": info.flag_bits,
            }
        )

    basename_counts = Counter(normalized_basenames)
    path_counts = Counter(normalized_paths)
    file_count = len(normalized_paths)
    duplicate_basename_count = sum(
        count - 1 for count in basename_counts.values() if count > 1
    )
    duplicate_path_count = sum(
        count - 1 for count in path_counts.values() if count > 1
    )
    report = {
        "archive_name": path.name,
        "archive_stratum": archive_stratum,
        "central_directory_entry_count": len(infos),
        "file_count": file_count,
        "directory_count": directory_count,
        "csv_identity_file_count": csv_file_count,
        "non_csv_file_count": file_count - csv_file_count,
        "duplicate_normalized_basename_count": duplicate_basename_count,
        "duplicate_normalized_path_count": duplicate_path_count,
        "encrypted_file_count": encrypted_file_count,
        "symbolic_link_count": symbolic_link_count,
        "total_compressed_member_bytes": total_compressed_bytes,
        "total_uncompressed_member_bytes": total_uncompressed_bytes,
        "maximum_compressed_member_bytes": maximum_compressed_member_bytes,
        "maximum_uncompressed_member_bytes": maximum_uncompressed_member_bytes,
        "archive_comment_bytes": archive_comment_bytes,
        "extension_counts": dict(sorted(extensions.items())),
        "compression_type_counts": dict(sorted(compression_types.items())),
        "central_directory_content_sha256": canonical_json_sha256(
            sorted(digest_rows, key=lambda item: _normalize(str(item["path"])))
        ),
        "normalized_basename_set_sha256": canonical_json_sha256(
            sorted(set(normalized_basenames))
        ),
        "normalized_composite_identity_set_sha256": canonical_json_sha256(
            sorted(set(normalized_composite_identities))
        ),
        "individual_member_names_exported": False,
        "member_payload_opened": False,
        "member_extracted": False,
    }
    return (
        report,
        set(normalized_basenames),
        set(normalized_composite_identities),
    )


def inventory_tongji_archives(
    root: str | Path,
    snapshot: Mapping[str, Any],
    inventory_rule: Mapping[str, Any],
    *,
    snapshot_file_sha256: str,
    inventory_rule_file_sha256: str,
) -> dict[str, Any]:
    verified = verify_tongji_raw_snapshot(root, snapshot)
    if inventory_rule.get("campaign_id") != snapshot.get("campaign_id"):
        raise TongjiArchiveInventoryError("inventory rule campaign mismatch")
    if inventory_rule.get("source_family_id") != snapshot.get("source_family_id"):
        raise TongjiArchiveInventoryError("inventory rule source-family mismatch")
    if inventory_rule.get("source_snapshot_id") != snapshot.get("snapshot_id"):
        raise TongjiArchiveInventoryError("inventory rule snapshot mismatch")
    if inventory_rule.get("source_snapshot_file_sha256") != snapshot_file_sha256:
        raise TongjiArchiveInventoryError("inventory rule snapshot-file hash mismatch")
    if inventory_rule.get("rule_frozen_before_zip_central_directory_access") is not True:
        raise TongjiArchiveInventoryError("inventory rule was not frozen before access")

    try:
        archive_strata = {
            str(name): str(stratum)
            for name, stratum in inventory_rule["archive_strata"].items()
        }
        identity_rules = inventory_rule["identity_rules"]
        identity_extension = str(
            identity_rules["identity_member_extension"]
        ).casefold()
        expected_total = int(
            identity_rules["expected_total_identity_count_across_archives"]
        )
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise TongjiArchiveInventoryError("invalid Tongji identity rule") from exc
    if set(archive_strata) != _REQUIRED_ARCHIVES:
        raise TongjiArchiveInventoryError("archive-stratum mapping is incomplete")
    if len(set(archive_strata.values())) != 3:
        raise TongjiArchiveInventoryError("archive strata must be unique")
    if identity_extension != ".csv" or expected_total <= 0:
        raise TongjiArchiveInventoryError("invalid CSV identity extension or count")
    if identity_rules.get("all_non_directory_members_must_define_one_identity") is not True:
        raise TongjiArchiveInventoryError("non-CSV supplemental files are not allowed")

    reports: dict[str, dict[str, Any]] = {}
    basename_sets: dict[str, set[str]] = {}
    composite_sets: dict[str, set[str]] = {}
    for name in sorted(_REQUIRED_ARCHIVES):
        report, basenames, composites = _central_directory_inventory(
            verified[name],
            archive_stratum=archive_strata[name],
            identity_extension=identity_extension,
        )
        reports[name] = report
        basename_sets[name] = basenames
        composite_sets[name] = composites

    total_identity_count = sum(
        report["csv_identity_file_count"] for report in reports.values()
    )
    all_archives_nonempty = all(
        report["csv_identity_file_count"] > 0 for report in reports.values()
    )
    all_members_are_csv = all(
        report["non_csv_file_count"] == 0 for report in reports.values()
    )
    unique_basenames_within_archive = all(
        report["duplicate_normalized_basename_count"] == 0
        for report in reports.values()
    )
    no_duplicate_member_paths = all(
        report["duplicate_normalized_path_count"] == 0
        for report in reports.values()
    )
    no_encrypted_members = all(
        report["encrypted_file_count"] == 0 for report in reports.values()
    )
    no_symbolic_link_members = all(
        report["symbolic_link_count"] == 0 for report in reports.values()
    )
    all_composites = set().union(*composite_sets.values())
    composite_identity_conservation = len(all_composites) == total_identity_count
    basename_occurrences: Counter[str] = Counter()
    for basenames in basename_sets.values():
        basename_occurrences.update(basenames)
    reused_basename_across_strata_count = sum(
        1 for count in basename_occurrences.values() if count > 1
    )
    expected_total_match = total_identity_count == expected_total
    identity_gate_passed = all(
        (
            len(reports) == 3,
            all_archives_nonempty,
            all_members_are_csv,
            unique_basenames_within_archive,
            no_duplicate_member_paths,
            no_encrypted_members,
            no_symbolic_link_members,
            composite_identity_conservation,
            expected_total_match,
        )
    )

    return {
        "schema_version": TONGJI_ARCHIVE_INVENTORY_SCHEMA_VERSION,
        "campaign_id": snapshot["campaign_id"],
        "source_family_id": snapshot["source_family_id"],
        "snapshot_id": snapshot["snapshot_id"],
        "snapshot_file_sha256": snapshot_file_sha256,
        "inventory_rule_id": inventory_rule["rule_id"],
        "inventory_rule_file_sha256": inventory_rule_file_sha256,
        "expected_total_identity_count": expected_total,
        "archives": [reports[name] for name in sorted(reports)],
        "identity_conservation": {
            "archive_count": len(reports),
            "campaign_count": 1,
            "source_family_count": 1,
            "identity_count_by_archive": {
                name: reports[name]["csv_identity_file_count"]
                for name in sorted(reports)
            },
            "total_composite_identity_count": len(all_composites),
            "expected_total_identity_count_match": expected_total_match,
            "all_archives_nonempty": all_archives_nonempty,
            "all_non_directory_members_are_csv_identities": all_members_are_csv,
            "unique_normalized_basenames_within_archive": (
                unique_basenames_within_archive
            ),
            "same_basename_across_strata_allowed": True,
            "reused_normalized_basename_across_strata_count": (
                reused_basename_across_strata_count
            ),
            "normalized_composite_identity_set_sha256": canonical_json_sha256(
                sorted(all_composites)
            ),
            "no_duplicate_member_paths": no_duplicate_member_paths,
            "no_encrypted_members": no_encrypted_members,
            "no_symbolic_link_members": no_symbolic_link_members,
            "identity_gate_passed": identity_gate_passed,
        },
        "assertions": {
            "full_archive_snapshot_verified_before_inventory": True,
            "zip_central_directory_only": True,
            "individual_member_names_exported": False,
            "member_payload_opened": False,
            "member_extracted": False,
            "individual_capacity_l80_lifetime_or_followup_accessed": False,
            "model_training_performed": False,
            "training_authorized": False,
        },
    }

