from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
from typing import Any, Mapping
import zipfile

from lifetwin.data.integrity import canonical_json_sha256


ISU_ILCC_ARCHIVE_SNAPSHOT_SCHEMA_VERSION = (
    "lifetwin.isu_ilcc_raw_archive_snapshot.v0.1"
)
ISU_ILCC_ARCHIVE_INVENTORY_SCHEMA_VERSION = (
    "lifetwin.isu_ilcc_archive_inventory.v0.2"
)
_REQUIRED_ARCHIVES = frozenset({"RPT_json.zip", "Cycling_json.zip"})


class ISUILLCArchiveInventoryError(ValueError):
    """Raised when archive identity or central-directory safety checks fail."""


def _file_hashes(path: Path) -> tuple[str, str]:
    md5_digest = hashlib.md5(usedforsecurity=False)
    sha256_digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            md5_digest.update(chunk)
            sha256_digest.update(chunk)
    return md5_digest.hexdigest(), sha256_digest.hexdigest()


def build_archive_snapshot(
    root: str | Path,
    transport_plan: Mapping[str, Any],
    *,
    generated_at_utc: str,
    transport_plan_file_sha256: str,
    upstream_document_snapshot_id: str,
) -> dict[str, Any]:
    """Freeze raw archive byte identities without opening ZIP semantics."""

    if transport_plan.get("schema_version") != "lifetwin.raw_transport_plan.v0.1":
        raise ISUILLCArchiveInventoryError("unsupported raw transport plan schema")
    source_root = Path(root)
    required_files = transport_plan.get("required_files")
    if not isinstance(required_files, list) or len(required_files) != 2:
        raise ISUILLCArchiveInventoryError(
            "transport plan must contain exactly two required files"
        )
    names = {
        str(item.get("name", ""))
        for item in required_files
        if isinstance(item, Mapping)
    }
    if names != _REQUIRED_ARCHIVES:
        raise ISUILLCArchiveInventoryError("transport plan archive names are not canonical")

    archives: list[dict[str, Any]] = []
    for item in required_files:
        if not isinstance(item, Mapping):
            raise ISUILLCArchiveInventoryError("invalid raw transport plan entry")
        name = str(item["name"])
        final_path = source_root / name
        partial_path = source_root / f"{name}.part"
        if partial_path.exists():
            raise ISUILLCArchiveInventoryError(
                f"resumable partial still exists: {partial_path.name}"
            )
        if not final_path.is_file() or final_path.is_symlink():
            raise ISUILLCArchiveInventoryError(f"missing regular archive: {name}")
        actual_size = final_path.stat().st_size
        if actual_size != item.get("expected_size_bytes"):
            raise ISUILLCArchiveInventoryError(f"archive size mismatch: {name}")
        actual_md5, actual_sha256 = _file_hashes(final_path)
        if actual_md5 != item.get("expected_md5"):
            raise ISUILLCArchiveInventoryError(f"archive MD5 mismatch: {name}")
        archives.append(
            {
                "figshare_file_id": item.get("figshare_file_id"),
                "name": name,
                "semantic_role": item.get("semantic_role"),
                "source_uri": item.get("download_uri"),
                "size_bytes": actual_size,
                "md5": actual_md5,
                "sha256": actual_sha256,
            }
        )

    return {
        "schema_version": ISU_ILCC_ARCHIVE_SNAPSHOT_SCHEMA_VERSION,
        "generated_at_utc": generated_at_utc,
        "campaign_id": transport_plan["campaign_id"],
        "source_family_id": transport_plan["source_family_id"],
        "snapshot_id": "ISU_ILCC_FIGSHARE_V2_RAW_20260823",
        "upstream_metadata_snapshot_id": transport_plan[
            "upstream_metadata_snapshot_id"
        ],
        "upstream_document_snapshot_id": upstream_document_snapshot_id,
        "transport_plan_file_sha256": transport_plan_file_sha256,
        "external_root": source_root.as_posix(),
        "archives": sorted(archives, key=lambda item: str(item["name"])),
        "transport_status": "complete_verified",
        "assertions": {
            "official_size_and_md5_verified": True,
            "local_sha256_computed": True,
            "resumable_part_files_remaining": False,
            "zip_central_directory_opened": False,
            "zip_member_payload_opened": False,
            "zip_member_extracted": False,
            "individual_capacity_or_l80_accessed": False,
            "model_training_performed": False,
            "training_authorized": False,
        },
    }


