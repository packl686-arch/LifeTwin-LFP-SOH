"""Fail-closed replay of the extracted LifeTwin S3 release candidate."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any


INTERNAL_MANIFEST = Path("release_metadata/PAYLOAD_MANIFEST.json")
PROTOCOL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A74_ATTRIBUTION_ABLATION_20260828.json"
)
A74_OUTPUT = Path(
    "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1"
)
FAILURE_REGISTRY = Path(
    "research/early_cycle_shift/reproducibility/"
    "S3_FAILURE_LINEAGE_A74R2_20260828.json"
)
LICENSE_REGISTRY = Path(
    "research/early_cycle_shift/reproducibility/"
    "S3_DATA_ACCESS_AND_LICENSE_A74R2_20260828.json"
)


class S3ReplayError(RuntimeError):
    """Raised when the extracted release is incomplete or changed."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise S3ReplayError(f"expected JSON object: {path}")
    return value


def _load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise S3ReplayError(f"cannot load validator: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def validate_internal_manifest(root: Path) -> dict[str, Any]:
    manifest_path = root / INTERNAL_MANIFEST
    payload = _object(manifest_path)
    if payload.get("release_id") != "LIFETWIN_S3_PUBLIC_RELEASE_CANDIDATE_A74R2_20260828":
        raise S3ReplayError("unexpected release_id")
    if payload.get("publication_authorized") is not False:
        raise S3ReplayError("release candidate must not authorize publication")
    if payload.get("repository_push_authorized") is not False:
        raise S3ReplayError("release candidate must not authorize a repository push")
    if payload.get("doi_registration_authorized") is not False:
        raise S3ReplayError("release candidate must not authorize DOI registration")
    privacy = payload.get("privacy_and_data_boundary", {})
    if privacy.get("raw_or_custody_archives_included") is not False:
        raise S3ReplayError("raw or custody archives must be excluded")
    if privacy.get("individual_tongji_truth_included") is not False:
        raise S3ReplayError("individual Tongji truth must be excluded")

    records = payload.get("files")
    if not isinstance(records, list) or not records:
        raise S3ReplayError("payload file list is empty")
    expected = {INTERNAL_MANIFEST.as_posix()}
    category_counts: dict[str, int] = {}
    for record in records:
        relative = record.get("path")
        if not isinstance(relative, str):
            raise S3ReplayError("payload path missing")
        pure = PurePosixPath(relative)
        if pure.is_absolute() or ".." in pure.parts:
            raise S3ReplayError(f"unsafe payload path: {relative}")
        expected.add(relative)
        path = root / relative
        if not path.is_file():
            raise S3ReplayError(f"payload missing: {relative}")
        if path.stat().st_size != record.get("size_bytes"):
            raise S3ReplayError(f"payload size mismatch: {relative}")
        if sha256_file(path) != record.get("sha256"):
            raise S3ReplayError(f"payload hash mismatch: {relative}")
        for category in record.get("categories", []):
            category_counts[category] = category_counts.get(category, 0) + 1

    actual = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file()
    }
    if actual != expected:
        raise S3ReplayError(
            f"archive member set mismatch: missing={sorted(expected-actual)}, "
            f"extra={sorted(actual-expected)}"
        )
    required_categories = {
        "a74_frozen_input",
        "a74_canonical_output",
        "claim_evidence",
        "environment",
        "immutable_failure_marker",
        "manuscript",
        "manuscript_asset",
        "replay_code",
    }
    if not required_categories.issubset(category_counts):
        raise S3ReplayError(
            f"required release categories missing: {sorted(required_categories-set(category_counts))}"
        )
    return {
        "payload_file_count": len(records),
        "category_counts": dict(sorted(category_counts.items())),
        "payload_manifest_sha256": sha256_file(manifest_path),
    }


