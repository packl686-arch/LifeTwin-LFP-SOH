from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import Any

from lifetwin.data.snapshot_manifest import build_snapshot_manifest


SNL_CAMPAIGN_ID = "SNL_PREGER_MULTI_CHEM_2020"
SNL_SOURCE_FAMILY_ID = "SNL_COMMERCIAL_18650"
SNL_LOCAL_SNAPSHOT_ID = "SNL_PREGER_LFP_LOCAL_30PAIRS_60CSV_20260823"
SNL_SOURCE_URI = "https://www.batteryarchive.org/snl_study.html"
SNL_LICENSE_ID = "BATTERYARCHIVE_ATTRIBUTION_POLICY_NO_STANDARD_LICENSE"
SNL_EXPECTED_PAIR_COUNT = 30

_FILENAME_PATTERN = re.compile(
    r"^(?P<physical_cell_id>SNL_18650_LFP_.+_[a-z])_"
    r"(?P<file_kind>cycle_data|timeseries)\.csv$"
)


class SNLLocalSnapshotError(ValueError):
    """Raised when the local SNL LFP representation is ambiguous or incomplete."""


@dataclass(frozen=True)
class SNLFileIdentity:
    relative_path: str
    physical_cell_id: str
    file_kind: str


def parse_snl_lfp_filename(filename: str) -> SNLFileIdentity:
    """Parse identity from an SNL LFP filename without opening the CSV."""

    match = _FILENAME_PATTERN.fullmatch(filename)
    if match is None:
        raise SNLLocalSnapshotError(f"Unexpected SNL LFP filename: {filename}")
    return SNLFileIdentity(
        relative_path=filename,
        physical_cell_id=match.group("physical_cell_id"),
        file_kind=match.group("file_kind"),
    )


def inventory_snl_lfp_pairs(
    root: str | Path,
    *,
    expected_pair_count: int = SNL_EXPECTED_PAIR_COUNT,
) -> tuple[SNLFileIdentity, ...]:
    """Return a fail-closed filename-only inventory of exact two-file cell pairs."""

    source_root = Path(root)
    if not source_root.is_dir():
        raise SNLLocalSnapshotError(f"SNL local root is missing: {source_root}")
    if expected_pair_count <= 0:
        raise SNLLocalSnapshotError("expected_pair_count must be positive")

    identities: list[SNLFileIdentity] = []
    for path in sorted(source_root.iterdir(), key=lambda item: item.name):
        if path.is_symlink() or not path.is_file():
            raise SNLLocalSnapshotError(
                f"SNL local root must contain regular files only: {path.name}"
            )
        identities.append(parse_snl_lfp_filename(path.name))

    by_cell: dict[str, set[str]] = {}
    for identity in identities:
        kinds = by_cell.setdefault(identity.physical_cell_id, set())
        if identity.file_kind in kinds:
            raise SNLLocalSnapshotError(
                f"Duplicate {identity.file_kind} file for {identity.physical_cell_id}"
            )
        kinds.add(identity.file_kind)

    expected_kinds = {"cycle_data", "timeseries"}
    incomplete = {
        cell_id: sorted(expected_kinds - kinds)
        for cell_id, kinds in by_cell.items()
        if kinds != expected_kinds
    }
    if incomplete:
        raise SNLLocalSnapshotError(f"Incomplete SNL file pairs: {incomplete}")
    if len(by_cell) != expected_pair_count:
        raise SNLLocalSnapshotError(
            "SNL physical-cell pair count changed: "
            f"expected {expected_pair_count}, observed {len(by_cell)}"
        )
    if len(identities) != expected_pair_count * 2:
        raise SNLLocalSnapshotError("SNL file count does not equal two per cell")
    return tuple(identities)


def build_snl_lfp_local_snapshot_manifest(root: str | Path) -> dict[str, Any]:
    """Hash the exact local 30-pair representation without parsing CSV content."""

    identities = inventory_snl_lfp_pairs(root)
    roles = {
        identity.relative_path: (
            "raw_cycle_summary_candidate"
            if identity.file_kind == "cycle_data"
            else "raw_timeseries_ancillary"
        )
        for identity in identities
    }
    return build_snapshot_manifest(
        root,
        campaign_id=SNL_CAMPAIGN_ID,
        source_family_id=SNL_SOURCE_FAMILY_ID,
        snapshot_id=SNL_LOCAL_SNAPSHOT_ID,
        source_uri=SNL_SOURCE_URI,
        license_id=SNL_LICENSE_ID,
        expected_files=roles,
        require_exact_inventory=True,
    )
