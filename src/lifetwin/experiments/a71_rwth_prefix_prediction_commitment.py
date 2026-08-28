"""RWTH first-five capacity prefix extraction and sealed pair prediction."""

from __future__ import annotations

from dataclasses import dataclass
import csv
from datetime import datetime
import hashlib
import io
import itertools
import json
import math
from pathlib import Path
import re
from typing import Any
import zipfile

import numpy as np

from lifetwin.data import rwth_leaf_schema_a70 as a70
from lifetwin.experiments.a65_four_source_pairwise_ood_lodo import (
    COMMON_FEATURE_NAMES,
    common_first5_features,
)


RWTH_SOURCE = "RWTH_NMC"
CELL_PATTERN = re.compile(r"ep sanyo (?P<cell>\d{3})=")
TIMESTAMP_PATTERN = re.compile(r"=(?P<timestamp>\d{4}-\d{2}-\d{2} \d{6})=")
SESSION_TYPE_PATTERN = re.compile(r"=(?P<session_type>TBA_[^=]+)=")
ELIGIBLE_SESSION_TYPES = frozenset(
    {"TBA_BOL_P1", "TBA_BOL_P1v2", "TBA_BOL_P2", "TBA_CU", "TBA_CUv2"}
)
EXPECTED_CELL_TOKENS = tuple(f"{value:03d}" for value in range(2, 50))
REQUIRED_COLUMNS = frozenset({"Zeit", "Zyklus", "AhEla", "Strom"})
MIN_CAPACITY_AH = 0.5
MAX_CAPACITY_AH = 3.0
TWO_AMP_MIN = 1.8
TWO_AMP_MAX = 2.2
PRIMARY_MARGIN = 0.10
MIN_FAMILY_COVERAGE = 0.20


class A71ContractError(ValueError):
    """Raised when RWTH prefix or prediction bytes violate A71."""


@dataclass(frozen=True)
class SelectedSession:
    raw_cell_token: str
    anonymous_cell_key: str
    session_name: str
    leaf_name: str
    timestamp: str
    session_type: str
    header: str
    encoding: str


@dataclass(frozen=True)
class PrefixCell:
    anonymous_cell_key: str
    capacities_ah: tuple[float, ...]
    features: tuple[float, ...]
    session_types: tuple[str, ...]
    session_name_hashes: tuple[str, ...]


def anonymous_cell_key(cell_token: str) -> str:
    return hashlib.sha256(f"A71|{RWTH_SOURCE}|{cell_token}".encode("utf-8")).hexdigest()


def _parse_session_identity(name: str) -> tuple[str, str, str]:
    cell = CELL_PATTERN.search(name)
    timestamp = TIMESTAMP_PATTERN.search(name)
    session_type = SESSION_TYPE_PATTERN.search(name)
    if cell is None or timestamp is None or session_type is None:
        raise A71ContractError("RWTH session identity is not parseable")
    try:
        datetime.strptime(timestamp.group("timestamp"), "%Y-%m-%d %H%M%S")
    except ValueError as error:
        raise A71ContractError("RWTH session timestamp is invalid") from error
    return cell.group("cell"), timestamp.group("timestamp"), session_type.group(
        "session_type"
    )


