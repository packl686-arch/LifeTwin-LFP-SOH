from __future__ import annotations

from dataclasses import asdict
import io
import pickle
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd
import pytest

from lifetwin.data.hust_original_schema_probe import (
    HustOriginalSchemaProbeError,
    load_hust_original_allowlisted_pickle,
    probe_hust_original_object_structure,
    probe_hust_mendeley_original_pickle_opcodes,
)
from lifetwin.data.hust_snapshot import (
    HUST_EXPECTED_PHYSICAL_IDS,
    audit_hust_mendeley_original_archive_inventory,
)


def _write_original_fixture(
    path: Path,
    *,
    pandas_payload: bool = False,
    trailing_payload: bool = False,
) -> None:
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("our_data/", b"")
        for physical_id in HUST_EXPECTED_PHYSICAL_IDS:
            value: object = {physical_id: {"dq": {1: 1100.0}}}
            if pandas_payload:
                value = {
                    physical_id: {
                        "dq": {1: 1100.0},
                        "data": {1: pd.DataFrame({"Voltage (V)": [3.3]})},
                    }
                }
            payload = pickle.dumps(value, protocol=pickle.HIGHEST_PROTOCOL)
            if trailing_payload and physical_id == HUST_EXPECTED_PHYSICAL_IDS[0]:
                payload += pickle.dumps({"unexpected": True})
            archive.writestr(f"our_data/{physical_id}.pkl", payload)


def _transport_fixture(path: Path) -> dict[str, object]:
    return {
        "snapshot_id": "TEST_HUST_ORIGINAL",
        "archive_sha256": "a" * 64,
        "inventory": asdict(
            audit_hust_mendeley_original_archive_inventory(path)
        ),
    }


def test_static_original_probe_covers_all_members_without_reconstruction(
    tmp_path: Path,
) -> None:
    archive_path = tmp_path / "our_data.zip"
    _write_original_fixture(archive_path, pandas_payload=True)

    result = probe_hust_mendeley_original_pickle_opcodes(
        archive_path, frozen_transport=_transport_fixture(archive_path)
    )

    assert result["coverage"]["pkl_entry_count"] == 77
    assert result["access_assertions"]["pickle_object_reconstruction_performed"] is False
    assert result["access_assertions"]["training_authorized"] is False
    assert any(
        item["name"] == "DataFrame"
        for item in result["static_global_inventory"]
    )


def test_static_original_probe_rejects_trailing_pickle_object(
    tmp_path: Path,
) -> None:
    archive_path = tmp_path / "our_data.zip"
    _write_original_fixture(archive_path, trailing_payload=True)

    with pytest.raises(HustOriginalSchemaProbeError, match="trailing"):
        probe_hust_mendeley_original_pickle_opcodes(
            archive_path, frozen_transport=_transport_fixture(archive_path)
        )


def _original_object(*, cycle_count: int = 100) -> dict[str, object]:
    keys = range(1, cycle_count + 1)
    return {
        "1-1": {
            "dq": {key: 1100.0 for key in keys},
            "rul": {key: cycle_count - key for key in keys},
            "data": {
                key: pd.DataFrame(
                    {
                        "Voltage (V)": [3.3],
                        "Capacity (mAh)": [1100.0],
                    }
                )
                for key in keys
            },
        }
    }


def test_original_object_probe_checks_keys_without_capacity_values() -> None:
    result = probe_hust_original_object_structure(
        _original_object(), expected_cell_id="1-1"
    )

    assert result["inner_keys"] == ("data", "dq", "rul")
    assert result["cycle_keys_start_at_one"] is True
    assert result["cycle_keys_consecutive"] is True
    assert result["p50_exact_key_prefix_available"] is True
    assert result["p100_exact_key_prefix_available"] is True
    assert result["dq_value_types"] == ("builtins.float",)


def test_original_object_probe_rejects_misaligned_outcome_keys() -> None:
    value = _original_object()
    value["1-1"]["rul"].pop(100)

    with pytest.raises(HustOriginalSchemaProbeError, match="key order"):
        probe_hust_original_object_structure(value, expected_cell_id="1-1")


def test_allowlisted_loader_accepts_primitive_containers() -> None:
    expected = {"1-1": {"dq": {1: 1100.0}}}
    payload = pickle.dumps(expected, protocol=4)

    observed = load_hust_original_allowlisted_pickle(io.BytesIO(payload))

    assert observed == expected


def test_allowlisted_loader_rejects_unfrozen_current_pandas_global() -> None:
    payload = pickle.dumps(pd.DataFrame({"x": [1]}), protocol=4)

    with pytest.raises(HustOriginalSchemaProbeError, match="not allowlisted"):
        load_hust_original_allowlisted_pickle(io.BytesIO(payload))
