from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pytest

from scripts import build_lifetwin_s3_release as build
from scripts import replay_lifetwin_s3_release as replay


def _build(tmp_path: Path, suffix: str) -> tuple[Path, Path]:
    archive = tmp_path / f"candidate-{suffix}.zip"
    manifest = tmp_path / f"manifest-{suffix}.json"
    build.build_release(
        root=build.ROOT,
        archive_path=archive,
        external_manifest_path=manifest,
    )
    return archive, manifest


def _extract(archive: Path, destination: Path) -> None:
    with ZipFile(archive) as handle:
        handle.extractall(destination)


def test_release_build_is_deterministic_and_unpublished(tmp_path: Path) -> None:
    first, first_manifest = _build(tmp_path, "a")
    second, second_manifest = _build(tmp_path, "b")
    assert build.sha256_file(first) == build.sha256_file(second)
    left = json.loads(first_manifest.read_text(encoding="utf-8"))
    right = json.loads(second_manifest.read_text(encoding="utf-8"))
    assert left["archive"]["sha256"] == right["archive"]["sha256"]
    assert left["publication_authorized"] is False
    assert left["repository_push_authorized"] is False
    assert left["doi_registration_authorized"] is False


def test_clean_extract_replays_a74_and_s2(tmp_path: Path) -> None:
    archive, _ = _build(tmp_path, "replay")
    with TemporaryDirectory(prefix="lts3r-", dir="C:/") as directory:
        extracted = Path(directory)
        _extract(archive, extracted)
        result = replay.replay(extracted)
        assert result["replay_status"] == "passed"
        assert result["checks"]["a74_exact_recomputation"]["status"] == "passed"
        assert result["checks"]["s2_claim_package"]["claim_count"] == 23
        assert result["scientific_evidence_increment"] == 0


def test_payload_tampering_fails_closed(tmp_path: Path) -> None:
    archive, _ = _build(tmp_path, "tamper")
    with TemporaryDirectory(prefix="lts3t-", dir="C:/") as directory:
        extracted = Path(directory)
        _extract(archive, extracted)
        target = extracted / (
            "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1/"
            "attribution_ablation.json"
        )
        target.write_bytes(target.read_bytes() + b"\n")
        with pytest.raises(replay.S3ReplayError, match=r"(?:size|hash) mismatch"):
            replay.validate_internal_manifest(extracted)


def test_missing_failure_marker_fails_closed(tmp_path: Path) -> None:
    archive, _ = _build(tmp_path, "failure")
    with TemporaryDirectory(prefix="lts3f-", dir="C:/") as directory:
        extracted = Path(directory)
        _extract(archive, extracted)
        registry = json.loads(
            (extracted / replay.FAILURE_REGISTRY).read_text(encoding="utf-8")
        )
        (extracted / registry["failed_markers"][0]["path"]).unlink()
        with pytest.raises(replay.S3ReplayError, match="payload missing"):
            replay.validate_internal_manifest(extracted)


def test_payload_excludes_raw_archive_types_and_tongji_individual_truth() -> None:
    records = build.collect_payload(build.ROOT)
    forbidden = build.FORBIDDEN_SUFFIXES
    assert all(Path(path).suffix.lower() not in forbidden for path in records)
    assert not any("tongji" in path.lower() and "jsonl" in path.lower() for path in records)
    assert not any("_lifetwin_custody" in path.lower() for path in records)


def test_failure_registry_hashes_are_exact() -> None:
    result = replay.validate_failure_lineage(build.ROOT)
    assert result == {"frozen_failure_marker_count": 10, "status": "passed"}
