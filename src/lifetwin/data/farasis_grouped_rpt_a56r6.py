from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
import io
import math
import re
import statistics
from typing import Any
import zipfile

from lifetwin.data.farasis_rpt_observation_a56 import (
    FarasisA56ContractError,
    RPTObservation,
    _persistence_confirmed_variant,
    _sheet_rows,
    _shared_strings,
    _variant,
    _workbook_sheet_paths,
    inventory_members,
)


SOURCE_FAMILY_ID = "FARASIS_COMMERCIAL_NMC"
COORDINATE_HEADERS = {"rpt number", "rpt"}
CAPACITY_HEADERS = {"discharge_ah", "discharge_cap"}


def _normal(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value).strip().casefold())


def parse_grouped_rpt_workbook(
    payload: bytes,
) -> tuple[str, list[RPTObservation], list[RPTObservation], dict[str, int]]:
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as book:
            names = set(book.namelist())
            if any(
                "externallinks" in name.casefold() or "vbaproject" in name.casefold()
                for name in names
            ):
                raise FarasisA56ContractError("external links or VBA are forbidden")
            shared = _shared_strings(book)
            candidates: list[tuple[str, int, int, list[list[Any]]]] = []
            for _sheet_name, sheet_path in _workbook_sheet_paths(book):
                rows = _sheet_rows(book, sheet_path, shared)
                for row_index, row in enumerate(rows[:20]):
                    coordinate_columns = [
                        index
                        for index, value in enumerate(row)
                        if _normal(value) in COORDINATE_HEADERS
                    ]
                    capacity_columns = [
                        index
                        for index, value in enumerate(row)
                        if _normal(value) in CAPACITY_HEADERS
                    ]
                    if coordinate_columns or capacity_columns:
                        if len(coordinate_columns) != 1 or len(capacity_columns) != 1:
                            raise FarasisA56ContractError(
                                "grouped header requires one coordinate and capacity label"
                            )
                        candidates.append(
                            (
                                _normal(row[capacity_columns[0]]),
                                coordinate_columns[0],
                                capacity_columns[0],
                                rows[row_index + 1 :],
                            )
                        )
                        break
            if len(candidates) != 1:
                raise FarasisA56ContractError(
                    "workbook must contain exactly one grouped-RPT header pair"
                )
            capacity_label, coordinate_column, capacity_column, rows = candidates[0]
            raw_ordinals: list[int] = []
            grouped: dict[int, list[float]] = defaultdict(list)
            for row in rows:
                coordinate_value = (
                    row[coordinate_column] if coordinate_column < len(row) else None
                )
                capacity_value = row[capacity_column] if capacity_column < len(row) else None
                if coordinate_value is None and capacity_value is None:
                    continue
                if coordinate_value is None or capacity_value is None:
                    raise FarasisA56ContractError("one-sided blank grouped RPT pair")
                match = re.fullmatch(r"rpt\s*(\d+)", _normal(coordinate_value))
                if match is None:
                    raise FarasisA56ContractError("grouped RPT coordinate is malformed")
                if (
                    isinstance(capacity_value, bool)
                    or not isinstance(capacity_value, (int, float))
                    or not math.isfinite(float(capacity_value))
                    or float(capacity_value) <= 0
                ):
                    raise FarasisA56ContractError(
                        "grouped RPT capacity must be strictly positive and finite"
                    )
                ordinal = int(match.group(1))
                raw_ordinals.append(ordinal)
                grouped[ordinal].append(float(capacity_value))
    except zipfile.BadZipFile as error:
        raise FarasisA56ContractError("xlsx member is not a ZIP container") from error
    if not grouped:
        raise FarasisA56ContractError("grouped workbook has no valid RPT measurements")
    ordinals = sorted(grouped)
    primary = [
        RPTObservation(ordinal, statistics.median(grouped[ordinal]))
        for ordinal in ordinals
    ]
    mean = [
        RPTObservation(ordinal, statistics.fmean(grouped[ordinal]))
        for ordinal in ordinals
    ]
    qc = {
        "raw_row_count": len(raw_ordinals),
        "unique_RPT_count": len(ordinals),
        "duplicate_row_count": len(raw_ordinals) - len(ordinals),
        "raw_order_reversal_count": sum(
            right < left for left, right in zip(raw_ordinals, raw_ordinals[1:])
        ),
        "maximum_rows_per_RPT": max(len(values) for values in grouped.values()),
    }
    return capacity_label, primary, mean, qc


def _rename_terminal(value: dict[str, Any]) -> dict[str, Any]:
    result = dict(value)
    if result.get("terminal_reason") == "already_failed_at_or_before_RPT5":
        result["terminal_reason"] = "already_failed_at_or_before_fifth_unique_RPT"
    return result


def _aggregate_variant(ledgers: list[dict[str, Any]], name: str) -> dict[str, Any]:
    rows = [ledger["variants"][name] for ledger in ledgers]
    at_risk = [row for row in rows if row["at_risk"]]
    events = [row for row in at_risk if row["event_observed"]]
    censored = [row for row in at_risk if not row["event_observed"]]
    terminal = Counter(row["terminal_reason"] for row in rows)
    return {
        "total": len(rows),
        "reference_incomplete": terminal.get("reference_incomplete", 0),
        "already_failed_at_or_before_fifth_unique_RPT": terminal.get(
            "already_failed_at_or_before_fifth_unique_RPT", 0
        ),
        "no_post_landmark_followup": terminal.get("no_post_landmark_followup", 0),
        "at_risk": len(at_risk),
        "interval_event": len(events),
        "right_censored": len(censored),
    }