def select_first_five_sessions(a70_result: dict[str, Any]) -> list[SelectedSession]:
    if a70_result.get("numeric_rows_read") is not False:
        raise A71ContractError("A70 parent does not preserve the numeric firewall")
    session_rows = a70_result.get("session_records")
    leaf_rows = a70_result.get("leaf_records")
    if not isinstance(session_rows, list) or not isinstance(leaf_rows, list):
        raise A71ContractError("A70 parent rows are malformed")
    leaf_by_session: dict[str, dict[str, Any]] = {}
    for row in leaf_rows:
        if not isinstance(row, dict):
            raise A71ContractError("A70 leaf row is malformed")
        session = row.get("session_member_name")
        if not isinstance(session, str) or not session or session in leaf_by_session:
            raise A71ContractError("A70 leaf/session relation is missing or duplicated")
        leaf_by_session[session] = row

    candidates: dict[str, list[SelectedSession]] = {}
    for row in session_rows:
        if not isinstance(row, dict) or row.get("status") != "completed_header_or_magic_only":
            continue
        name = row.get("session_member_name")
        if not isinstance(name, str) or not name:
            raise A71ContractError("A70 session name is missing")
        cell, timestamp, session_type = _parse_session_identity(name)
        if session_type not in ELIGIBLE_SESSION_TYPES:
            continue
        leaf = leaf_by_session.get(name)
        if leaf is None or leaf.get("leaf_suffix") != ".csv":
            raise A71ContractError("eligible RWTH session lacks exactly one CSV leaf")
        header = leaf.get("text_header")
        encoding = leaf.get("text_header_encoding")
        leaf_name = leaf.get("leaf_member_name")
        if not all(isinstance(value, str) and value for value in (header, encoding, leaf_name)):
            raise A71ContractError("eligible RWTH CSV header metadata is incomplete")
        fields = header.split(",")
        if len(fields) != len(set(fields)) or not REQUIRED_COLUMNS.issubset(fields):
            raise A71ContractError("eligible RWTH CSV required columns are missing or duplicated")
        candidates.setdefault(cell, []).append(
            SelectedSession(
                raw_cell_token=cell,
                anonymous_cell_key=anonymous_cell_key(cell),
                session_name=name,
                leaf_name=leaf_name,
                timestamp=timestamp,
                session_type=session_type,
                header=header,
                encoding=encoding,
            )
        )
    if tuple(sorted(candidates)) != EXPECTED_CELL_TOKENS:
        raise A71ContractError("RWTH identity set is not exactly the declared 48 cells 002..049")
    selected: list[SelectedSession] = []
    for cell in EXPECTED_CELL_TOKENS:
        ordered = sorted(candidates[cell], key=lambda item: (item.timestamp, item.session_name))
        if len(ordered) < 5:
            raise A71ContractError("RWTH cell has fewer than five eligible prefix sessions")
        if len({item.timestamp for item in ordered[:5]}) != 5:
            raise A71ContractError("RWTH selected prefix timestamps are not unique")
        selected.extend(ordered[:5])
    if len(selected) != 240 or len({row.session_name for row in selected}) != 240:
        raise A71ContractError("RWTH selected first-five session set is malformed")
    return selected