def validate_failure_lineage(root: Path) -> dict[str, Any]:
    payload = _object(root / FAILURE_REGISTRY)
    markers = payload.get("failed_markers")
    if not isinstance(markers, list) or len(markers) != 10:
        raise S3ReplayError("failure registry must retain ten frozen attempts")
    for item in markers:
        path = root / item["path"]
        if not path.is_file() or sha256_file(path) != item["sha256"]:
            raise S3ReplayError(f"failure marker missing or changed: {item['attempt']}")
        terminal = _object(path)
        if not any(str(value).lower().startswith("fail") for value in terminal.values()):
            text = path.read_text(encoding="utf-8").lower()
            if "fail" not in text:
                raise S3ReplayError(f"failure marker does not state failure: {item['attempt']}")
    return {"frozen_failure_marker_count": len(markers), "status": "passed"}


def validate_license_registry(root: Path) -> dict[str, Any]:
    payload = _object(root / LICENSE_REGISTRY)
    sources = payload.get("sources")
    expected = {
        "FARASIS_COMMERCIAL_NMC",
        "MATR_A123_FASTCHARGE",
        "MICHIGAN_BATTERY_LAB_NMC",
        "UCONN_ISU_ILCC_AGING",
        "TONGJI_COMMERCIAL_18650",
        "RWTH_NMC",
    }
    ids = {item.get("source_family_id") for item in sources or []}
    if ids != expected:
        raise S3ReplayError("source licence registry family set changed")
    if payload.get("raw_or_custody_archives_redistributed") is not False:
        raise S3ReplayError("licence registry must exclude raw/custody archives")
    if payload.get("individual_tongji_truth_redistributed") is not False:
        raise S3ReplayError("licence registry must exclude individual Tongji truth")
    for item in sources:
        if not item.get("primary_access") or not item.get("recorded_license"):
            raise S3ReplayError(f"incomplete source licence row: {item.get('source_family_id')}")
    return {"source_family_count": len(sources), "status": "passed"}


def replay(root: Path) -> dict[str, Any]:
    root = root.resolve()
    manifest = validate_internal_manifest(root)
    sys.path.insert(0, str(root / "src"))
    a74_validator = _load_module(
        "lifetwin_s3_a74_validator", root / "scripts/validate_a74_attribution_ablation.py"
    )
    a74 = a74_validator.validate(root, root / PROTOCOL, root / A74_OUTPUT)
    s2_validator = _load_module(
        "lifetwin_s3_s2_validator", root / "scripts/validate_lifetwin_s2_manuscript.py"
    )
    s2 = s2_validator.validate_package()
    failures = validate_failure_lineage(root)
    licences = validate_license_registry(root)
    return {
        "schema_version": "lifetwin.s3.clean_extract_replay.v1",
        "replay_status": "passed",
        "replayed_at_utc": datetime.now(timezone.utc).isoformat(),
        "scientific_evidence_increment": 0,
        "new_model_fit_or_statistical_test": False,
        "checks": {
            "archive_payload": manifest,
            "a74_exact_recomputation": {
                "status": a74["validation_status"],
                "machine_readable_conclusion": a74["machine_readable_conclusion"],
                "RWTH_fixed_margin_same_pair_count": a74[
                    "RWTH_fixed_margin_same_pair_count"
                ],
            },
            "s2_claim_package": {
                "status": s2["status"],
                "claim_count": s2["checks"]["claim_map"]["claim_count"],
                "evidence_file_checks": s2["checks"]["claim_map"][
                    "evidence_file_checks"
                ],
            },
            "failure_lineage": failures,
            "data_access_and_licence": licences,
        },
        "publication_authorized": False,
        "repository_push_authorized": False,
        "doi_registration_authorized": False,
        "interpretation_boundary": (
            "Engineering/provenance replay only; no model superiority, new holdout, "
            "external validation, or scientific increment is created."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    result = replay(args.root)
    if args.receipt:
        receipt = args.receipt.resolve()
        if receipt.exists():
            raise FileExistsError(f"refusing to overwrite replay receipt: {receipt}")
        receipt.parent.mkdir(parents=True, exist_ok=True)
        receipt.write_text(
            json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
            + "\n",
            encoding="utf-8",
        )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
