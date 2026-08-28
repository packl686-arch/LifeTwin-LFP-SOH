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


def parse_long_rpt_workbook(payload: bytes) -> tuple[str, list[RPTObservation]]:
    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as book:
            names = set(book.namelist())
            if any(
                "externallinks" in name.casefold() or "vbaproject" in name.casefold()
                for name in names
            ):
                raise FarasisA56ContractError("external links or VBA are forbidden")
            shared = _shared_strings(book)
            candidates: list[tuple[str, str, int, int, list[list[Any]]]] = []
            for sheet_name, sheet_path in _workbook_sheet_paths(book):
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
                                "header row must contain one coordinate and capacity label"
                            )
                        candidates.append(
                            (
                                sheet_name,
                                _normal(row[capacity_columns[0]]),
                                coordinate_columns[0],
                                capacity_columns[0],
                                rows[row_index + 1 :],
                            )
                        )
                        break
            if len(candidates) != 1:
                raise FarasisA56ContractError(
                    "workbook must contain exactly one eligible long-schema header pair"
                )
            sheet_name, capacity_label, coordinate_column, capacity_column, rows = (
                candidates[0]
            )
            observations: list[RPTObservation] = []
            for row in rows:
                coordinate_value = (
                    row[coordinate_column] if coordinate_column < len(row) else None
                )
                capacity_value = row[capacity_column] if capacity_column < len(row) else None
                if coordinate_value is None and capacity_value is None:
                    continue
                if coordinate_value is None or capacity_value is None:
                    raise FarasisA56ContractError("one-sided blank long RPT pair")
                match = re.fullmatch(r"rpt\s*(\d+)", _normal(coordinate_value))
                if match is None:
                    raise FarasisA56ContractError("long RPT coordinate is malformed")
                if (
                    isinstance(capacity_value, bool)
                    or not isinstance(capacity_value, (int, float))
                    or not math.isfinite(float(capacity_value))
                    or float(capacity_value) <= 0
                ):
                    raise FarasisA56ContractError(
                        "long RPT capacity must be strictly positive and finite"
                    )
                observations.append(
                    RPTObservation(int(match.group(1)), float(capacity_value))
                )
    except zipfile.BadZipFile as error:
        raise FarasisA56ContractError("xlsx member is not a ZIP container") from error
    if not observations:
        raise FarasisA56ContractError("long workbook has no aligned RPT observations")
    coordinates = [row.coordinate for row in observations]
    if any(right <= left for left, right in zip(coordinates, coordinates[1:])):
        raise FarasisA56ContractError("long RPT ordinals must be strictly increasing")
    return f"{sheet_name}|{capacity_label}", observations


def _rename_terminal(value: dict[str, Any]) -> dict[str, Any]:
    result = dict(value)
    if result.get("terminal_reason") == "already_failed_at_or_before_RPT5":
        result["terminal_reason"] = "already_failed_at_or_before_fifth_RPT_observation"
    return result


