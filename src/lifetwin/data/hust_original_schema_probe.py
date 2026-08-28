from __future__ import annotations

from collections import Counter
import gc
import json
from pathlib import Path
import pickle
from pathlib import PurePosixPath
from typing import Any, BinaryIO, Mapping
from zipfile import ZipFile

import pandas as pd

from lifetwin.data.hust_snapshot import (
    HUST_CAMPAIGN_ID,
    HUST_MENDELEY_ARCHIVE_SHA256,
    HUST_SOURCE_FAMILY_ID,
    audit_hust_mendeley_original_transport,
)
from lifetwin.data.pickle_opcode_audit import audit_pickle_opcodes


MAX_HUST_ORIGINAL_UNCOMPRESSED_ENTRY_BYTES = 90_000_000
HUST_ORIGINAL_STATIC_PROBE_SCHEMA_VERSION = (
    "lifetwin.hust_original_static_pickle_probe.v0.1"
)
HUST_ORIGINAL_ALLOWED_GLOBALS = frozenset(
    {
        ("builtins", "slice"),
        ("numpy", "dtype"),
        ("numpy", "ndarray"),
        ("numpy.core.multiarray", "_reconstruct"),
        ("numpy.core.multiarray", "scalar"),
        ("pandas.core.frame", "DataFrame"),
        ("pandas.core.indexes.base", "Index"),
        ("pandas.core.indexes.base", "_new_Index"),
        ("pandas.core.indexes.range", "RangeIndex"),
        ("pandas.core.internals.managers", "BlockManager"),
    }
)


class HustOriginalSchemaProbeError(ValueError):
    """Raised when the original HUST deposit fails its static Pickle gate."""


class HustOriginalAllowlistedUnpickler(pickle.Unpickler):
    """Resolve only the globals proven by the frozen 77-file static inventory."""

    def find_class(self, module: str, name: str) -> Any:
        if (module, name) not in HUST_ORIGINAL_ALLOWED_GLOBALS:
            raise HustOriginalSchemaProbeError(
                f"HUST original Pickle global is not allowlisted: {module}.{name}"
            )
        return super().find_class(module, name)

    def persistent_load(self, pid: object) -> Any:
        raise HustOriginalSchemaProbeError(
            "HUST original Pickle persistent references are forbidden: "
            f"{type(pid).__name__}"
        )


def load_hust_original_allowlisted_pickle(stream: BinaryIO) -> object:
    value = HustOriginalAllowlistedUnpickler(stream).load()
    if stream.read(1) != b"":
        raise HustOriginalSchemaProbeError(
            "HUST original Pickle contains trailing bytes or objects"
        )
    return value


def _exact_string_keys(value: object, *, context: str) -> tuple[str, ...]:
    if type(value) is not dict:
        raise HustOriginalSchemaProbeError(f"{context} must be an exact dict")
    keys = tuple(value)
    if any(type(key) is not str or not key for key in keys):
        raise HustOriginalSchemaProbeError(
            f"{context} keys must be non-empty strings"
        )
    return tuple(sorted(keys))


def _exact_positive_integer_keys(
    value: object,
    *,
    context: str,
) -> tuple[int, ...]:
    if type(value) is not dict or not value:
        raise HustOriginalSchemaProbeError(
            f"{context} must be a non-empty exact dict"
        )
    keys = tuple(value)
    if any(type(key) is not int or key <= 0 for key in keys):
        raise HustOriginalSchemaProbeError(
            f"{context} keys must be exact positive integers"
        )
    return keys


def _type_name(value: object) -> str:
    value_type = type(value)
    return f"{value_type.__module__}.{value_type.__qualname__}"


