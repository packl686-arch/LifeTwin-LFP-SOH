from pathlib import Path

import pytest

from lifetwin.experiments.d_lfpdata_source_selection_a41 import (
    RUN_BASENAME,
    DLFPSSelectionA41Error,
    _metadata_inventory,
    _validate_output_root_contract,
)


def test_a41_metadata_inventory_uses_expected_nasa_counts() -> None:
    result = _metadata_inventory(Path(r"D:/LFPData"))
    assert result["payload_opened"] is False
    assert result["individual_rows_opened"] is False
    assert result["random_walk"]["mat_count"] == 28
    assert result["random_walk"]["rda_mirror_count"] == 28
    assert result["ordinary_ageing"]["mat_path_count"] == 38
    assert result["ordinary_ageing"]["unique_battery_id_count"] == 34


def test_a41_rejects_run_directory_as_output_root() -> None:
    with pytest.raises(DLFPSSelectionA41Error):
        _validate_output_root_contract(Path("parent") / RUN_BASENAME)
