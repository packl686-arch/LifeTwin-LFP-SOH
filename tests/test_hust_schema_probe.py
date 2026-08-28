from __future__ import annotations

import io
import os
import pickle

import pytest

from lifetwin.data.hust_schema_probe import (
    HustSchemaProbeError,
    load_primitive_pickle,
    primitive_pickle_bytes,
    probe_hust_object,
)


def _cycle(number: int) -> dict[str, object]:
    return {
        "cycle_number": number,
        "current_in_A": [1.0, -1.0],
        "voltage_in_V": [3.4, 2.9],
        "charge_capacity_in_Ah": [0.0, 1.0],
        "discharge_capacity_in_Ah": [0.0, 1.0],
        "time_in_s": [0.0, 1.0],
        "temperature_in_C": None,
        "internal_resistance_in_ohm": None,
    }


def _cell(cell_id: str = "HUST_1-1", cycles: int = 100) -> dict[str, object]:
    protocol = {
        "rate_in_C": 1.0,
        "current_in_A": None,
        "voltage_in_V": None,
        "power_in_W": None,
        "start_voltage_in_V": None,
        "start_soc": 1.0,
        "end_voltage_in_V": 2.0,
        "end_soc": 0.0,
    }
    return {
        "cell_id": cell_id,
        "cycle_data": [_cycle(index) for index in range(1, cycles + 1)],
        "form_factor": "cylindrical_18650",
        "anode_material": "graphite",
        "cathode_material": "LFP",
        "nominal_capacity_in_Ah": 1.1,
        "charge_protocol": [protocol],
        "discharge_protocol": [protocol],
        "SOC_interval": [0, 1],
    }


def test_primitive_only_unpickler_accepts_built_in_container_tree() -> None:
    value = _cell()
    loaded = load_primitive_pickle(io.BytesIO(primitive_pickle_bytes(value)))

    assert loaded == value


def test_primitive_only_unpickler_rejects_global_callable(tmp_path) -> None:
    marker = tmp_path / "must-not-exist.txt"

    class Malicious:
        def __reduce__(self):
            return os.system, (f'echo unsafe > "{marker}"',)

    payload = pickle.dumps(Malicious(), protocol=pickle.HIGHEST_PROTOCOL)
    with pytest.raises(HustSchemaProbeError, match="global resolution is forbidden"):
        load_primitive_pickle(io.BytesIO(payload))
    assert not marker.exists()


def test_primitive_only_unpickler_rejects_trailing_object() -> None:
    payload = primitive_pickle_bytes({"safe": True}) + primitive_pickle_bytes({"extra": 1})

    with pytest.raises(HustSchemaProbeError, match="trailing"):
        load_primitive_pickle(io.BytesIO(payload))


def test_hust_object_probe_reports_prefix_presence_without_capacity_values() -> None:
    result = probe_hust_object(_cell(), expected_cell_id="HUST_1-1")

    assert result["cycle_count"] == 100
    assert result["p50_sequence_available"] is True
    assert result["p100_sequence_available"] is True
    assert result["stored_cycle_numbers_start_at_one"] is True
    assert result["stored_cycle_numbers_consecutive"] is True


def test_hust_object_probe_rejects_filename_identity_mismatch() -> None:
    with pytest.raises(HustSchemaProbeError, match="cell_id differs"):
        probe_hust_object(_cell("HUST_1-2"), expected_cell_id="HUST_1-1")


def test_hust_object_probe_rejects_outcome_like_sidecar_key() -> None:
    cell = _cell()
    cell["cycle_life"] = 999

    with pytest.raises(HustSchemaProbeError, match="forbidden outcome-like"):
        probe_hust_object(cell, expected_cell_id="HUST_1-1")


def test_hust_object_probe_rejects_unaligned_cycle_arrays() -> None:
    cell = _cell(cycles=1)
    cell["cycle_data"][0]["time_in_s"] = [0.0]

    with pytest.raises(HustSchemaProbeError, match="unequal lengths"):
        probe_hust_object(cell, expected_cell_id="HUST_1-1")
