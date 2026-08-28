from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile

from lifetwin.data.isu_ilcc_archive_inventory import verify_archive_snapshot


def test_real_isu_snapshot_uses_custom_archive_schema_without_payload_access() -> None:
    root = Path(__file__).resolve().parents[1]
    snapshot = json.loads(
        (root / "research/early_cycle_shift/ISU_ILCC_RAW_ARCHIVE_SNAPSHOT_V0.json").read_text(
            encoding="utf-8"
        )
    )
    assert snapshot["schema_version"] == "lifetwin.isu_ilcc_raw_archive_snapshot.v0.1"
    archives = snapshot["archives"]
    assert {item["name"] for item in archives} == {"Cycling_json.zip", "RPT_json.zip"}
    assert snapshot["assertions"]["zip_member_payload_opened"] is False
    assert snapshot["assertions"]["individual_capacity_or_l80_accessed"] is False


def test_custom_verifier_returns_verified_zip_path_mapping() -> None:
    temp_root = Path("D:/LFPData/_lifetwin_pytest")
    temp_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=temp_root) as temp_dir:
        tmp_path = Path(temp_dir)
        entries = []
        for name, data in (("Cycling_json.zip", b"cycling-metadata-only"), ("RPT_json.zip", b"rpt-metadata-only")):
            path = tmp_path / name
            path.write_bytes(data)
            entries.append(
                {
                    "name": name,
                    "size_bytes": len(data),
                    "md5": hashlib.md5(data, usedforsecurity=False).hexdigest(),
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
            )
        verified = verify_archive_snapshot(tmp_path, {"archives": entries})
        assert set(verified) == {"Cycling_json.zip", "RPT_json.zip"}
        assert all(isinstance(path, Path) for path in verified.values())
