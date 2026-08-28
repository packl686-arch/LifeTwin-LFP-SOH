"""Build the deterministic, local-only LifeTwin S3 release candidate.

The archive excludes raw/custody data and does not publish anything.  It is a
byte-closed carrier for the frozen A74 replay and the S2 claim package.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path, PurePosixPath
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
REPRO = Path("research/early_cycle_shift/reproducibility")
ARCHIVE = ROOT / REPRO / "LIFETWIN_S3_PUBLIC_RELEASE_CANDIDATE_A74R2_20260828.zip"
EXTERNAL_MANIFEST = ROOT / REPRO / "S3_PUBLIC_RELEASE_CANDIDATE_MANIFEST_A74R2_20260828.json"
INTERNAL_MANIFEST = "release_metadata/PAYLOAD_MANIFEST.json"
CLAIM_MAP = Path(
    "research/early_cycle_shift/manuscript/"
    "LIFETWIN_JES_CLAIM_EVIDENCE_MAP_A74R2_20260828.json"
)
ASSET_MANIFEST = Path(
    "research/early_cycle_shift/manuscript/a74r2_assets/asset_manifest.json"
)
A74_PROTOCOL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A74_ATTRIBUTION_ABLATION_20260828.json"
)
A74_OUTPUT = Path(
    "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1"
)
FAILURE_REGISTRY = REPRO / "S3_FAILURE_LINEAGE_A74R2_20260828.json"

ALLOWED_SUFFIXES = {
    "",
    ".bib",
    ".csv",
    ".json",
    ".jsonl",
    ".lock",
    ".md",
    ".pdf",
    ".png",
    ".py",
    ".svg",
    ".toml",
}
FORBIDDEN_SUFFIXES = {
    ".7z",
    ".h5",
    ".hdf5",
    ".mat",
    ".parquet",
    ".pkl",
    ".pickle",
    ".tar",
    ".tgz",
    ".xlsx",
    ".zip",
}


class S3ReleaseError(RuntimeError):
    """Raised when the S3 release contract is not closed."""


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise S3ReleaseError(f"expected JSON object: {path}")
    return value


def _canonical_json(value: Any) -> bytes:
    return (
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        + "\n"
    ).encode("utf-8")


def _base_files() -> dict[str, list[Path]]:
    return {
        "environment": [Path("pyproject.toml"), Path("uv.lock"), Path("LICENSE")],
        "replay_code": [
            Path("src/lifetwin/__init__.py"),
            Path("src/lifetwin/experiments/__init__.py"),
            Path("src/lifetwin/experiments/a74_attribution_ablation.py"),
            Path("scripts/validate_a74_attribution_ablation.py"),
            Path("scripts/validate_lifetwin_s2_manuscript.py"),
            Path("scripts/build_lifetwin_s3_release.py"),
            Path("scripts/replay_lifetwin_s3_release.py"),
            Path("scripts/run_lifetwin_s3_clean_extract.py"),
            Path("tests/test_lifetwin_s3_release.py"),
        ],
        "protocol_and_lock": [
            A74_PROTOCOL,
            Path(
                "research/early_cycle_shift/q1_protocol_v2/"
                "A74_ATTRIBUTION_ABLATION_IMPLEMENTATION_LOCK_RECEIPT_20260828.json"
            ),
            Path(
                "research/early_cycle_shift/q1_protocol_v2/"
                "LIFETWIN_CORRECTION4_MANUSCRIPT_CLAIM_LOCK_A74R1_20260828.json"
            ),
        ],
        "manuscript": [
            Path(
                "research/early_cycle_shift/manuscript/"
                "LIFETWIN_JES_FULL_MANUSCRIPT_A74R2_20260828.md"
            ),
            Path(
                "research/early_cycle_shift/manuscript/"
                "LIFETWIN_JES_SUPPLEMENT_A74R2_20260828.md"
            ),
            CLAIM_MAP,
            Path("research/early_cycle_shift/literature/references.bib"),
        ],
        "release_boundary": [
            REPRO / "S2_MANUSCRIPT_AND_SUPPLEMENT_VALIDATION_A74R2_20260828.json",
            REPRO / "S3_DATA_ACCESS_AND_LICENSE_A74R2_20260828.json",
            REPRO / "S3_DATA_ACCESS_AND_LICENSE_A74R2_20260828.md",
            REPRO / "S3_PREFLIGHT_A1_FAILED_WINDOWS_PATH_20260828.json",
            REPRO / "S3_PREFLIGHT_A2_FAILED_ASSERTION_SCOPE_20260828.json",
            REPRO / "S3_FULL_RUFF_A1_FAILED_ISSUES_20260828.json",
            REPRO / "S3_FULL_PYTEST_A1_FAILED_20260828.json",
            FAILURE_REGISTRY,
            REPRO / "S3_PUBLIC_REPRODUCIBILITY_README_A74R2_20260828.md",
        ],
    }


def collect_payload(root: Path = ROOT) -> dict[str, dict[str, Any]]:
    categories: defaultdict[Path, set[str]] = defaultdict(set)

    def add(path: Path, category: str) -> None:
        relative = Path(str(path).replace("\\", "/"))
        posix = PurePosixPath(relative.as_posix())
        if posix.is_absolute() or ".." in posix.parts:
            raise S3ReleaseError(f"unsafe release path: {path}")
        categories[relative].add(category)

    for category, paths in _base_files().items():
        for path in paths:
            add(path, category)

    claim_map = _load_object(root / CLAIM_MAP)
    for claim in claim_map.get("claims", []):
        for evidence in claim.get("evidence", []):
            add(Path(evidence["path"]), "claim_evidence")

    assets = _load_object(root / ASSET_MANIFEST)
    add(ASSET_MANIFEST, "manuscript_asset")
    for item in assets.get("outputs", []):
        add(Path(item["path"]), "manuscript_asset")

    protocol = _load_object(root / A74_PROTOCOL)
    frozen = protocol.get("frozen_inputs")
    if not isinstance(frozen, list) or len(frozen) != 11:
        raise S3ReleaseError("A74 protocol must expose exactly eleven frozen inputs")
    for item in frozen:
        add(Path(item["path"]), "a74_frozen_input")

    for path in sorted((root / A74_OUTPUT).iterdir()):
        if path.is_file():
            add(path.relative_to(root), "a74_canonical_output")

    failure_registry = _load_object(root / FAILURE_REGISTRY)
    for item in failure_registry.get("failed_markers", []):
        add(Path(item["path"]), "immutable_failure_marker")
    for path in failure_registry.get("current_successor_indices", []):
        add(Path(path), "failure_successor_index")

    records: dict[str, dict[str, Any]] = {}
    for relative in sorted(categories, key=lambda value: value.as_posix()):
        source = (root / relative).resolve()
        if not source.is_relative_to(root.resolve()) or not source.is_file():
            raise S3ReleaseError(f"required release file missing: {relative.as_posix()}")
        suffix = source.suffix.lower()
        if suffix in FORBIDDEN_SUFFIXES or suffix not in ALLOWED_SUFFIXES:
            raise S3ReleaseError(f"raw or unsupported payload type: {relative.as_posix()}")
        if source.name == "LICENSE":
            suffix = ""
        records[relative.as_posix()] = {
            "path": relative.as_posix(),
            "categories": sorted(categories[relative]),
            "size_bytes": source.stat().st_size,
            "sha256": sha256_file(source),
        }
    return records


def _internal_manifest(records: dict[str, dict[str, Any]]) -> dict[str, Any]:
    category_counts: defaultdict[str, int] = defaultdict(int)
    for record in records.values():
        for category in record["categories"]:
            category_counts[category] += 1
    return {
        "schema_version": "lifetwin.s3.public_release_payload.v1",
        "release_id": "LIFETWIN_S3_PUBLIC_RELEASE_CANDIDATE_A74R2_20260828",
        "status": "candidate_ready_for_local_replay_not_published",
        "scientific_evidence_increment": 0,
        "new_model_fit_or_statistical_test": False,
        "publication_authorized": False,
        "repository_push_authorized": False,
        "doi_registration_authorized": False,
        "payload_file_count": len(records),
        "category_counts": dict(sorted(category_counts.items())),
        "files": list(records.values()),
        "privacy_and_data_boundary": {
            "raw_or_custody_archives_included": False,
            "individual_tongji_truth_included": False,
            "raw_cell_ids_or_member_paths_included": False,
            "pseudonymous_derived_development_pairs_included": True,
            "pseudonymous_rwth_prediction_and_endpoint_derived_rows_included": True,
        },
        "scientific_boundary": (
            "Replays frozen A74 attribution and validates S2 claims only. It does not "
            "fit a model, reopen Tongji, change a source role, or establish model superiority."
        ),
    }


def build_release(
    *,
    root: Path = ROOT,
    archive_path: Path = ARCHIVE,
    external_manifest_path: Path = EXTERNAL_MANIFEST,
    refuse_overwrite: bool = True,
) -> dict[str, Any]:
    if refuse_overwrite and (archive_path.exists() or external_manifest_path.exists()):
        raise FileExistsError("refusing to overwrite the S3 archive or external manifest")
    records = collect_payload(root)
    internal_bytes = _canonical_json(_internal_manifest(records))
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive_path, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for relative, record in records.items():
            info = ZipInfo(relative, date_time=(2026, 8, 28, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (root / relative).read_bytes())
        info = ZipInfo(INTERNAL_MANIFEST, date_time=(2026, 8, 28, 0, 0, 0))
        info.compress_type = ZIP_DEFLATED
        info.external_attr = 0o100644 << 16
        archive.writestr(info, internal_bytes)

    external = {
        "schema_version": "lifetwin.s3.public_release_candidate_manifest.v1",
        "manifest_id": "S3_PUBLIC_RELEASE_CANDIDATE_MANIFEST_A74R2_20260828",
        "status": "archive_built_local_replay_pending_not_published",
        "archive": {
            "path": archive_path.relative_to(root).as_posix()
            if archive_path.is_relative_to(root)
            else str(archive_path),
            "size_bytes": archive_path.stat().st_size,
            "sha256": sha256_file(archive_path),
            "format": "deterministic_zip_deflated",
            "member_count": len(records) + 1,
        },
        "internal_payload_manifest": {
            "path": INTERNAL_MANIFEST,
            "sha256": sha256_bytes(internal_bytes),
            "payload_file_count": len(records),
        },
        "publication_authorized": False,
        "repository_push_authorized": False,
        "doi_registration_authorized": False,
        "raw_or_custody_archives_included": False,
        "clean_extract_replay": "pending_first_and_only_formal_attempt",
        "scientific_evidence_increment": 0,
    }
    external_manifest_path.parent.mkdir(parents=True, exist_ok=True)
    external_manifest_path.write_bytes(_canonical_json(external))
    return external


def main() -> int:
    result = build_release()
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
