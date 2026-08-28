from __future__ import annotations

from pathlib import Path

import pytest

from lifetwin.data.snl_local_snapshot import (
    SNLLocalSnapshotError,
    build_snl_lfp_local_snapshot_manifest,
    inventory_snl_lfp_pairs,
    parse_snl_lfp_filename,
)


def _make_pair(root: Path, condition_token: str) -> None:
    base = f"SNL_18650_LFP_25C_0-100_0.5-{condition_token}C_a"
    (root / f"{base}_cycle_data.csv").write_bytes(b"cycle-header\n")
    (root / f"{base}_timeseries.csv").write_bytes(b"timeseries-header\n")


def test_parse_snl_lfp_filename_is_identity_only() -> None:
    identity = parse_snl_lfp_filename(
        "SNL_18650_LFP_25C_0-100_0.5-1C_a_cycle_data.csv"
    )

    assert identity.physical_cell_id == "SNL_18650_LFP_25C_0-100_0.5-1C_a"
    assert identity.file_kind == "cycle_data"


def test_inventory_requires_exact_complete_pairs(tmp_path: Path) -> None:
    _make_pair(tmp_path, "1")
    identities = inventory_snl_lfp_pairs(tmp_path, expected_pair_count=1)
    assert len(identities) == 2

    (tmp_path / "SNL_18650_LFP_25C_0-100_0.5-1C_a_timeseries.csv").unlink()
    with pytest.raises(SNLLocalSnapshotError, match="Incomplete SNL file pairs"):
        inventory_snl_lfp_pairs(tmp_path, expected_pair_count=1)


def test_inventory_rejects_unexpected_files(tmp_path: Path) -> None:
    _make_pair(tmp_path, "1")
    (tmp_path / "labels.csv").write_bytes(b"life\n999\n")

    with pytest.raises(SNLLocalSnapshotError, match="Unexpected SNL LFP filename"):
        inventory_snl_lfp_pairs(tmp_path, expected_pair_count=1)


def test_frozen_local_manifest_hashes_all_sixty_files_without_semantic_parse(
    tmp_path: Path,
) -> None:
    for condition_token in map(str, range(1, 31)):
        _make_pair(tmp_path, condition_token)

    manifest = build_snl_lfp_local_snapshot_manifest(tmp_path)

    assert manifest["file_count"] == 60
    assert len(manifest["entries"]) == 60
    assert manifest["assertions"]["file_bytes_streamed_for_hash_only"] is True
    assert manifest["assertions"]["semantic_content_parse_performed"] is False
    assert manifest["assertions"]["individual_outcomes_materialized"] is False
    assert manifest["assertions"]["training_authorized_by_manifest"] is False
