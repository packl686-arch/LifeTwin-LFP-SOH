from __future__ import annotations

from collections import Counter
import gc
import io
import pickle
from pathlib import Path, PurePosixPath
from typing import Any, BinaryIO
from zipfile import ZipFile

from lifetwin.data.hust_snapshot import audit_frozen_hust_zenodo_snapshot


MAX_HUST_UNCOMPRESSED_ENTRY_BYTES = 90_000_000
REQUIRED_TOP_LEVEL_KEYS = frozenset(
    {
        "cell_id",
        "cycle_data",
        "form_factor",
        "anode_material",
        "cathode_material",
        "nominal_capacity_in_Ah",
        "charge_protocol",
        "discharge_protocol",
    }
)
REQUIRED_CYCLE_KEYS = frozenset(
    {
        "cycle_number",
        "current_in_A",
        "voltage_in_V",
        "charge_capacity_in_Ah",
        "discharge_capacity_in_Ah",
        "time_in_s",
    }
)
ALIGNED_CYCLE_ARRAY_KEYS = (
    "current_in_A",
    "voltage_in_V",
    "charge_capacity_in_Ah",
    "discharge_capacity_in_Ah",
    "time_in_s",
)
FORBIDDEN_OUTCOME_KEY_TOKENS = (
    "cycle_life",
    "end_of_life",
    "life_label",
    "remaining_useful_life",
    "target_life",
)


class HustSchemaProbeError(ValueError):
    """Raised when a processed HUST object violates the restricted schema gate."""


class PrimitiveOnlyUnpickler(pickle.Unpickler):
    """Allow Pickle container opcodes but reject every global or persistent object."""

    def find_class(self, module: str, name: str) -> Any:
        raise HustSchemaProbeError(
            f"Pickle global resolution is forbidden: {module}.{name}"
        )

    def persistent_load(self, pid: object) -> Any:
        raise HustSchemaProbeError(
            f"Pickle persistent references are forbidden: {type(pid).__name__}"
        )


def load_primitive_pickle(stream: BinaryIO) -> object:
    """Load one primitive-only Pickle and reject trailing serialized objects."""

    value = PrimitiveOnlyUnpickler(stream).load()
    if stream.read(1) != b"":
        raise HustSchemaProbeError("Pickle entry contains trailing bytes or objects")
    return value


def _string_key_set(value: object, *, context: str) -> tuple[str, ...]:
    if type(value) is not dict:
        raise HustSchemaProbeError(f"{context} must be an exact dict")
    keys = tuple(value)
    if any(type(key) is not str or not key for key in keys):
        raise HustSchemaProbeError(f"{context} keys must be non-empty strings")
    return tuple(sorted(keys))


def _validate_protocols(value: object, *, context: str) -> tuple[tuple[str, ...], ...]:
    if type(value) is not list:
        raise HustSchemaProbeError(f"{context} must be an exact list")
    schemas: list[tuple[str, ...]] = []
    for index, protocol in enumerate(value):
        schemas.append(
            _string_key_set(protocol, context=f"{context}[{index}]")
        )
    return tuple(schemas)


def probe_hust_object(
    value: object,
    *,
    expected_cell_id: str,
) -> dict[str, object]:
    """Validate identity and structure without inspecting capacity array values."""

    top_level_keys = _string_key_set(value, context="HUST object")
    data = value
    assert isinstance(data, dict)
    missing = sorted(REQUIRED_TOP_LEVEL_KEYS - set(top_level_keys))
    if missing:
        raise HustSchemaProbeError(f"HUST object is missing required keys: {missing}")
    forbidden = sorted(
        key
        for key in top_level_keys
        if any(token in key.casefold() for token in FORBIDDEN_OUTCOME_KEY_TOKENS)
    )
    if forbidden:
        raise HustSchemaProbeError(
            f"HUST object contains forbidden outcome-like keys: {forbidden}"
        )
    if type(data["cell_id"]) is not str or data["cell_id"] != expected_cell_id:
        raise HustSchemaProbeError("HUST internal cell_id differs from the filename")

    cycle_data = data["cycle_data"]
    if type(cycle_data) is not list or not cycle_data:
        raise HustSchemaProbeError("HUST cycle_data must be a non-empty exact list")
    cycle_schemas: Counter[tuple[str, ...]] = Counter()
    stored_cycle_numbers: list[int] = []
    for sequence_index, cycle in enumerate(cycle_data, start=1):
        cycle_keys = _string_key_set(
            cycle, context=f"cycle_data[{sequence_index - 1}]"
        )
        cycle_schemas[cycle_keys] += 1
        cycle_dict = cycle
        assert isinstance(cycle_dict, dict)
        missing_cycle = sorted(REQUIRED_CYCLE_KEYS - set(cycle_keys))
        if missing_cycle:
            raise HustSchemaProbeError(
                f"HUST cycle is missing required keys: {missing_cycle}"
            )
        cycle_number = cycle_dict["cycle_number"]
        if type(cycle_number) is not int:
            raise HustSchemaProbeError("HUST stored cycle_number must be an exact int")
        stored_cycle_numbers.append(cycle_number)

        lengths: list[int] = []
        for key in ALIGNED_CYCLE_ARRAY_KEYS:
            array = cycle_dict[key]
            if type(array) is not list or not array:
                raise HustSchemaProbeError(
                    f"HUST {key} must be a non-empty exact list"
                )
            lengths.append(len(array))
        if len(set(lengths)) != 1:
            raise HustSchemaProbeError("HUST aligned cycle arrays have unequal lengths")
        temperature = cycle_dict.get("temperature_in_C")
        if temperature is not None and (
            type(temperature) is not list or len(temperature) != lengths[0]
        ):
            raise HustSchemaProbeError(
                "HUST temperature array must be absent or align with cycle arrays"
            )

    charge_schemas = _validate_protocols(
        data["charge_protocol"], context="charge_protocol"
    )
    discharge_schemas = _validate_protocols(
        data["discharge_protocol"], context="discharge_protocol"
    )
    cycle_count = len(cycle_data)
    consecutive = all(
        right == left + 1
        for left, right in zip(stored_cycle_numbers, stored_cycle_numbers[1:])
    )
    return {
        "top_level_keys": top_level_keys,
        "cycle_schemas": tuple(sorted(cycle_schemas)),
        "charge_protocol_schemas": tuple(sorted(set(charge_schemas))),
        "discharge_protocol_schemas": tuple(sorted(set(discharge_schemas))),
        "cycle_count": cycle_count,
        "stored_cycle_numbers_start_at_one": stored_cycle_numbers[0] == 1,
        "stored_cycle_numbers_consecutive": consecutive,
        "p50_sequence_available": cycle_count >= 50,
        "p100_sequence_available": cycle_count >= 100,
    }