def load_archive_snapshot(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema_version") != ISU_ILCC_ARCHIVE_SNAPSHOT_SCHEMA_VERSION:
        raise ISUILLCArchiveInventoryError("unsupported raw archive snapshot schema")
    stored_digest = payload.get("snapshot_content_sha256")
    content = {
        key: value
        for key, value in payload.items()
        if key != "snapshot_content_sha256"
    }
    if not isinstance(stored_digest, str) or canonical_json_sha256(content) != stored_digest:
        raise ISUILLCArchiveInventoryError("raw archive snapshot digest mismatch")
    return payload


def load_docs_probe(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema_version") != "lifetwin.isu_ilcc_docs_probe.v0.1":
        raise ISUILLCArchiveInventoryError("unsupported documentation probe schema")
    stored_digest = payload.get("probe_content_sha256")
    content = {
        key: value
        for key, value in payload.items()
        if key != "probe_content_sha256"
    }
    if not isinstance(stored_digest, str) or canonical_json_sha256(content) != stored_digest:
        raise ISUILLCArchiveInventoryError("documentation probe digest mismatch")
    return payload


def load_identity_commitment(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if (
        payload.get("schema_version")
        != "lifetwin.isu_ilcc_identity_commitment.v0.1"
    ):
        raise ISUILLCArchiveInventoryError("unsupported identity commitment schema")
    stored_digest = payload.get("commitment_content_sha256")
    content = {
        key: value
        for key, value in payload.items()
        if key != "commitment_content_sha256"
    }
    if not isinstance(stored_digest, str) or canonical_json_sha256(content) != stored_digest:
        raise ISUILLCArchiveInventoryError("identity commitment digest mismatch")
    return payload


def load_inventory_rule(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if (
        payload.get("schema_version")
        != "lifetwin.isu_ilcc_archive_inventory_rule.v0.1"
    ):
        raise ISUILLCArchiveInventoryError("unsupported archive inventory rule schema")
    return payload


def verify_archive_snapshot(
    root: str | Path, manifest: Mapping[str, Any]
) -> dict[str, Path]:
    source_root = Path(root)
    archives = manifest.get("archives")
    if not isinstance(archives, list) or len(archives) != 2:
        raise ISUILLCArchiveInventoryError("snapshot must contain exactly two archives")
    names = {str(item.get("name", "")) for item in archives if isinstance(item, Mapping)}
    if names != _REQUIRED_ARCHIVES:
        raise ISUILLCArchiveInventoryError("snapshot archive names are not canonical")

    verified: dict[str, Path] = {}
    for item in archives:
        if not isinstance(item, Mapping):
            raise ISUILLCArchiveInventoryError("invalid archive snapshot entry")
        name = str(item["name"])
        archive_path = source_root / name
        if not archive_path.is_file() or archive_path.is_symlink():
            raise ISUILLCArchiveInventoryError(f"missing regular archive: {name}")
        if archive_path.stat().st_size != item.get("size_bytes"):
            raise ISUILLCArchiveInventoryError(f"archive size changed: {name}")
        actual_md5, actual_sha256 = _file_hashes(archive_path)
        if actual_md5 != item.get("md5"):
            raise ISUILLCArchiveInventoryError(f"archive MD5 changed: {name}")
        if actual_sha256 != item.get("sha256"):
            raise ISUILLCArchiveInventoryError(f"archive SHA-256 changed: {name}")
        verified[name] = archive_path
    return verified


def _validate_member_path(name: str) -> PurePosixPath:
    if not name or "\x00" in name or "\\" in name:
        raise ISUILLCArchiveInventoryError("unsafe or empty archive member path")
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        raise ISUILLCArchiveInventoryError("unsafe archive member path")
    if path.parts and ":" in path.parts[0]:
        raise ISUILLCArchiveInventoryError("drive-qualified archive member path")
    return path


def _central_directory_inventory(
    path: Path,
    *,
    identity_extension: str,
    allowed_supplemental_extensions: frozenset[str],
) -> tuple[dict[str, Any], set[str]]:
    try:
        with zipfile.ZipFile(path, mode="r") as archive:
            infos = archive.infolist()
            archive_comment_bytes = len(archive.comment)
    except (OSError, zipfile.BadZipFile, zipfile.LargeZipFile) as exc:
        raise ISUILLCArchiveInventoryError(
            f"invalid ZIP central directory: {path.name}"
        ) from exc

    directory_count = 0
    json_file_count = 0
    identity_file_count = 0
    supplemental_file_count = 0
    disallowed_extension_file_count = 0
    encrypted_file_count = 0
    symbolic_link_count = 0
    total_compressed_bytes = 0
    total_uncompressed_bytes = 0
    maximum_compressed_member_bytes = 0
    maximum_uncompressed_member_bytes = 0
    total_uncompressed_supplemental_bytes = 0
    maximum_uncompressed_supplemental_member_bytes = 0
    extensions: Counter[str] = Counter()
    compression_types: Counter[str] = Counter()
    normalized_identity_basenames: list[str] = []
    normalized_paths: list[str] = []
    digest_rows: list[dict[str, Any]] = []

    for info in infos:
        member_path = _validate_member_path(info.filename)
        if info.is_dir():
            directory_count += 1
            continue
        suffix = member_path.suffix.casefold() or "<none>"
        extensions[suffix] += 1
        if suffix == ".json":
            json_file_count += 1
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
        if suffix == identity_extension:
            identity_file_count += 1
            normalized_identity_basenames.append(member_path.stem.casefold())
        elif suffix in allowed_supplemental_extensions:
            supplemental_file_count += 1
            total_uncompressed_supplemental_bytes += info.file_size
            maximum_uncompressed_supplemental_member_bytes = max(
                maximum_uncompressed_supplemental_member_bytes, info.file_size
            )
        else:
            disallowed_extension_file_count += 1
        normalized_paths.append(member_path.as_posix().casefold())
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

    basename_counts = Counter(normalized_identity_basenames)
    duplicate_identity_count = sum(count - 1 for count in basename_counts.values())
    path_counts = Counter(normalized_paths)
    duplicate_normalized_path_count = sum(count - 1 for count in path_counts.values())
    file_count = len(normalized_paths)
    report = {
        "archive_name": path.name,
        "central_directory_entry_count": len(infos),
        "file_count": file_count,
        "directory_count": directory_count,
        "json_file_count": json_file_count,
        "non_json_file_count": file_count - json_file_count,
        "identity_member_extension": identity_extension,
        "identity_file_count": identity_file_count,
        "non_identity_file_count": file_count - identity_file_count,
        "duplicate_normalized_identity_count": duplicate_identity_count,
        "supplemental_file_count": supplemental_file_count,
        "disallowed_extension_file_count": disallowed_extension_file_count,
        "total_uncompressed_supplemental_bytes": (
            total_uncompressed_supplemental_bytes
        ),
        "maximum_uncompressed_supplemental_member_bytes": (
            maximum_uncompressed_supplemental_member_bytes
        ),
        "duplicate_normalized_path_count": duplicate_normalized_path_count,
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
            sorted(digest_rows, key=lambda item: item["path"].casefold())
        ),
        "normalized_identity_set_sha256": canonical_json_sha256(
            sorted(set(normalized_identity_basenames))
        ),
        "individual_member_names_exported": False,
        "member_payload_opened": False,
        "member_extracted": False,
    }
    return report, set(normalized_identity_basenames)


def inventory_isu_ilcc_archives(
    root: str | Path,
    manifest: Mapping[str, Any],
    docs_probe: Mapping[str, Any],
    identity_commitment: Mapping[str, Any],
    inventory_rule: Mapping[str, Any],
    *,
    inventory_rule_file_sha256: str,
) -> dict[str, Any]:
    verified = verify_archive_snapshot(root, manifest)
    try:
        expected_identity_count = int(docs_probe["valid_cells"]["identity_count"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ISUILLCArchiveInventoryError(
            "documentation probe has no valid identity count"
        ) from exc
    if expected_identity_count <= 0:
        raise ISUILLCArchiveInventoryError("expected identity count must be positive")
    try:
        commitment_count = int(identity_commitment["identity_count"])
        expected_identity_set_sha256 = str(
            identity_commitment["normalized_identity_set_sha256"]
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ISUILLCArchiveInventoryError(
            "identity commitment is missing count or digest"
        ) from exc
    if commitment_count != expected_identity_count:
        raise ISUILLCArchiveInventoryError(
            "identity commitment count differs from documentation probe"
        )
    if len(expected_identity_set_sha256) != 64 or any(
        character not in "0123456789abcdef"
        for character in expected_identity_set_sha256
    ):
        raise ISUILLCArchiveInventoryError("invalid identity commitment digest")
    if identity_commitment.get("campaign_id") != manifest.get("campaign_id"):
        raise ISUILLCArchiveInventoryError("identity commitment campaign mismatch")
    if identity_commitment.get("upstream_document_snapshot_id") != manifest.get(
        "upstream_document_snapshot_id"
    ):
        raise ISUILLCArchiveInventoryError(
            "identity commitment document snapshot mismatch"
        )
    if inventory_rule.get("campaign_id") != manifest.get("campaign_id"):
        raise ISUILLCArchiveInventoryError("inventory rule campaign mismatch")
    if inventory_rule.get("source_snapshot_id") != manifest.get("snapshot_id"):
        raise ISUILLCArchiveInventoryError("inventory rule snapshot mismatch")
    try:
        identity_extension = str(
            inventory_rule["identity_rules"]["identity_member_extension"]
        ).casefold()
        rule_identity_count = int(
            inventory_rule["identity_rules"]["expected_identity_count_per_archive"]
        )
        supplemental_rules = inventory_rule["supplemental_member_rules"]
        allowed_supplemental_extensions = frozenset(
            str(item).casefold() for item in supplemental_rules["allowed_extensions"]
        )
        maximum_supplemental_count = int(
            supplemental_rules["maximum_total_count_across_archives"]
        )
        maximum_supplemental_member_bytes = int(
            supplemental_rules[
                "maximum_uncompressed_bytes_per_supplemental_member"
            ]
        )
        maximum_total_supplemental_bytes = int(
            supplemental_rules["maximum_total_uncompressed_supplemental_bytes"]
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ISUILLCArchiveInventoryError("invalid archive inventory rule") from exc
    if identity_extension != ".json":
        raise ISUILLCArchiveInventoryError("identity extension must remain .json")
    if rule_identity_count != expected_identity_count:
        raise ISUILLCArchiveInventoryError(
            "inventory rule identity count differs from documentation probe"
        )
    if not allowed_supplemental_extensions or any(
        not item.startswith(".") or item == identity_extension
        for item in allowed_supplemental_extensions
    ):
        raise ISUILLCArchiveInventoryError("invalid supplemental extension allowlist")
    if min(
        maximum_supplemental_count,
        maximum_supplemental_member_bytes,
        maximum_total_supplemental_bytes,
    ) < 0:
        raise ISUILLCArchiveInventoryError("negative supplemental limit")

    reports: dict[str, dict[str, Any]] = {}
    basename_sets: dict[str, set[str]] = {}
    for name in sorted(_REQUIRED_ARCHIVES):
        report, basenames = _central_directory_inventory(
            verified[name],
            identity_extension=identity_extension,
            allowed_supplemental_extensions=allowed_supplemental_extensions,
        )
        reports[name] = report
        basename_sets[name] = basenames

    rpt_names = basename_sets["RPT_json.zip"]
    cycling_names = basename_sets["Cycling_json.zip"]
    exact_pair_conservation = rpt_names == cycling_names
    exact_official_identity_set_match = all(
        report["normalized_identity_set_sha256"]
        == expected_identity_set_sha256
        for report in reports.values()
    )
    per_archive_identity_count_match = all(
        report["identity_file_count"] == expected_identity_count
        for report in reports.values()
    )
    unique_identity_per_archive = all(
        report["duplicate_normalized_identity_count"] == 0
        for report in reports.values()
    )
    no_encrypted_members = all(
        report["encrypted_file_count"] == 0 for report in reports.values()
    )
    no_symbolic_link_members = all(
        report["symbolic_link_count"] == 0 for report in reports.values()
    )
    no_duplicate_member_paths = all(
        report["duplicate_normalized_path_count"] == 0
        for report in reports.values()
    )
    supplemental_count = sum(
        report["supplemental_file_count"] for report in reports.values()
    )
    total_uncompressed_supplemental_bytes = sum(
        report["total_uncompressed_supplemental_bytes"]
        for report in reports.values()
    )
    maximum_observed_supplemental_member_bytes = max(
        report["maximum_uncompressed_supplemental_member_bytes"]
        for report in reports.values()
    )
    no_disallowed_extensions = all(
        report["disallowed_extension_file_count"] == 0
        for report in reports.values()
    )
    supplemental_non_data_policy_passed = all(
        (
            no_disallowed_extensions,
            supplemental_count <= maximum_supplemental_count,
            maximum_observed_supplemental_member_bytes
            <= maximum_supplemental_member_bytes,
            total_uncompressed_supplemental_bytes
            <= maximum_total_supplemental_bytes,
        )
    )
    identity_gate_passed = all(
        (
            exact_pair_conservation,
            exact_official_identity_set_match,
            per_archive_identity_count_match,
            unique_identity_per_archive,
            no_encrypted_members,
            no_symbolic_link_members,
            no_duplicate_member_paths,
            supplemental_non_data_policy_passed,
        )
    )

    return {
        "schema_version": ISU_ILCC_ARCHIVE_INVENTORY_SCHEMA_VERSION,
        "campaign_id": manifest["campaign_id"],
        "source_family_id": manifest["source_family_id"],
        "snapshot_id": manifest["snapshot_id"],
        "upstream_document_snapshot_id": manifest[
            "upstream_document_snapshot_id"
        ],
        "official_identity_commitment_content_sha256": identity_commitment[
            "commitment_content_sha256"
        ],
        "inventory_rule_id": inventory_rule["rule_id"],
        "inventory_rule_file_sha256": inventory_rule_file_sha256,
        "expected_identity_count_from_guarded_document_probe": expected_identity_count,
        "archives": [reports[name] for name in sorted(reports)],
        "pair_conservation": {
            "exact_normalized_basename_set_match": exact_pair_conservation,
            "exact_official_valid_cells_identity_set_match": (
                exact_official_identity_set_match
            ),
            "rpt_only_identity_count": len(rpt_names - cycling_names),
            "cycling_only_identity_count": len(cycling_names - rpt_names),
            "per_archive_identity_count_matches_document_probe": (
                per_archive_identity_count_match
            ),
            "unique_identity_per_archive": unique_identity_per_archive,
            "no_encrypted_members": no_encrypted_members,
            "no_symbolic_link_members": no_symbolic_link_members,
            "no_duplicate_member_paths": no_duplicate_member_paths,
            "supplemental_non_data_policy": {
                "passed": supplemental_non_data_policy_passed,
                "allowed_extensions": sorted(allowed_supplemental_extensions),
                "observed_total_count": supplemental_count,
                "maximum_total_count": maximum_supplemental_count,
                "observed_maximum_uncompressed_member_bytes": (
                    maximum_observed_supplemental_member_bytes
                ),
                "maximum_uncompressed_bytes_per_member": (
                    maximum_supplemental_member_bytes
                ),
                "observed_total_uncompressed_bytes": (
                    total_uncompressed_supplemental_bytes
                ),
                "maximum_total_uncompressed_bytes": (
                    maximum_total_supplemental_bytes
                ),
                "no_disallowed_extensions": no_disallowed_extensions,
                "payload_opened": False,
                "executed": False,
            },
            "identity_gate_passed": identity_gate_passed,
        },
        "assertions": {
            "full_archive_snapshot_verified_before_inventory": True,
            "zip_central_directory_only": True,
            "individual_member_names_exported": False,
            "member_payload_opened": False,
            "member_extracted": False,
            "downloaded_code_executed": False,
            "individual_capacity_or_l80_accessed": False,
            "capacity_fade_or_q_interpolated_opened": False,
            "model_training_performed": False,
            "training_authorized": False,
        },
    }
