from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable

import pandas as pd

from lifetwin.data.early_cycle_contract import (
    CELL_KEY_COLUMNS,
    MAIN_LANDMARK_CYCLES,
    EarlyCycleContractError,
    validate_early_cycle_rows,
)
from lifetwin.data.integrity import canonical_frame_sha256


@runtime_checkable
class DirectPrefixReader(Protocol):
    """Adapter boundary for a source that can enforce a read cap at I/O time."""

    reader_id: str
    snapshot_id: str
    direct_read_capable: bool

    def read_prefix(self, landmark_cycle: int) -> pd.DataFrame:
        """Read only coordinates ``1..landmark_cycle`` from the frozen snapshot."""


@dataclass(frozen=True)
class PrefixReadReceipt:
    reader_id: str
    snapshot_id: str
    landmark_cycle: int
    direct_read_cap_declared: bool
    row_count: int
    physical_cell_count: int
    max_cycle_index: int
    complete_grid: bool
    content_sha256: str


def read_prefix_with_receipt(
    reader: DirectPrefixReader,
    *,
    landmark_cycle: int,
    require_complete_grid: bool = True,
) -> tuple[pd.DataFrame, PrefixReadReceipt]:
    """Call a direct-prefix adapter once and fail closed on its returned boundary.

    The receipt proves what was returned to this common layer, not which storage
    blocks an opaque backend internally scanned. Each concrete adapter must therefore
    retain its own query/reader audit alongside this receipt.
    """

    if landmark_cycle not in MAIN_LANDMARK_CYCLES:
        raise EarlyCycleContractError(
            f"landmark_cycle must be one of {MAIN_LANDMARK_CYCLES}"
        )
    if not isinstance(reader, DirectPrefixReader):
        raise EarlyCycleContractError("reader does not implement DirectPrefixReader")
    if reader.direct_read_capable is not True:
        raise EarlyCycleContractError(
            "Reader must explicitly declare an I/O-time direct prefix cap"
        )
    if not str(reader.reader_id).strip() or not str(reader.snapshot_id).strip():
        raise EarlyCycleContractError("reader_id and snapshot_id must be explicit")

    frame = reader.read_prefix(landmark_cycle)
    if not isinstance(frame, pd.DataFrame):
        raise EarlyCycleContractError("read_prefix must return a pandas DataFrame")
    validate_early_cycle_rows(frame)
    cycle_index = pd.to_numeric(frame["cycle_index"])
    if (cycle_index > landmark_cycle).any():
        raise EarlyCycleContractError(
            "Direct prefix reader returned a future cycle beyond the requested cap"
        )
    snapshots = set(frame["snapshot_id"].astype(str))
    if snapshots != {str(reader.snapshot_id)}:
        raise EarlyCycleContractError(
            "Returned snapshot_id does not exactly match the reader declaration"
        )

    expected = tuple(range(1, landmark_cycle + 1))
    grids = frame.groupby(list(CELL_KEY_COLUMNS), sort=False)["cycle_index"].agg(
        lambda values: tuple(sorted(int(value) for value in values))
    )
    complete_grid = bool(grids.map(lambda grid: grid == expected).all())
    if require_complete_grid and not complete_grid:
        raise EarlyCycleContractError(
            "Released prefix must contain the exact 1..p grid for every cell"
        )

    hash_columns = sorted(str(column) for column in frame.columns)
    content_hash = canonical_frame_sha256(
        frame,
        columns=hash_columns,
        sort_by=[*CELL_KEY_COLUMNS, "cycle_index"],
    )
    receipt = PrefixReadReceipt(
        reader_id=str(reader.reader_id),
        snapshot_id=str(reader.snapshot_id),
        landmark_cycle=landmark_cycle,
        direct_read_cap_declared=True,
        row_count=int(len(frame)),
        physical_cell_count=int(grids.size),
        max_cycle_index=int(cycle_index.max()),
        complete_grid=complete_grid,
        content_sha256=content_hash,
    )
    return frame.copy(), receipt
