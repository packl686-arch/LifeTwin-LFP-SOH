from __future__ import annotations

from dataclasses import dataclass
import hashlib
import math
from pathlib import Path
import statistics
from typing import Any
import zipfile

import numpy as np

from lifetwin.data.farasis_grouped_rpt_a56r6 import parse_grouped_rpt_workbook
from lifetwin.data.farasis_rpt_observation_a56 import (
    RPTObservation,
    _variant,
    inventory_members,
)


SOURCE_FAMILY_ID = "FARASIS_COMMERCIAL_NMC"
FEATURE_NAMES = (
    "rpt_capacity_norm_pos_01",
    "rpt_capacity_norm_pos_02",
    "rpt_capacity_norm_pos_03",
    "rpt_capacity_norm_pos_04",
    "rpt_capacity_norm_pos_05",
    "rpt_capacity_delta_pos_01_to_05",
    "rpt_capacity_slope_pos_01_to_05",
    "rpt_capacity_iqr_pos_01_to_05",
    "rpt_capacity_valid_count_pos_01_to_05",
)


class A58ContractError(ValueError):
    pass


@dataclass(frozen=True)
class FarasisRPTModelRow:
    source_family_id: str
    anonymous_cell_key: str
    features: tuple[float, ...]
    left: float | None
    right: float | None
    censor: float | None
    event_observed: bool
    landmark_ordinal: int
    cell_type: str
    protocol_stratum: str


def _anonymous_key(cell_id: str) -> str:
    return hashlib.sha256(f"farasis-a58|{cell_id}".encode("utf-8")).hexdigest()[:20]


def _feature_vector(observations: list[RPTObservation]) -> tuple[float, ...]:
    if len(observations) < 5:
        raise A58ContractError("at least five canonical RPT observations are required")
    first = np.asarray([row.capacity_ah for row in observations[:5]], dtype=float)
    if not np.isfinite(first).all() or np.any(first <= 0.0):
        raise A58ContractError("first five RPT capacities must be finite and positive")
    reference = float(statistics.median(first.tolist()))
    normalized = first / reference
    slope = float(np.polyfit(np.arange(1.0, 6.0), normalized, 1)[0])
    q1, q3 = np.percentile(normalized, [25.0, 75.0], method="linear")
    values = tuple(
        float(value)
        for value in (*normalized, normalized[-1] - normalized[0], slope, q3 - q1, 5.0)
    )
    if len(values) != len(FEATURE_NAMES) or not np.isfinite(values).all():
        raise A58ContractError("feature vector is not finite or has the wrong dimension")
    return values


def _relative_endpoint(
    observations: list[RPTObservation], endpoint: dict[str, Any]
) -> tuple[int, float | None, float | None, float | None, bool]:
    landmark = observations[4].coordinate
    if not endpoint.get("at_risk"):
        raise A58ContractError("model rows require at-risk endpoint records")
    event = endpoint.get("event_observed")
    if not isinstance(event, bool):
        raise A58ContractError("event_observed must be a JSON boolean")
    if event:
        left_abs = endpoint.get("left_coordinate")
        right_abs = endpoint.get("right_coordinate")
        if not isinstance(left_abs, int) or not isinstance(right_abs, int):
            raise A58ContractError("interval endpoint coordinates must be integers")
        left = float(left_abs - landmark)
        right = float(right_abs - landmark)
        if left < 0.0 or right <= left:
            raise A58ContractError("relative interval bounds are not ordered")
        return landmark, left, right, None, True
    censor_abs = endpoint.get("censor_coordinate")
    if not isinstance(censor_abs, int):
        raise A58ContractError("right-censor coordinate must be an integer")
    censor = float(censor_abs - landmark)
    if censor <= 0.0:
        raise A58ContractError("right-censor bound must be after the landmark")
    return landmark, None, None, censor, False


def _row_from_observations(
    *,
    cell_id: str,
    cell_type: str,
    protocol_stratum: str,
    observations: list[RPTObservation],
    threshold: float = 0.80,
) -> FarasisRPTModelRow | None:
    if not math.isfinite(threshold) or not 0.0 < threshold < 1.0:
        raise A58ContractError("threshold must be finite and in (0,1)")
    if len(observations) < 5:
        raise A58ContractError("reference window is incomplete")
    features = _feature_vector(observations)
    endpoint = _variant(observations, threshold)
    if endpoint.get("terminal_reason") != "at_risk":
        return None
    landmark, left, right, censor, event = _relative_endpoint(observations, endpoint)
    return FarasisRPTModelRow(
        source_family_id=SOURCE_FAMILY_ID,
        anonymous_cell_key=_anonymous_key(cell_id),
        features=features,
        left=left,
        right=right,
        censor=censor,
        event_observed=event,
        landmark_ordinal=landmark,
        cell_type=cell_type,
        protocol_stratum=protocol_stratum,
    )


def load_farasis_rpt_model_rows(
    archive_path: str | Path,
    *,
    threshold: float = 0.80,
) -> tuple[list[FarasisRPTModelRow], dict[str, int]]:
    """Build strict source-within rows from grouped RPT values only.

    This function intentionally returns no raw member name or capacity value.  It
    reuses the A56R6 grouped reducer and its first-five-reference endpoint rule.
    """

    rows: list[FarasisRPTModelRow] = []
    terminal: dict[str, int] = {}
    with zipfile.ZipFile(archive_path) as archive:
        for identity in inventory_members(archive):
            _schema, primary, _mean, _qc = parse_grouped_rpt_workbook(
                archive.read(identity.member_name)
            )
            endpoint = _variant(primary, threshold)
            reason = str(endpoint.get("terminal_reason"))
            terminal[reason] = terminal.get(reason, 0) + 1
            candidate = _row_from_observations(
                cell_id=identity.cell_id,
                cell_type=identity.cell_type,
                protocol_stratum=identity.protocol_stratum,
                observations=primary,
                threshold=threshold,
            )
            if candidate is not None:
                rows.append(candidate)
    if len({row.anonymous_cell_key for row in rows}) != len(rows):
        raise A58ContractError("duplicate anonymous cell identity")
    if not rows:
        raise A58ContractError("no at-risk source-specific rows were produced")
    return rows, terminal


def canonical_feature_record(row: FarasisRPTModelRow) -> dict[str, object]:
    values = dict(zip(FEATURE_NAMES, row.features, strict=True))
    record = {
        "source_family_id": row.source_family_id,
        "anonymous_cell_key": row.anonymous_cell_key,
        "feature_names": list(FEATURE_NAMES),
        "features": values,
    }
    record["matrix_digest"] = hashlib.sha256(
        (str(record).replace("'", '"')).encode("utf-8")
    ).hexdigest()
    return record


__all__ = [
    "A58ContractError",
    "FEATURE_NAMES",
    "FarasisRPTModelRow",
    "canonical_feature_record",
    "load_farasis_rpt_model_rows",
]