def probe_hust_original_object_structure(
    value: object,
    *,
    expected_cell_id: str,
) -> dict[str, object]:
    """Inspect keys and types only; do not inspect capacity or RUL scalar values."""

    outer_keys = _exact_string_keys(value, context="HUST original outer object")
    if outer_keys != (expected_cell_id,):
        raise HustOriginalSchemaProbeError(
            "HUST original filename differs from its sole outer key"
        )
    outer = value
    assert isinstance(outer, dict)
    cell = outer[expected_cell_id]
    inner_keys = _exact_string_keys(cell, context="HUST original cell object")
    required = {"data", "dq", "rul"}
    missing = sorted(required - set(inner_keys))
    if missing:
        raise HustOriginalSchemaProbeError(
            f"HUST original cell object is missing required keys: {missing}"
        )
    assert isinstance(cell, dict)
    dq = cell["dq"]
    rul = cell["rul"]
    data = cell["data"]
    dq_keys = _exact_positive_integer_keys(dq, context="dq")
    rul_keys = _exact_positive_integer_keys(rul, context="rul")
    data_keys = _exact_positive_integer_keys(data, context="data")
    if dq_keys != rul_keys or dq_keys != data_keys:
        raise HustOriginalSchemaProbeError(
            "HUST original dq/rul/data key order or identity differs"
        )

    dq_map = dq
    rul_map = rul
    data_map = data
    assert isinstance(dq_map, dict)
    assert isinstance(rul_map, dict)
    assert isinstance(data_map, dict)
    dq_value_types = tuple(sorted({_type_name(item) for item in dq_map.values()}))
    rul_value_types = tuple(sorted({_type_name(item) for item in rul_map.values()}))
    dataframe_column_schemas: set[tuple[str, ...]] = set()
    for frame in data_map.values():
        if type(frame) is not pd.DataFrame:
            raise HustOriginalSchemaProbeError(
                "HUST original data values must be exact pandas DataFrames"
            )
        columns = tuple(frame.columns)
        if any(type(column) is not str or not column for column in columns):
            raise HustOriginalSchemaProbeError(
                "HUST original DataFrame columns must be non-empty strings"
            )
        dataframe_column_schemas.add(columns)

    consecutive = all(
        right == left + 1 for left, right in zip(dq_keys, dq_keys[1:])
    )
    return {
        "inner_keys": inner_keys,
        "cycle_count": len(dq_keys),
        "cycle_keys_start_at_one": dq_keys[0] == 1,
        "cycle_keys_strictly_increasing": all(
            right > left for left, right in zip(dq_keys, dq_keys[1:])
        ),
        "cycle_keys_consecutive": consecutive,
        "p50_exact_key_prefix_available": dq_keys[:50] == tuple(range(1, 51)),
        "p100_exact_key_prefix_available": dq_keys[:100]
        == tuple(range(1, 101)),
        "dq_value_types": dq_value_types,
        "rul_value_types": rul_value_types,
        "dataframe_column_schemas": tuple(sorted(dataframe_column_schemas)),
    }


def verify_hust_original_static_probe(path: str | Path) -> dict[str, object]:
    artifact_path = Path(path)
    observed = json.loads(artifact_path.read_text(encoding="utf-8"))
    if observed.get("schema_version") != HUST_ORIGINAL_STATIC_PROBE_SCHEMA_VERSION:
        raise HustOriginalSchemaProbeError("HUST static probe schema changed")
    if observed.get("archive_sha256") != HUST_MENDELEY_ARCHIVE_SHA256:
        raise HustOriginalSchemaProbeError("HUST static probe snapshot changed")
    coverage = observed.get("coverage")
    if not isinstance(coverage, Mapping) or coverage.get("pkl_entry_count") != 77:
        raise HustOriginalSchemaProbeError("HUST static probe coverage is incomplete")
    expected_globals = [
        {"module": module, "name": name, "physical_cell_count": 77}
        for module, name in sorted(HUST_ORIGINAL_ALLOWED_GLOBALS)
    ]
    if observed.get("static_global_inventory") != expected_globals:
        raise HustOriginalSchemaProbeError("HUST static global inventory changed")
    risk = observed.get("risk_opcodes")
    if not isinstance(risk, Mapping) or any(
        risk.get(key) != 0
        for key in (
            "extension_count",
            "out_of_band_buffer_count",
            "persistent_reference_count",
            "trailing_entry_count",
        )
    ):
        raise HustOriginalSchemaProbeError(
            "HUST static probe contains forbidden risk opcodes"
        )
    access = observed.get("access_assertions")
    if not isinstance(access, Mapping) or access.get(
        "pickle_object_reconstruction_performed"
    ) is not False:
        raise HustOriginalSchemaProbeError(
            "HUST static probe reconstruction assertion changed"
        )
    return observed