def qualify_long_archive(archive_path: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    with zipfile.ZipFile(archive_path) as archive:
        identities = inventory_members(archive)
        ledgers: list[dict[str, Any]] = []
        for identity in identities:
            schema, observations = parse_long_rpt_workbook(
                archive.read(identity.member_name)
            )
            capacity_schema = schema.rsplit("|", maxsplit=1)[-1]
            variants = {
                f"first_crossing_{int(threshold * 100)}": _rename_terminal(
                    _variant(observations, threshold)
                )
                for threshold in (0.79, 0.80, 0.81)
            }
            variants["persistence_confirmed_80"] = _rename_terminal(
                _persistence_confirmed_variant(observations, 0.80)
            )
            ledgers.append(
                {
                    "anonymous_cell_key": hashlib.sha256(
                        f"farasis-a56r4|{identity.cell_id}".encode()
                    ).hexdigest()[:20],
                    "source_family_id": SOURCE_FAMILY_ID,
                    "cell_type": identity.cell_type,
                    "protocol_stratum": identity.protocol_stratum,
                    "mission_profile_or_driving": identity.mission_profile_or_driving,
                    "capacity_schema_variant": capacity_schema,
                    "observation_count": len(observations),
                    "first_RPT_ordinal": observations[0].coordinate,
                    "fifth_observed_RPT_ordinal": (
                        observations[4].coordinate if len(observations) >= 5 else None
                    ),
                    "last_RPT_ordinal": observations[-1].coordinate,
                    "variants": variants,
                }
            )
    primary_rows = [row["variants"]["first_crossing_80"] for row in ledgers]
    terminal = Counter(row["terminal_reason"] for row in primary_rows)
    at_risk = [row for row in primary_rows if row["at_risk"]]
    events = [row for row in at_risk if row["event_observed"]]
    censored = [row for row in at_risk if not row["event_observed"]]
    flow = {
        "total": len(ledgers),
        "reference_incomplete": terminal.get("reference_incomplete", 0),
        "already_failed_at_or_before_fifth_RPT_observation": terminal.get(
            "already_failed_at_or_before_fifth_RPT_observation", 0
        ),
        "no_post_landmark_followup": terminal.get("no_post_landmark_followup", 0),
        "at_risk": len(at_risk),
        "interval_event": len(events),
        "right_censored": len(censored),
    }
    if flow["total"] != sum(
        flow[key]
        for key in (
            "reference_incomplete",
            "already_failed_at_or_before_fifth_RPT_observation",
            "no_post_landmark_followup",
            "at_risk",
        )
    ):
        raise FarasisA56ContractError("A56R4 ITT flow does not conserve")
    if flow["at_risk"] != flow["interval_event"] + flow["right_censored"]:
        raise FarasisA56ContractError("A56R4 risk-set flow does not conserve")
    variants: dict[str, Any] = {}
    for name in (
        "first_crossing_79",
        "first_crossing_80",
        "first_crossing_81",
        "persistence_confirmed_80",
    ):
        rows = [ledger["variants"][name] for ledger in ledgers]
        variants[name] = {
            "at_risk": sum(bool(row["at_risk"]) for row in rows),
            "interval_event": sum(
                bool(row["at_risk"] and row["event_observed"]) for row in rows
            ),
            "right_censored": sum(
                bool(row["at_risk"] and not row["event_observed"]) for row in rows
            ),
            "terminal_reasons": dict(
                sorted(Counter(row["terminal_reason"] for row in rows).items())
            ),
        }
    strata: dict[str, Counter[str]] = defaultdict(Counter)
    for ledger, endpoint in zip(ledgers, primary_rows):
        key = f"{ledger['cell_type']}|{ledger['protocol_stratum']}"
        strata[key]["total"] += 1
        strata[key][endpoint["terminal_reason"]] += 1
        if endpoint["at_risk"]:
            strata[key]["event" if endpoint["event_observed"] else "right_censored"] += 1
    widths = [row["right_coordinate"] - row["left_coordinate"] for row in events]
    aggregate = {
        "schema_version": "lifetwin.farasis_a56r4.long_rpt_qualification.aggregate.v1",
        "source_family_id": SOURCE_FAMILY_ID,
        "estimand": "source_specific_RPT_observation_index_after_fifth_observed_RPT_not_p100_not_physical_cycle",
        "primary_flow": flow,
        "capacity_schema_variant_workbooks": dict(
            sorted(Counter(row["capacity_schema_variant"] for row in ledgers).items())
        ),
        "variants": variants,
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
        "stratified_flow": {key: dict(value) for key, value in sorted(strata.items())},
        "support_gate": {
            "minimum_at_risk": 25,
            "minimum_interval_events": 25,
            "passed": len(at_risk) >= 25 and len(events) >= 25,
        },
        "measurement_coordinate_gates": {
            "C_over_3_RPT_summary_schema_consistent": len(ledgers) == 123,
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


__all__ = ["parse_long_rpt_workbook", "qualify_long_archive"]