def _schema_summary(counter: Counter[tuple[str, ...]]) -> list[dict[str, object]]:
    return [
        {"keys": list(keys), "physical_cell_count": count}
        for keys, count in sorted(counter.items())
    ]


def probe_frozen_hust_archive_schema(archive_path: str | Path) -> dict[str, object]:
    """Probe all 77 objects with no globals and export aggregate schema facts only."""

    path = Path(archive_path)
    frozen = audit_frozen_hust_zenodo_snapshot(path)
    top_level_schemas: Counter[tuple[str, ...]] = Counter()
    cycle_schemas: Counter[tuple[str, ...]] = Counter()
    charge_schemas: Counter[tuple[str, ...]] = Counter()
    discharge_schemas: Counter[tuple[str, ...]] = Counter()
    opened = 0
    deserialized = 0
    p50_count = 0
    p100_count = 0
    starts_at_one_count = 0
    consecutive_count = 0

    with ZipFile(path) as archive:
        entries = sorted(
            (info for info in archive.infolist() if not info.is_dir()),
            key=lambda info: info.filename,
        )
        for info in entries:
            if info.file_size > MAX_HUST_UNCOMPRESSED_ENTRY_BYTES:
                raise HustSchemaProbeError(
                    f"HUST entry exceeds the frozen probe budget: {info.filename}"
                )
            expected_cell_id = PurePosixPath(info.filename).stem
            with archive.open(info, "r") as stream:
                opened += 1
                value = load_primitive_pickle(stream)
                deserialized += 1
            result = probe_hust_object(value, expected_cell_id=expected_cell_id)
            top_level_schemas[result["top_level_keys"]] += 1
            for schema in result["cycle_schemas"]:
                cycle_schemas[schema] += 1
            for schema in result["charge_protocol_schemas"]:
                charge_schemas[schema] += 1
            for schema in result["discharge_protocol_schemas"]:
                discharge_schemas[schema] += 1
            p50_count += int(result["p50_sequence_available"])
            p100_count += int(result["p100_sequence_available"])
            starts_at_one_count += int(result["stored_cycle_numbers_start_at_one"])
            consecutive_count += int(result["stored_cycle_numbers_consecutive"])
            del value
            gc.collect()

    physical_cell_count = int(frozen["inventory"]["physical_cell_count"])
    if opened != physical_cell_count or deserialized != physical_cell_count:
        raise HustSchemaProbeError("HUST schema probe did not cover every physical cell")
    return {
        "schema_version": "lifetwin.hust_restricted_schema_probe.v0.1",
        "snapshot_id": frozen["snapshot_id"],
        "archive_sha256": frozen["archive_sha256"],
        "physical_cell_count": physical_cell_count,
        "restricted_pickle": {
            "global_resolution_allowed": False,
            "persistent_reference_allowed": False,
            "maximum_uncompressed_entry_bytes": MAX_HUST_UNCOMPRESSED_ENTRY_BYTES,
            "pkl_entry_open_count": opened,
            "primitive_deserialization_count": deserialized,
        },
        "identity": {
            "filename_internal_id_match_count": physical_cell_count,
            "filename_internal_id_mismatch_count": 0,
        },
        "schema": {
            "top_level_variants": _schema_summary(top_level_schemas),
            "cycle_variants": _schema_summary(cycle_schemas),
            "charge_protocol_variants": _schema_summary(charge_schemas),
            "discharge_protocol_variants": _schema_summary(discharge_schemas),
            "stored_cycle_numbers_start_at_one_count": starts_at_one_count,
            "stored_cycle_numbers_consecutive_count": consecutive_count,
            "canonical_cycle_index_rule": "one_based_sequence_order_not_stored_number",
        },
        "prefix_presence_before_soh_and_l80_screen": {
            "p50_sequence_available_count": p50_count,
            "p100_sequence_available_count": p100_count,
            "soh_at_landmark_checked": False,
            "observed_l80_checked": False,
        },
        "access_assertions": {
            "full_object_materialized_in_restricted_process": True,
            "capacity_array_values_inspected_by_probe_logic": False,
            "individual_curve_or_l80_exported": False,
            "per_cell_cycle_count_exported": False,
            "model_training_performed": False,
            "training_authorized": False,
            "direct_prefix_capable": False,
        },
        "status": "passed_schema_and_internal_id_only",
        "remaining_gate": (
            "derive prefix-only development packages and aggregate L80/censoring "
            "eligibility in a separate guarded release"
        ),
    }


def primitive_pickle_bytes(value: object) -> bytes:
    """Test helper for deterministic primitive Pickle fixtures."""

    buffer = io.BytesIO()
    pickle.dump(value, buffer, protocol=pickle.HIGHEST_PROTOCOL)
    return buffer.getvalue()
