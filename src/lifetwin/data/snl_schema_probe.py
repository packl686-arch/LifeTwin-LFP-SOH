from __future__ import annotations

import csv
from io import StringIO
from pathlib import Path
from typing import Any, Mapping

from lifetwin.data.snl_local_snapshot import inventory_snl_lfp_pairs
from lifetwin.data.snapshot_manifest import verify_snapshot_manifest


SNL_HEADER_PROBE_SCHEMA_VERSION = "lifetwin.snl_header_probe.v0.1"
DEFAULT_MAX_HEADER_BYTES = 16_384


class SNLHeaderProbeError(ValueError):
    """Raised when an SNL CSV header cannot be audited without reading rows."""


def read_csv_header_only(
    path: str | Path,
    *,
    max_header_bytes: int = DEFAULT_MAX_HEADER_BYTES,
) -> tuple[str, ...]:
    """Read exactly one CSV record and reject oversized or ambiguous headers."""

    if max_header_bytes <= 0:
        raise SNLHeaderProbeError("max_header_bytes must be positive")
    source = Path(path)
    with source.open("rb", buffering=0) as stream:
        header_bytes = stream.readline(max_header_bytes + 1)
    if not header_bytes:
        raise SNLHeaderProbeError(f"CSV is empty: {source.name}")
    if len(header_bytes) > max_header_bytes:
        raise SNLHeaderProbeError(f"CSV header exceeds byte budget: {source.name}")
    if not header_bytes.endswith((b"\n", b"\r")):
        raise SNLHeaderProbeError(f"CSV header is not newline-terminated: {source.name}")
    try:
        text = header_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SNLHeaderProbeError(
            f"CSV header is not UTF-8 compatible: {source.name}"
        ) from exc
    rows = list(csv.reader(StringIO(text)))
    if len(rows) != 1:
        raise SNLHeaderProbeError(f"Expected exactly one CSV header: {source.name}")
    columns = tuple(column.strip() for column in rows[0])
    if not columns or any(not column for column in columns):
        raise SNLHeaderProbeError(f"CSV header contains blank columns: {source.name}")
    if len(set(columns)) != len(columns):
        raise SNLHeaderProbeError(f"CSV header contains duplicate columns: {source.name}")
    return columns


def probe_snl_lfp_headers(
    root: str | Path,
    manifest: Mapping[str, Any],
) -> dict[str, Any]:
    """Verify the snapshot, then aggregate first-record schemas without data rows."""

    source_root = Path(root)
    verify_snapshot_manifest(source_root, manifest)
    identities = inventory_snl_lfp_pairs(source_root)

    counts: dict[tuple[str, tuple[str, ...]], int] = {}
    for identity in identities:
        columns = read_csv_header_only(source_root / identity.relative_path)
        key = (identity.file_kind, columns)
        counts[key] = counts.get(key, 0) + 1

    variants = [
        {
            "file_kind": file_kind,
            "columns": list(columns),
            "file_count": file_count,
        }
        for (file_kind, columns), file_count in sorted(counts.items())
    ]
    return {
        "schema_version": SNL_HEADER_PROBE_SCHEMA_VERSION,
        "snapshot_id": manifest["snapshot_id"],
        "campaign_id": manifest["campaign_id"],
        "source_family_id": manifest["source_family_id"],
        "physical_cell_count": len(
            {identity.physical_cell_id for identity in identities}
        ),
        "file_count": len(identities),
        "header_variants": variants,
        "assertions": {
            "snapshot_verified_before_header_probe": True,
            "only_first_csv_record_returned": True,
            "csv_data_row_parse_count": 0,
            "numeric_value_parse_count": 0,
            "individual_outcomes_materialized": False,
            "confirmation_eligible": False,
            "training_authorized": False,
        },
    }