def probe_hust_mendeley_original_pickle_opcodes(
    archive_path: str | Path,
    *,
    frozen_transport: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Scan all Pickle opcodes without importing globals or rebuilding objects."""

    path = Path(archive_path)
    frozen = (
        dict(frozen_transport)
        if frozen_transport is not None
        else audit_hust_mendeley_original_transport(path)
    )
    snapshot_id = frozen.get("snapshot_id")
    archive_sha256 = frozen.get("archive_sha256")
    if not isinstance(snapshot_id, str) or not snapshot_id:
        raise HustOriginalSchemaProbeError("HUST original snapshot_id is missing")
    if not isinstance(archive_sha256, str) or len(archive_sha256) != 64:
        raise HustOriginalSchemaProbeError(
            "HUST original archive SHA-256 is missing"
        )
    inventory = frozen.get("inventory")
    if not isinstance(inventory, Mapping):
        raise HustOriginalSchemaProbeError("HUST original inventory is missing")
    expected_count = inventory.get("physical_cell_count")
    if type(expected_count) is not int or expected_count != 77:
        raise HustOriginalSchemaProbeError(
            "HUST original physical-cell count is not the frozen 77"
        )

    protocol_file_counts: Counter[int | None] = Counter()
    global_file_counts: Counter[tuple[str, str]] = Counter()
    opcode_counts: Counter[str] = Counter()
    entry_count = 0
    total_opcode_count = 0
    total_reduce_count = 0
    total_build_count = 0
    persistent_count = 0
    extension_count = 0
    out_of_band_count = 0
    trailing_entry_count = 0

    with ZipFile(path) as archive:
        entries = sorted(
            (info for info in archive.infolist() if not info.is_dir()),
            key=lambda info: info.filename,
        )
        if len(entries) != expected_count:
            raise HustOriginalSchemaProbeError(
                "HUST original archive member count changed after transport audit"
            )
        for info in entries:
            if info.file_size > MAX_HUST_ORIGINAL_UNCOMPRESSED_ENTRY_BYTES:
                raise HustOriginalSchemaProbeError(
                    "HUST original member exceeds the frozen static-scan budget: "
                    f"{info.filename}"
                )
            with archive.open(info, "r") as stream:
                audit = audit_pickle_opcodes(stream)
            entry_count += 1
            protocol_file_counts[audit.protocol] += 1
            total_opcode_count += audit.opcode_count
            total_reduce_count += audit.reduce_opcode_count
            total_build_count += audit.build_opcode_count
            persistent_count += audit.persistent_reference_opcode_count
            extension_count += audit.extension_opcode_count
            out_of_band_count += audit.out_of_band_buffer_opcode_count
            trailing_entry_count += audit.trailing_byte_count_at_least_one
            opcode_counts.update(dict(audit.opcode_counts))
            global_file_counts.update(
                (reference.module, reference.name)
                for reference in audit.global_references
            )

    if entry_count != expected_count:
        raise HustOriginalSchemaProbeError(
            "HUST original static probe did not cover every physical cell"
        )
    if persistent_count:
        raise HustOriginalSchemaProbeError(
            "HUST original Pickles use persistent references"
        )
    if extension_count:
        raise HustOriginalSchemaProbeError("HUST original Pickles use EXT opcodes")
    if out_of_band_count:
        raise HustOriginalSchemaProbeError(
            "HUST original Pickles use out-of-band buffers"
        )
    if trailing_entry_count:
        raise HustOriginalSchemaProbeError(
            "HUST original Pickles contain trailing bytes or objects"
        )

    return {
        "schema_version": "lifetwin.hust_original_static_pickle_probe.v0.1",
        "campaign_id": HUST_CAMPAIGN_ID,
        "source_family_id": HUST_SOURCE_FAMILY_ID,
        "snapshot_id": snapshot_id,
        "archive_sha256": archive_sha256,
        "coverage": {
            "pkl_entry_count": entry_count,
            "maximum_uncompressed_entry_bytes": (
                MAX_HUST_ORIGINAL_UNCOMPRESSED_ENTRY_BYTES
            ),
            "total_opcode_count": total_opcode_count,
            "protocol_file_counts": [
                {"protocol": protocol, "physical_cell_count": count}
                for protocol, count in sorted(
                    protocol_file_counts.items(),
                    key=lambda item: (-1 if item[0] is None else item[0]),
                )
            ],
        },
        "static_global_inventory": [
            {"module": module, "name": name, "physical_cell_count": count}
            for (module, name), count in sorted(global_file_counts.items())
        ],
        "aggregate_opcode_counts": [
            {"opcode": opcode, "count": count}
            for opcode, count in sorted(opcode_counts.items())
        ],
        "risk_opcodes": {
            "reduce_count": total_reduce_count,
            "build_count": total_build_count,
            "persistent_reference_count": persistent_count,
            "extension_count": extension_count,
            "out_of_band_buffer_count": out_of_band_count,
            "trailing_entry_count": trailing_entry_count,
        },
        "access_assertions": {
            "pickle_object_reconstruction_performed": False,
            "global_import_performed": False,
            "member_values_interpreted": False,
            "individual_capacity_or_rul_exported": False,
            "model_training_performed": False,
            "training_authorized": False,
        },
        "status": "passed_static_opcode_inventory",
        "remaining_gate": (
            "freeze an exact global allowlist and aggregate-only schema contract "
            "before any restricted object reconstruction"
        ),
    }


def probe_hust_mendeley_original_object_schema(
    archive_path: str | Path,
    *,
    static_probe_path: str | Path,
    frozen_transport: Mapping[str, object] | None = None,
) -> dict[str, object]:
    """Reconstruct all objects under the exact allowlist and export schema only."""

    verify_hust_original_static_probe(static_probe_path)
    path = Path(archive_path)
    frozen = (
        dict(frozen_transport)
        if frozen_transport is not None
        else audit_hust_mendeley_original_transport(path)
    )
    if frozen.get("archive_sha256") != HUST_MENDELEY_ARCHIVE_SHA256:
        raise HustOriginalSchemaProbeError("HUST original transport hash changed")
    inventory = frozen.get("inventory")
    if not isinstance(inventory, Mapping):
        raise HustOriginalSchemaProbeError("HUST original inventory is missing")
    expected_count = inventory.get("physical_cell_count")
    if type(expected_count) is not int or expected_count != 77:
        raise HustOriginalSchemaProbeError(
            "HUST original physical-cell count is not the frozen 77"
        )

    inner_schemas: Counter[tuple[str, ...]] = Counter()
    dq_type_file_counts: Counter[str] = Counter()
    rul_type_file_counts: Counter[str] = Counter()
    dataframe_schema_file_counts: Counter[tuple[str, ...]] = Counter()
    opened = 0
    reconstructed = 0
    identity_match_count = 0
    aligned_mapping_count = 0
    starts_at_one_count = 0
    strictly_increasing_count = 0
    consecutive_count = 0
    p50_count = 0
    p100_count = 0

    with ZipFile(path) as archive:
        entries = sorted(
            (info for info in archive.infolist() if not info.is_dir()),
            key=lambda info: info.filename,
        )
        if len(entries) != expected_count:
            raise HustOriginalSchemaProbeError(
                "HUST original member count changed after transport audit"
            )
        for info in entries:
            if info.file_size > MAX_HUST_ORIGINAL_UNCOMPRESSED_ENTRY_BYTES:
                raise HustOriginalSchemaProbeError(
                    "HUST original member exceeds the reconstruction budget: "
                    f"{info.filename}"
                )
            expected_cell_id = PurePosixPath(info.filename).stem
            with archive.open(info, "r") as stream:
                opened += 1
                value = load_hust_original_allowlisted_pickle(stream)
                reconstructed += 1
            result = probe_hust_original_object_structure(
                value, expected_cell_id=expected_cell_id
            )
            identity_match_count += 1
            aligned_mapping_count += 1
            inner_schemas[result["inner_keys"]] += 1
            dq_type_file_counts.update(result["dq_value_types"])
            rul_type_file_counts.update(result["rul_value_types"])
            dataframe_schema_file_counts.update(
                result["dataframe_column_schemas"]
            )
            starts_at_one_count += int(result["cycle_keys_start_at_one"])
            strictly_increasing_count += int(
                result["cycle_keys_strictly_increasing"]
            )
            consecutive_count += int(result["cycle_keys_consecutive"])
            p50_count += int(result["p50_exact_key_prefix_available"])
            p100_count += int(result["p100_exact_key_prefix_available"])
            del value
            gc.collect()

    if opened != expected_count or reconstructed != expected_count:
        raise HustOriginalSchemaProbeError(
            "HUST original object probe did not reconstruct every physical cell"
        )
    return {
        "schema_version": "lifetwin.hust_original_object_schema_probe.v0.1",
        "campaign_id": HUST_CAMPAIGN_ID,
        "source_family_id": HUST_SOURCE_FAMILY_ID,
        "snapshot_id": frozen["snapshot_id"],
        "archive_sha256": frozen["archive_sha256"],
        "restricted_reconstruction": {
            "allowed_globals": [
                {"module": module, "name": name}
                for module, name in sorted(HUST_ORIGINAL_ALLOWED_GLOBALS)
            ],
            "maximum_uncompressed_entry_bytes": (
                MAX_HUST_ORIGINAL_UNCOMPRESSED_ENTRY_BYTES
            ),
            "pkl_entry_open_count": opened,
            "allowlisted_reconstruction_count": reconstructed,
        },
        "identity": {
            "filename_outer_key_match_count": identity_match_count,
            "filename_outer_key_mismatch_count": 0,
        },
        "schema": {
            "inner_key_variants": [
                {"keys": list(keys), "physical_cell_count": count}
                for keys, count in sorted(inner_schemas.items())
            ],
            "dq_value_type_file_counts": [
                {"type": name, "physical_cell_count": count}
                for name, count in sorted(dq_type_file_counts.items())
            ],
            "rul_value_type_file_counts": [
                {"type": name, "physical_cell_count": count}
                for name, count in sorted(rul_type_file_counts.items())
            ],
            "dataframe_column_schema_file_counts": [
                {"columns": list(columns), "physical_cell_count": count}
                for columns, count in sorted(dataframe_schema_file_counts.items())
            ],
            "dq_rul_data_key_order_and_identity_aligned_count": (
                aligned_mapping_count
            ),
            "cycle_keys_start_at_one_count": starts_at_one_count,
            "cycle_keys_strictly_increasing_count": strictly_increasing_count,
            "cycle_keys_consecutive_count": consecutive_count,
            "canonical_cycle_index_candidate": (
                "exact positive integer dq/rul/data keys if all 77 start at one, "
                "increase strictly, and are consecutive"
            ),
        },
        "prefix_presence_before_capacity_screen": {
            "p50_exact_key_prefix_available_count": p50_count,
            "p100_exact_key_prefix_available_count": p100_count,
            "capacity_values_inspected": False,
            "rul_values_inspected": False,
            "observed_l80_checked": False,
        },
        "access_assertions": {
            "full_object_reconstructed_in_restricted_process": True,
            "dataframe_values_materialized_in_restricted_process": True,
            "rul_values_materialized_in_restricted_process": True,
            "capacity_or_rul_scalar_values_inspected_by_probe_logic": False,
            "individual_cycle_count_exported": False,
            "individual_capacity_or_rul_exported": False,
            "model_training_performed": False,
            "training_authorized": False,
            "confirmation_eligible": False,
        },
        "status": "passed_allowlisted_schema_and_key_probe",
        "remaining_gate": (
            "freeze raw dq units, cycle-key, Q_ref, L80, prefix release, and "
            "minimum event rules before any numeric capacity access"
        ),
    }