def qualify_grouped_archive(
    archive_path: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    with zipfile.ZipFile(archive_path) as archive:
        identities = inventory_members(archive)
        ledgers: list[dict[str, Any]] = []
        for identity in identities:
            schema, primary, mean, qc = parse_grouped_rpt_workbook(
                archive.read(identity.member_name)
            )
            variants = {
                f"median_first_crossing_{int(threshold * 100)}": _rename_terminal(
                    _variant(primary, threshold)
                )
                for threshold in (0.79, 0.80, 0.81)
            }
            variants["median_persistence_confirmed_80"] = _rename_terminal(
                _persistence_confirmed_variant(primary, 0.80)
            )
            variants["mean_first_crossing_80"] = _rename_terminal(
                _variant(mean, 0.80)
            )
            ledgers.append(
                {
                    "anonymous_cell_key": hashlib.sha256(
                        f"farasis-a56r6|{identity.cell_id}".encode()
                    ).hexdigest()[:20],
                    "source_family_id": SOURCE_FAMILY_ID,
                    "cell_type": identity.cell_type,
                    "protocol_stratum": identity.protocol_stratum,
                    "mission_profile_or_driving": identity.mission_profile_or_driving,
                    "capacity_schema_variant": schema,
                    "coordinate_QC": qc,
                    "first_RPT_ordinal": primary[0].coordinate,
                    "fifth_unique_RPT_ordinal": (
                        primary[4].coordinate if len(primary) >= 5 else None
                    ),
                    "last_RPT_ordinal": primary[-1].coordinate,
                    "variants": variants,
                }
            )
    variant_names = (
        "median_first_crossing_79",
        "median_first_crossing_80",
        "median_first_crossing_81",
        "median_persistence_confirmed_80",
        "mean_first_crossing_80",
    )
    flows = {name: _aggregate_variant(ledgers, name) for name in variant_names}
    for name, flow in flows.items():
        if flow["total"] != sum(
            flow[key]
            for key in (
                "reference_incomplete",
                "already_failed_at_or_before_fifth_unique_RPT",
                "no_post_landmark_followup",
                "at_risk",
            )
        ):
            raise FarasisA56ContractError(f"{name} ITT flow does not conserve")
        if flow["at_risk"] != flow["interval_event"] + flow["right_censored"]:
            raise FarasisA56ContractError(f"{name} risk-set flow does not conserve")
    primary_name = "median_first_crossing_80"
    primary_rows = [ledger["variants"][primary_name] for ledger in ledgers]
    events = [row for row in primary_rows if row["at_risk"] and row["event_observed"]]
    widths = [row["right_coordinate"] - row["left_coordinate"] for row in events]
    strata: dict[str, Counter[str]] = defaultdict(Counter)
    for ledger, endpoint in zip(ledgers, primary_rows):
        key = f"{ledger['cell_type']}|{ledger['protocol_stratum']}"
        strata[key]["total"] += 1
        strata[key][endpoint["terminal_reason"]] += 1
        if endpoint["at_risk"]:
            strata[key]["event" if endpoint["event_observed"] else "right_censored"] += 1
    primary_flow = flows[primary_name]
    aggregate = {
        "schema_version": "lifetwin.farasis_a56r6.grouped_rpt_qualification.aggregate.v1",
        "source_family_id": SOURCE_FAMILY_ID,
        "estimand": "source_specific_grouped_RPT_ordinal_after_fifth_unique_RPT_not_p100_not_physical_cycle",
        "primary_flow": primary_flow,
        "variant_flows": flows,
        "capacity_schema_variant_workbooks": dict(
            sorted(Counter(row["capacity_schema_variant"] for row in ledgers).items())
        ),
        "coordinate_QC": {
            "workbooks_with_repeated_RPT_rows": sum(
                row["coordinate_QC"]["duplicate_row_count"] > 0 for row in ledgers
            ),
            "workbooks_with_raw_order_reversal": sum(
                row["coordinate_QC"]["raw_order_reversal_count"] > 0
                for row in ledgers
            ),
            "maximum_rows_per_RPT": max(
                row["coordinate_QC"]["maximum_rows_per_RPT"] for row in ledgers
            ),
        },
        "primary_persistence_status": dict(
            sorted(
                Counter(
                    row["persistence_confirmation_status"] for row in events
                ).items()
            )
        ),
        "later_recovery_after_primary_crossing": sum(
            bool(row["later_recovery_observed"]) for row in events
        ),
        "event_interval_width_RPT_ordinal": {
            "minimum": min(widths) if widths else None,
            "median": statistics.median(widths) if widths else None,
            "maximum": max(widths) if widths else None,
        },
        "stratified_primary_flow": {
            key: dict(value) for key, value in sorted(strata.items())
        },
        "support_gate": {
            "minimum_at_risk": 25,
            "minimum_interval_events": 25,
            "passed": (
                primary_flow["at_risk"] >= 25
                and primary_flow["interval_event"] >= 25
            ),
        },
        "measurement_coordinate_gates": {
            "periodic_C_over_3_RPT_capacity_supported_by_official_supplement": True,
            "within_RPT_median_is_post_result_source_specific_reducer": True,
            "physical_cycle_or_EFC_mapping_established": False,
            "planned_vs_realized_RPT_schedule_established": False,
            "comparable_to_current_p100_sources": False,
        },
        "current_scientific_increments": {
            "support_family": 0,
            "analysis_eligible_comparable_family": 0,
            "model_ready_family": 0,
            "interval_holdout_family": 0,
        },
        "training_authorized": False,
        "Tongji_accessed": False,
    }
    return aggregate, ledgers


__all__ = ["parse_grouped_rpt_workbook", "qualify_grouped_archive"]