def selected_session_digest(selected: list[SelectedSession]) -> str:
    rows = [
        {
            "anonymous_cell_key": row.anonymous_cell_key,
            "session_name_sha256": hashlib.sha256(row.session_name.encode("utf-8")).hexdigest(),
            "leaf_name_sha256": hashlib.sha256(row.leaf_name.encode("utf-8")).hexdigest(),
            "timestamp": row.timestamp,
            "session_type": row.session_type,
            "header_sha256": hashlib.sha256(row.header.encode("utf-8")).hexdigest(),
        }
        for row in selected
    ]
    return hashlib.sha256(
        json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _finite(value: str, *, name: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as error:
        raise A71ContractError(f"{name} must be numeric") from error
    if not math.isfinite(result):
        raise A71ContractError(f"{name} must be finite")
    return result


def _capacity_from_csv(
    stream: Any,
    *,
    selected: SelectedSession,
) -> tuple[float, dict[str, Any]]:
    text = io.TextIOWrapper(stream, encoding=selected.encoding, newline="")
    try:
        reader = csv.DictReader(text)
        if tuple(reader.fieldnames or ()) != tuple(selected.header.split(",")):
            raise A71ContractError("RWTH CSV header differs from A70")
        row_count = 0
        capacities: list[float] = []
        two_amp_capacities: list[float] = []
        for row in reader:
            row_count += 1
            if None in row:
                raise A71ContractError("RWTH CSV row has extra columns")
            capacity = _finite(row.get("AhEla", ""), name="AhEla")
            current = _finite(row.get("Strom", ""), name="Strom")
            if capacity < 0.0:
                raise A71ContractError("RWTH AhEla must be nonnegative")
            capacities.append(capacity)
            if TWO_AMP_MIN <= abs(current) <= TWO_AMP_MAX:
                two_amp_capacities.append(capacity)
        if row_count == 0 or not capacities:
            raise A71ContractError("RWTH selected CSV contains no numeric rows")
        capacity_ah = max(capacities)
        if not MIN_CAPACITY_AH <= capacity_ah <= MAX_CAPACITY_AH:
            raise A71ContractError("RWTH selected capacity is outside the frozen physical range")
        if not two_amp_capacities:
            raise A71ContractError("RWTH selected capacity session has no 2 A corroborating row")
        return capacity_ah, {
            "numeric_row_count": row_count,
            "two_amp_row_count": len(two_amp_capacities),
            "maximum_two_amp_row_AhEla": max(two_amp_capacities),
            "capacity_rule": "maximum finite nonnegative AhEla with at least one abs(Strom) in [1.8,2.2] A",
        }
    finally:
        text.detach()


def extract_prefix_cells(
    outer_path: Path,
    *,
    nested_member_name: str,
    a70_result: dict[str, Any],
) -> tuple[list[PrefixCell], list[dict[str, Any]], dict[str, Any]]:
    selected = select_first_five_sessions(a70_result)
    selected_by_name = {row.session_name: row for row in selected}
    middle_view = a70._outer_nested_view(outer_path, nested_member_name=nested_member_name)
    capacities_by_cell: dict[str, list[float]] = {cell: [] for cell in EXPECTED_CELL_TOKENS}
    sessions_by_cell: dict[str, list[SelectedSession]] = {
        cell: [] for cell in EXPECTED_CELL_TOKENS
    }
    audit_rows: list[dict[str, Any]] = []
    opened_sessions: set[str] = set()
    try:
        with zipfile.ZipFile(middle_view) as middle:
            info_by_name = {info.filename.replace("\\", "/"): info for info in middle.infolist()}
            for name in sorted(selected_by_name):
                selected_row = selected_by_name[name]
                info = info_by_name.get(name)
                if info is None:
                    raise A71ContractError("selected session disappeared from raw archive")
                session_stream, access_mode = a70._session_stream(
                    outer_path,
                    middle_archive_offset=middle_view.offset,
                    middle=middle,
                    info=info,
                )
                try:
                    with zipfile.ZipFile(session_stream) as session:
                        infos = [item for item in session.infolist() if not item.is_dir()]
                        if len(infos) != 1:
                            raise A71ContractError("selected session must contain exactly one file")
                        leaf_info = infos[0]
                        if leaf_info.filename.replace("\\", "/") != selected_row.leaf_name:
                            raise A71ContractError("selected leaf identity drift")
                        with session.open(leaf_info, "r") as stream:
                            capacity, qc = _capacity_from_csv(stream, selected=selected_row)
                finally:
                    session_stream.close()
                opened_sessions.add(name)
                capacities_by_cell[selected_row.raw_cell_token].append(capacity)
                sessions_by_cell[selected_row.raw_cell_token].append(selected_row)
                audit_rows.append(
                    {
                        "anonymous_cell_key": selected_row.anonymous_cell_key,
                        "prefix_position": len(capacities_by_cell[selected_row.raw_cell_token]),
                        "session_name_sha256": hashlib.sha256(name.encode("utf-8")).hexdigest(),
                        "leaf_name_sha256": hashlib.sha256(
                            selected_row.leaf_name.encode("utf-8")
                        ).hexdigest(),
                        "timestamp": selected_row.timestamp,
                        "session_type": selected_row.session_type,
                        "access_mode": access_mode,
                        "capacity_Ah": capacity,
                        **qc,
                        "later_session_opened": False,
                        "endpoint_or_truth_accessed": False,
                    }
                )
    finally:
        middle_view.close()
    if opened_sessions != set(selected_by_name):
        raise A71ContractError("RWTH opened-session set differs from frozen selection")
    prefix_cells: list[PrefixCell] = []
    for cell in EXPECTED_CELL_TOKENS:
        values = tuple(capacities_by_cell[cell])
        sessions = sessions_by_cell[cell]
        if len(values) != 5 or len(sessions) != 5:
            raise A71ContractError("RWTH extracted prefix is not exactly five observations")
        prefix_cells.append(
            PrefixCell(
                anonymous_cell_key=anonymous_cell_key(cell),
                capacities_ah=values,
                features=common_first5_features(values),
                session_types=tuple(item.session_type for item in sessions),
                session_name_hashes=tuple(
                    hashlib.sha256(item.session_name.encode("utf-8")).hexdigest()
                    for item in sessions
                ),
            )
        )
    return prefix_cells, audit_rows, {
        "declared_cell_count": 48,
        "selected_session_count": 240,
        "opened_session_count": len(opened_sessions),
        "unselected_session_payloads_opened": False,
        "later_capacity_sessions_opened": False,
        "endpoint_or_truth_accessed": False,
        "selected_session_digest": selected_session_digest(selected),
    }


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    exp_value = math.exp(value)
    return exp_value / (1.0 + exp_value)


def create_prediction_commitment(
    prefix_cells: list[PrefixCell],
    *,
    model_commitment: dict[str, Any],
    random_forest_bundle: dict[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    ordered = sorted(prefix_cells, key=lambda row: row.anonymous_cell_key)
    if len(ordered) != 48 or len({row.anonymous_cell_key for row in ordered}) != 48:
        raise A71ContractError("RWTH prediction population is not 48 unique cells")
    matrix = np.asarray([row.features for row in ordered], dtype=float)
    if matrix.shape != (48, len(COMMON_FEATURE_NAMES)) or not np.isfinite(matrix).all():
        raise A71ContractError("RWTH prediction feature matrix is malformed")
    logistic = model_commitment["logistic_model"]
    mean = np.asarray(logistic["scaler_mean"], dtype=float)
    scale = np.asarray(logistic["scaler_scale"], dtype=float)
    coefficient = np.asarray(logistic["coefficient"], dtype=float)
    if (
        tuple(logistic["feature_names"]) != COMMON_FEATURE_NAMES
        or mean.shape != (9,)
        or scale.shape != (9,)
        or coefficient.shape != (9,)
        or np.any(scale <= 0.0)
        or not np.isfinite(np.concatenate((mean, scale, coefficient))).all()
    ):
        raise A71ContractError("A67 logistic model contract drift")
    standardized = (matrix - mean) / scale
    cell_scores = standardized @ coefficient
    rf = random_forest_bundle.get("model")
    if tuple(random_forest_bundle.get("feature_names", ())) != COMMON_FEATURE_NAMES:
        raise A71ContractError("A67 random-forest feature schema drift")
    direct_scale = float(model_commitment["direct_baseline"]["training_population_scale"])
    if not math.isfinite(direct_scale) or direct_scale <= 0.0:
        raise A71ContractError("A67 direct-baseline scale is invalid")
    cell_rows = []
    for index, row in enumerate(ordered):
        cell_rows.append(
            {
                "source_family_id": RWTH_SOURCE,
                "anonymous_cell_key": row.anonymous_cell_key,
                "capacity_prefix_Ah": list(row.capacities_ah),
                "feature_names": list(COMMON_FEATURE_NAMES),
                "features": list(row.features),
                "logistic_cell_score_later_is_higher": float(cell_scores[index]),
                "endpoint_or_truth_accessed": False,
            }
        )
    pair_rows: list[dict[str, Any]] = []
    accepted_count = 0
    for first_index, second_index in itertools.combinations(range(len(ordered)), 2):
        difference = standardized[first_index] - standardized[second_index]
        logistic_probability = _sigmoid(float(difference @ coefficient))
        rf_probability = float(rf.predict_proba(difference.reshape(1, -1))[0, 1])
        direct_probability = _sigmoid(
            float((matrix[first_index, 4] - matrix[second_index, 4]) / direct_scale)
        )
        values = np.asarray(
            [logistic_probability, rf_probability, direct_probability], dtype=float
        )
        if not np.isfinite(values).all() or np.any(values <= 0.0) or np.any(values >= 1.0):
            raise A71ContractError("RWTH committed probability is not finite interior")
        accepted = abs(logistic_probability - 0.5) >= PRIMARY_MARGIN
        accepted_count += int(accepted)
        pair_rows.append(
            {
                "source_family_id": RWTH_SOURCE,
                "first_cell": ordered[first_index].anonymous_cell_key,
                "second_cell": ordered[second_index].anonymous_cell_key,
                "primary_logistic_probability_first_later": logistic_probability,
                "random_forest_probability_first_later": rf_probability,
                "direct_pos5_probability_first_later": direct_probability,
                "accepted_primary_margin_0p10": accepted,
                "truth_label_accessed": False,
            }
        )
    coverage = accepted_count / len(pair_rows)
    family_decision = (
        "issue_selected_pairs" if coverage >= MIN_FAMILY_COVERAGE else "reject_entire_source_family"
    )
    identity_matrix = [
        {
            "source_family_id": RWTH_SOURCE,
            "anonymous_cell_key": row["anonymous_cell_key"],
            "features": row["features"],
        }
        for row in cell_rows
    ]
    digest = hashlib.sha256(
        json.dumps(identity_matrix, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    summary = {
        "target_source_family_id": RWTH_SOURCE,
        "target_cell_count": 48,
        "all_unordered_pair_count": len(pair_rows),
        "accepted_pair_count": accepted_count,
        "prefix_only_pair_coverage": coverage,
        "minimum_pair_margin": PRIMARY_MARGIN,
        "minimum_family_coverage_to_issue": MIN_FAMILY_COVERAGE,
        "source_family_decision": family_decision,
        "feature_matrix_sha256": digest,
        "A67_model_digest": logistic["model_digest"],
        "prediction_commitment_created": True,
        "truth_or_endpoint_accessed": False,
    }
    return summary, cell_rows, pair_rows


__all__ = [
    "A71ContractError",
    "ELIGIBLE_SESSION_TYPES",
    "EXPECTED_CELL_TOKENS",
    "PrefixCell",
    "anonymous_cell_key",
    "create_prediction_commitment",
    "extract_prefix_cells",
    "select_first_five_sessions",
    "selected_session_digest",
]
