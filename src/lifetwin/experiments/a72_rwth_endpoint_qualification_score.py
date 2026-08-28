"""RWTH post-commitment endpoint construction and one-shot holdout score."""

from __future__ import annotations

from collections import Counter
import csv
import hashlib
import io
import math
from pathlib import Path
from typing import Any
import zipfile

from lifetwin.data import rwth_leaf_schema_a70 as a70
from lifetwin.experiments import a71_rwth_prefix_prediction_commitment as a71
from lifetwin.experiments import a71r3_rwth_prefix_prediction_commitment as a71r3


RUN_ID = "A72_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_A1_20260828"
RUN_BASENAME = "a72_rwth_endpoint_qualification_and_holdout_score_a1"
PROTOCOL_ID = (
    "LIFETWIN_Q1_V2_1_A72_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_20260828"
)
ALLOWED_SESSION_TYPES = frozenset({"TBA_CU", "TBA_CUv2"})
REQUIRED_COLUMNS = frozenset({"Zeit", "Zyklus", "AhEla", "AhStep", "Strom"})
UNITS = {"Zeit": "", "Zyklus": "", "AhEla": "AhDch", "Strom": "A"}


def _finite(value: str, *, name: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as error:
        raise a71.A71ContractError(f"{name} must be numeric") from error
    if not math.isfinite(result):
        raise a71.A71ContractError(f"{name} must be finite")
    return result


def _capacity_from_csv(stream: Any, *, selected: Any) -> tuple[float, dict[str, Any]]:
    text = io.TextIOWrapper(stream, encoding=selected.encoding, newline="")
    try:
        reader = csv.DictReader(text)
        fields = tuple(reader.fieldnames or ())
        if fields != tuple(selected.header.split(",")) or not REQUIRED_COLUMNS.issubset(
            fields
        ):
            raise a71.A71ContractError(
                "RWTH CSV header differs from frozen endpoint contract"
            )
        units = next(reader, None)
        if units is None or any(
            units.get(key) != value for key, value in UNITS.items()
        ):
            raise a71.A71ContractError("RWTH CSV units row is missing or malformed")
        row_count = 0
        capacities: list[float] = []
        for row in reader:
            row_count += 1
            if None in row:
                raise a71.A71ContractError("RWTH CSV row has extra columns")
            if not row.get("Zeit") or not row.get("Zyklus"):
                raise a71.A71ContractError(
                    "RWTH numeric row has missing coordinate fields"
                )
            _finite(row["Zyklus"], name="Zyklus")
            ah_step = _finite(row.get("AhStep", ""), name="AhStep")
            current = _finite(row.get("Strom", ""), name="Strom")
            if ah_step < 0.0:
                raise a71.A71ContractError("RWTH AhStep must be nonnegative")
            if 1.8 <= abs(current) <= 2.2:
                capacities.append(ah_step)
        if row_count == 0 or not capacities:
            raise a71.A71ContractError(
                "RWTH session has no numeric 2-A discharge-step observations"
            )
        capacity = max(capacities)
        if not 0.5 <= capacity <= 3.0:
            raise a71.A71ContractError(
                "RWTH 2-A AhStep capacity is outside the frozen physical range"
            )
        return capacity, {
            "numeric_row_count": row_count,
            "two_amp_row_count": len(capacities),
            "capacity_field": "AhStep",
        }
    finally:
        text.detach()


def _all_candidates(a70_result: dict[str, Any]) -> dict[str, list[Any]]:
    records = a70_result.get("session_records")
    leaves = a70_result.get("leaf_records")
    if not isinstance(records, list) or not isinstance(leaves, list):
        raise a71.A71ContractError("A70 rows are malformed")
    leaf_by_session = {
        row.get("session_member_name"): row for row in leaves if isinstance(row, dict)
    }
    candidates: dict[str, list[Any]] = {}
    filtered = []
    for row in records:
        if (
            not isinstance(row, dict)
            or row.get("status") != "completed_header_or_magic_only"
        ):
            continue
        name = row.get("session_member_name")
        if not isinstance(name, str) or not any(
            f"={typ}=" in name for typ in ALLOWED_SESSION_TYPES
        ):
            continue
        filtered.append(row)
    first_five = a71r3.select_first_five_sessions(a70_result)
    selected_names = {row.session_name for row in first_five}
    for row in filtered:
        name = row["session_member_name"]
        cell, timestamp, session_type = a71._parse_session_identity(name)
        leaf = leaf_by_session.get(name)
        if not isinstance(leaf, dict) or leaf.get("leaf_suffix") != ".csv":
            raise a71.A71ContractError("RWTH endpoint session lacks CSV leaf")
        header = leaf.get("text_header")
        encoding = leaf.get("text_header_encoding")
        leaf_name = leaf.get("leaf_member_name")
        if not all(
            isinstance(value, str) and value for value in (header, encoding, leaf_name)
        ):
            raise a71.A71ContractError("RWTH endpoint leaf metadata is incomplete")
        # Use the same anonymous identity function as the committed prefix.
        item = a71.SelectedSession(
            cell,
            a71.anonymous_cell_key(cell),
            name,
            leaf_name,
            timestamp,
            session_type,
            header,
            encoding,
        )
        candidates.setdefault(cell, []).append(item)
    for cell in a71.EXPECTED_CELL_TOKENS:
        if cell not in candidates:
            raise a71.A71ContractError("RWTH endpoint identity set is incomplete")
        candidates[cell].sort(key=lambda item: (item.timestamp, item.session_name))
        if len(candidates[cell]) < 5 or {
            item.session_name for item in candidates[cell][:5]
        } != selected_names.intersection(
            {item.session_name for item in candidates[cell]}
        ):
            raise a71.A71ContractError("RWTH endpoint prefix selection drift")
    return candidates


def build_endpoint_ledger(
    outer_path: Path,
    *,
    nested_member_name: str,
    a70_result: dict[str, Any],
    prefix_access_rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    candidates = _all_candidates(a70_result)
    prefix_by_key: dict[str, list[float]] = {}
    for row in prefix_access_rows:
        key = row.get("anonymous_cell_key")
        pos = row.get("prefix_position")
        cap = row.get("capacity_Ah")
        if (
            not isinstance(key, str)
            or not isinstance(pos, int)
            or not isinstance(cap, (int, float))
        ):
            raise a71.A71ContractError("A71 prefix access row is malformed")
        prefix_by_key.setdefault(key, []).append(float(cap))
    if len(prefix_by_key) != 48 or any(
        len(values) != 5 for values in prefix_by_key.values()
    ):
        raise a71.A71ContractError(
            "A71 prefix rows do not cover exactly five observations per cell"
        )
    middle_view = a70._outer_nested_view(
        outer_path, nested_member_name=nested_member_name
    )
    endpoint_rows: list[dict[str, Any]] = []
    access_rows: list[dict[str, Any]] = []
    invalid_session_count = 0
    try:
        with zipfile.ZipFile(middle_view) as middle:
            info_by_name = {
                info.filename.replace("\\", "/"): info for info in middle.infolist()
            }
            for cell in a71.EXPECTED_CELL_TOKENS:
                ordered = candidates[cell]
                key = a71.anonymous_cell_key(cell)
                values = list(prefix_by_key[key])
                invalid_later = []
                for coordinate, selected in enumerate(ordered[5:], start=6):
                    info = info_by_name.get(selected.session_name)
                    if info is None:
                        raise a71.A71ContractError("RWTH endpoint session disappeared")
                    session_stream, access_mode = a70._session_stream(
                        outer_path,
                        middle_archive_offset=middle_view.offset,
                        middle=middle,
                        info=info,
                    )
                    try:
                        try:
                            with zipfile.ZipFile(session_stream) as session:
                                infos = [
                                    item
                                    for item in session.infolist()
                                    if not item.is_dir()
                                ]
                                if len(infos) != 1:
                                    raise a71.A71ContractError(
                                        "endpoint session must contain one CSV"
                                    )
                                leaf_info = infos[0]
                                if (
                                    leaf_info.filename.replace("\\", "/")
                                    != selected.leaf_name
                                ):
                                    raise a71.A71ContractError(
                                        "RWTH endpoint leaf identity drift"
                                    )
                                with session.open(leaf_info, "r") as stream:
                                    capacity, qc = _capacity_from_csv(
                                        stream, selected=selected
                                    )
                            values.append(capacity)
                            access_rows.append(
                                {
                                    "anonymous_cell_key": key,
                                    "session_position": coordinate,
                                    "session_name_sha256": hashlib.sha256(
                                        selected.session_name.encode()
                                    ).hexdigest(),
                                    "leaf_name_sha256": hashlib.sha256(
                                        selected.leaf_name.encode()
                                    ).hexdigest(),
                                    "session_type": selected.session_type,
                                    "access_mode": access_mode,
                                    "endpoint_or_truth_accessed": True,
                                    **qc,
                                }
                            )
                        except a71.A71ContractError as error:
                            invalid_later.append(
                                {
                                    "session_position": coordinate,
                                    "session_name_sha256": hashlib.sha256(
                                        selected.session_name.encode()
                                    ).hexdigest(),
                                    "reason": str(error),
                                }
                            )
                            invalid_session_count += 1
                    finally:
                        session_stream.close()
                reference = float(__import__("numpy").median(values[:5]))
                threshold = 0.80 * reference
                base = {
                    "source_family_id": "RWTH_NMC",
                    "anonymous_cell_key": key,
                    "reference_capacity_Ah": reference,
                    "threshold_capacity_Ah": threshold,
                    "valid_observation_count": len(values),
                    "invalid_later_session_count": len(invalid_later),
                    "invalid_later_reasons": invalid_later,
                    "physical_cycle_coordinate_established": False,
                    "truth_accessed": True,
                }
                if any(value <= threshold for value in values[:5]):
                    endpoint_rows.append(
                        {
                            **base,
                            "status": "already_failed_before_entry",
                            "at_risk": False,
                            "event_observed": False,
                        }
                    )
                else:
                    crossing = next(
                        (
                            index
                            for index, value in enumerate(values[5:], start=6)
                            if value <= threshold
                        ),
                        None,
                    )
                    if crossing is not None:
                        endpoint_rows.append(
                            {
                                **base,
                                "status": "interval_event",
                                "at_risk": True,
                                "event_observed": True,
                                "L": crossing - 1,
                                "R": crossing,
                            }
                        )
                    elif len(values) == 5:
                        endpoint_rows.append(
                            {
                                **base,
                                "status": "no_post_entry_followup",
                                "at_risk": True,
                                "event_observed": False,
                            }
                        )
                    else:
                        endpoint_rows.append(
                            {
                                **base,
                                "status": "right_censored",
                                "at_risk": True,
                                "event_observed": False,
                                "C": len(values),
                            }
                        )
    finally:
        middle_view.close()
    counts = Counter(row["status"] for row in endpoint_rows)
    return (
        endpoint_rows,
        access_rows,
        {
            "total_cells": len(endpoint_rows),
            "status_counts": dict(sorted(counts.items())),
            "invalid_later_session_count": invalid_session_count,
            "valid_endpoint_rows": len(endpoint_rows),
            "coordinate": "valid CU/CUv2 2-A capacity-check ordinal",
            "physical_cycle_coordinate_established": False,
        },
    )


def _pair_label(first: dict[str, Any], second: dict[str, Any]) -> int | None:
    if first["status"] == "interval_event" and second["status"] == "interval_event":
        if first["R"] <= second["L"]:
            return 0
        if second["R"] <= first["L"]:
            return 1
    if (
        first["status"] == "interval_event"
        and second["status"] == "right_censored"
        and first["R"] <= second["C"]
    ):
        return 0
    if (
        first["status"] == "right_censored"
        and second["status"] == "interval_event"
        and second["R"] <= first["C"]
    ):
        return 1
    return None


def _auc(scores: list[float], labels: list[int]) -> float | None:
    positives = sum(labels)
    negatives = len(labels) - positives
    if not positives or not negatives:
        return None
    order = sorted(range(len(scores)), key=lambda i: scores[i])
    rank_sum = 0.0
    index = 0
    while index < len(order):
        end = index + 1
        while end < len(order) and scores[order[end]] == scores[order[index]]:
            end += 1
        rank = (index + 1 + end) / 2.0
        rank_sum += rank * sum(labels[order[j]] for j in range(index, end))
        index = end
    return (rank_sum - positives * (positives + 1) / 2.0) / (positives * negatives)


def score_committed_pairs(
    pair_rows: list[dict[str, Any]], endpoint_rows: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    endpoint_by_key = {row["anonymous_cell_key"]: row for row in endpoint_rows}
    scored = []
    for row in pair_rows:
        if row.get("accepted_primary_margin_0p10") is not True:
            continue
        first = endpoint_by_key.get(row.get("first_cell"))
        second = endpoint_by_key.get(row.get("second_cell"))
        if first is None or second is None:
            raise a71.A71ContractError("pair has orphan endpoint")
        label = _pair_label(first, second)
        item = {
            "first_cell": row["first_cell"],
            "second_cell": row["second_cell"],
            "truth_label_first_cell_later": label,
            "truth_identifiable": label is not None,
            "primary_probability": row["primary_logistic_probability_first_later"],
            "random_forest_probability": row["random_forest_probability_first_later"],
            "direct_pos5_probability": row["direct_pos5_probability_first_later"],
        }
        scored.append(item)
    identifiable = [row for row in scored if row["truth_identifiable"]]
    labels = [int(row["truth_label_first_cell_later"]) for row in identifiable]
    metrics = {}
    for name, field in (
        ("primary", "primary_probability"),
        ("random_forest", "random_forest_probability"),
        ("direct_pos5", "direct_pos5_probability"),
    ):
        values = [float(row[field]) for row in identifiable]
        accuracy = (
            sum((value >= 0.5) == bool(label) for value, label in zip(values, labels))
            / len(labels)
            if labels
            else None
        )
        metrics[name] = {
            "accuracy": accuracy,
            "auc": _auc(values, labels),
            "n": len(values),
        }
    return scored, {
        "accepted_pair_count": len(scored),
        "identifiable_pair_count": len(identifiable),
        "unidentifiable_pair_count": len(scored) - len(identifiable),
        "metrics": metrics,
    }


__all__ = [
    "A72ContractError",
    "RUN_ID",
    "RUN_BASENAME",
    "PROTOCOL_ID",
    "build_endpoint_ledger",
    "score_committed_pairs",
]
A72ContractError = a71.A71ContractError
