"""Farasis A56 source-specific RPT observation qualification.

The reader is intentionally limited to small ``.xlsx`` members in the frozen
RPT archive.  It uses only Python's standard library, does not evaluate Excel
formulae, and never opens the outcome-labelled relationship workbook.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import io
import math
import re
import statistics
from typing import Any
import xml.etree.ElementTree as ET
import zipfile


SOURCE_FAMILY_ID = "FARASIS_COMMERCIAL_NMC"
EXPECTED_CELL_IDS = {f"{index:03d}" for index in range(1, 124)}
COORDINATE_ALIASES = {
    "rpt",
    "rpt number",
    "rpt_number",
    "rpt no",
    "rpt_no",
}
CAPACITY_ALIASES = {
    "discharge capacity",
    "discharge_capacity",
    "discharge capacity (ah)",
    "discharge_capacity_ah",
    "dchg cap",
    "dchg_cap",
}
THRESHOLDS = (0.79, 0.80, 0.81)
NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"


class FarasisA56ContractError(RuntimeError):
    """Raised when the frozen A56 source or workbook contract is violated."""


@dataclass(frozen=True)
class WorkbookIdentity:
    member_name: str
    cell_id: str
    cell_type: str
    protocol_stratum: str
    mission_profile_or_driving: bool


@dataclass(frozen=True)
class RPTObservation:
    coordinate: int
    capacity_ah: float


def _normal_header(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value).strip().casefold())


def _column_index(reference: str) -> int:
    letters = "".join(character for character in reference if character.isalpha())
    if not letters:
        raise FarasisA56ContractError(f"invalid Excel cell reference: {reference!r}")
    value = 0
    for character in letters.upper():
        value = value * 26 + ord(character) - ord("A") + 1
    return value - 1


def _shared_strings(book: zipfile.ZipFile) -> list[str]:
    path = "xl/sharedStrings.xml"
    if path not in book.namelist():
        return []
    root = ET.fromstring(book.read(path))
    values: list[str] = []
    for item in root.findall(f"{{{NS_MAIN}}}si"):
        values.append("".join(node.text or "" for node in item.iter(f"{{{NS_MAIN}}}t")))
    return values


def _workbook_sheet_paths(book: zipfile.ZipFile) -> list[tuple[str, str]]:
    try:
        workbook = ET.fromstring(book.read("xl/workbook.xml"))
        relationships = ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))
    except KeyError as exc:
        raise FarasisA56ContractError("xlsx is missing workbook metadata") from exc
    rel_targets = {
        row.attrib["Id"]: row.attrib["Target"]
        for row in relationships.findall(f"{{{NS_PKG_REL}}}Relationship")
        if "Id" in row.attrib and "Target" in row.attrib
    }
    sheets: list[tuple[str, str]] = []
    for sheet in workbook.findall(f".//{{{NS_MAIN}}}sheet"):
        name = sheet.attrib.get("name", "")
        rel_id = sheet.attrib.get(f"{{{NS_REL}}}id")
        if not rel_id or rel_id not in rel_targets:
            raise FarasisA56ContractError("worksheet relationship is unresolved")
        target = rel_targets[rel_id].replace("\\", "/")
        if target.startswith("/"):
            path = target.lstrip("/")
        elif target.startswith("xl/"):
            path = target
        else:
            path = f"xl/{target.lstrip('./')}"
        sheets.append((name, path))
    if not sheets:
        raise FarasisA56ContractError("xlsx contains no worksheets")
    return sheets


def _cell_value(cell: ET.Element, shared: list[str]) -> Any:
    cell_type = cell.attrib.get("t")
    if cell.find(f"{{{NS_MAIN}}}f") is not None:
        raise FarasisA56ContractError("Excel formula cells are forbidden")
    if cell_type == "inlineStr":
        return "".join(node.text or "" for node in cell.iter(f"{{{NS_MAIN}}}t"))
    value_node = cell.find(f"{{{NS_MAIN}}}v")
    if value_node is None or value_node.text is None:
        return None
    text = value_node.text
    if cell_type == "s":
        try:
            return shared[int(text)]
        except (IndexError, ValueError) as exc:
            raise FarasisA56ContractError("invalid shared-string reference") from exc
    if cell_type in {"str", "e", "d"}:
        return text
    if cell_type == "b":
        return text == "1"
    try:
        return float(text)
    except ValueError:
        return text


def _sheet_rows(book: zipfile.ZipFile, path: str, shared: list[str]) -> list[list[Any]]:
    try:
        root = ET.fromstring(book.read(path))
    except KeyError as exc:
        raise FarasisA56ContractError(f"worksheet XML is missing: {path}") from exc
    rows: list[list[Any]] = []
    for row in root.findall(f".//{{{NS_MAIN}}}sheetData/{{{NS_MAIN}}}row"):
        indexed: dict[int, Any] = {}
        for cell in row.findall(f"{{{NS_MAIN}}}c"):
            reference = cell.attrib.get("r", "")
            indexed[_column_index(reference)] = _cell_value(cell, shared)
        if indexed:
            width = max(indexed) + 1
            values = [None] * width
            for index, value in indexed.items():
                values[index] = value
            rows.append(values)
        else:
            rows.append([])
    return rows


def _one_header_index(headers: list[Any], aliases: set[str], label: str) -> int:
    matches = [index for index, value in enumerate(headers) if _normal_header(value) in aliases]
    if len(matches) != 1:
        raise FarasisA56ContractError(
            f"worksheet must contain exactly one {label} column, found {len(matches)}"
        )
    return matches[0]


def parse_rpt_workbook(payload: bytes) -> tuple[str, list[RPTObservation]]:
    """Return the selected worksheet and its strict RPT observations."""

    try:
        with zipfile.ZipFile(io.BytesIO(payload)) as book:
            names = set(book.namelist())
            forbidden = [
                name
                for name in names
                if "externallinks" in name.casefold() or "vbaproject" in name.casefold()
            ]
            if forbidden:
                raise FarasisA56ContractError("external links or VBA payloads are forbidden")
            shared = _shared_strings(book)
            candidates: list[tuple[str, int, int, list[list[Any]]]] = []
            for sheet_name, sheet_path in _workbook_sheet_paths(book):
                rows = _sheet_rows(book, sheet_path, shared)
                for row_index, row in enumerate(rows[:20]):
                    coordinate_matches = [
                        index
                        for index, value in enumerate(row)
                        if _normal_header(value) in COORDINATE_ALIASES
                    ]
                    capacity_matches = [
                        index
                        for index, value in enumerate(row)
                        if _normal_header(value) in CAPACITY_ALIASES
                    ]
                    if coordinate_matches or capacity_matches:
                        coordinate_index = _one_header_index(
                            row, COORDINATE_ALIASES, "RPT coordinate"
                        )
                        capacity_index = _one_header_index(
                            row, CAPACITY_ALIASES, "discharge capacity"
                        )
                        candidates.append(
                            (sheet_name, coordinate_index, capacity_index, rows[row_index + 1 :])
                        )
                        break
            if len(candidates) != 1:
                raise FarasisA56ContractError(
                    "workbook must expose exactly one eligible worksheet/header pair, "
                    f"found {len(candidates)}"
                )
            sheet_name, coordinate_index, capacity_index, data_rows = candidates[0]
            observations: list[RPTObservation] = []
            for row in data_rows:
                coordinate = row[coordinate_index] if coordinate_index < len(row) else None
                capacity = row[capacity_index] if capacity_index < len(row) else None
                if coordinate is None and capacity is None:
                    continue
                if coordinate is None or capacity is None:
                    raise FarasisA56ContractError("one-sided blank RPT row is forbidden")
                if (
                    isinstance(coordinate, bool)
                    or not isinstance(coordinate, (int, float))
                    or not math.isfinite(float(coordinate))
                    or float(coordinate) <= 0
                    or not float(coordinate).is_integer()
                ):
                    raise FarasisA56ContractError("RPT coordinate must be a positive integer")
                if (
                    isinstance(capacity, bool)
                    or not isinstance(capacity, (int, float))
                    or not math.isfinite(float(capacity))
                    or float(capacity) <= 0
                ):
                    raise FarasisA56ContractError(
                        "discharge capacity must be a strictly positive finite number"
                    )
                observations.append(
                    RPTObservation(int(float(coordinate)), float(capacity))
                )
    except zipfile.BadZipFile as exc:
        raise FarasisA56ContractError("xlsx member is not a valid ZIP container") from exc
    if len(observations) < 1:
        raise FarasisA56ContractError("workbook contains no valid RPT observations")
    coordinates = [row.coordinate for row in observations]
    if any(right <= left for left, right in zip(coordinates, coordinates[1:])):
        raise FarasisA56ContractError("RPT coordinates must be strictly increasing in row order")
    return sheet_name, observations


def inventory_members(archive: zipfile.ZipFile) -> list[WorkbookIdentity]:
    xlsx = [row for row in archive.infolist() if not row.is_dir() and row.filename.endswith(".xlsx")]
    if len(xlsx) != 123:
        raise FarasisA56ContractError(f"expected 123 xlsx members, found {len(xlsx)}")
    identities: list[WorkbookIdentity] = []
    for row in xlsx:
        parts = row.filename.replace("\\", "/").split("/")
        match = re.fullmatch(r"(\d{3})_dchg_cap_rpt\.xlsx", parts[-1])
        if not match:
            raise FarasisA56ContractError(f"unexpected workbook basename: {parts[-1]}")
        cell_id = match.group(1)
        if len(parts) < 3 or parts[0] != "rpt_data":
            raise FarasisA56ContractError("unexpected workbook path hierarchy")
        cell_type = parts[1]
        protocol_parts = parts[2:-1]
        protocol_stratum = "/".join(protocol_parts) if protocol_parts else "direct"
        mission = any(token in {"2_MP", "1_MP", "2_Driving"} for token in protocol_parts)
        identities.append(
            WorkbookIdentity(row.filename, cell_id, cell_type, protocol_stratum, mission)
        )
    observed_ids = [row.cell_id for row in identities]
    if len(set(observed_ids)) != 123 or set(observed_ids) != EXPECTED_CELL_IDS:
        raise FarasisA56ContractError("workbook physical-cell identities are incomplete or duplicated")
    return sorted(identities, key=lambda row: row.cell_id)


def _anonymous_key(cell_id: str) -> str:
    return hashlib.sha256(f"farasis-a56|{cell_id}".encode()).hexdigest()[:20]


def _variant(observations: list[RPTObservation], threshold: float) -> dict[str, Any]:
    if len(observations) < 5:
        return {"terminal_reason": "reference_incomplete", "at_risk": False}
    reference = statistics.median(row.capacity_ah for row in observations[:5])
    boundary = threshold * reference
    if any(row.capacity_ah <= boundary for row in observations[:5]):
        return {
            "terminal_reason": "already_failed_at_or_before_RPT5",
            "at_risk": False,
        }
    followup = observations[5:]
    if not followup:
        return {"terminal_reason": "no_post_landmark_followup", "at_risk": False}
    prior = observations[4]
    for index, row in enumerate(followup):
        if row.capacity_ah <= boundary:
            later = followup[index + 1 :]
            next_row = later[0] if later else None
            if next_row is None:
                persistence = "no_next_valid_observation"
            elif next_row.capacity_ah <= boundary:
                persistence = "confirmed_low"
            else:
                persistence = "confirmed_recovery"
            return {
                "terminal_reason": "at_risk",
                "at_risk": True,
                "event_observed": True,
                "left_coordinate": prior.coordinate,
                "right_coordinate": row.coordinate,
                "censor_coordinate": None,
                "persistence_confirmation_status": persistence,
                "later_recovery_observed": any(
                    candidate.capacity_ah > boundary for candidate in later
                ),
            }
        prior = row
    return {
        "terminal_reason": "at_risk",
        "at_risk": True,
        "event_observed": False,
        "left_coordinate": None,
        "right_coordinate": None,
        "censor_coordinate": followup[-1].coordinate,
        "persistence_confirmation_status": None,
        "later_recovery_observed": False,
    }


def _persistence_confirmed_variant(
    observations: list[RPTObservation], threshold: float
) -> dict[str, Any]:
    """Derive the frozen two-consecutive-low sensitivity endpoint.

    The first low observation is an event only when the next valid RPT is also
    low.  Isolated lows followed by recovery remain observed measurements but
    do not become events for this sensitivity estimand.  A final unconfirmed
    low is censored at the last preceding above-threshold RPT.
    """

    if len(observations) < 5:
        return {"terminal_reason": "reference_incomplete", "at_risk": False}
    reference = statistics.median(row.capacity_ah for row in observations[:5])
    boundary = threshold * reference
    if any(row.capacity_ah <= boundary for row in observations[:5]):
        return {
            "terminal_reason": "already_failed_at_or_before_RPT5",
            "at_risk": False,
        }
    followup = observations[5:]
    if not followup:
        return {"terminal_reason": "no_post_landmark_followup", "at_risk": False}

    last_above = observations[4]
    for index, row in enumerate(followup):
        if row.capacity_ah > boundary:
            last_above = row
            continue
        next_row = followup[index + 1] if index + 1 < len(followup) else None
        if next_row is not None and next_row.capacity_ah <= boundary:
            return {
                "terminal_reason": "at_risk",
                "at_risk": True,
                "event_observed": True,
                "left_coordinate": last_above.coordinate,
                "right_coordinate": row.coordinate,
                "confirmation_coordinate": next_row.coordinate,
                "censor_coordinate": None,
            }
    return {
        "terminal_reason": "at_risk",
        "at_risk": True,
        "event_observed": False,
        "left_coordinate": None,
        "right_coordinate": None,
        "confirmation_coordinate": None,
        "censor_coordinate": last_above.coordinate,
    }


def qualify_archive(archive_path: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Read the frozen RPT archive and return aggregate and anonymized ledgers."""

    with zipfile.ZipFile(archive_path) as archive:
        identities = inventory_members(archive)
        ledgers: list[dict[str, Any]] = []
        for identity in identities:
            sheet_name, observations = parse_rpt_workbook(archive.read(identity.member_name))
            variants = {
                f"first_crossing_{int(threshold * 100)}": _variant(observations, threshold)
                for threshold in THRESHOLDS
            }
            variants["persistence_confirmed_80"] = _persistence_confirmed_variant(
                observations, 0.80
            )
            ledgers.append(
                {
                    "anonymous_cell_key": _anonymous_key(identity.cell_id),
                    "source_family_id": SOURCE_FAMILY_ID,
                    "cell_type": identity.cell_type,
                    "protocol_stratum": identity.protocol_stratum,
                    "mission_profile_or_driving": identity.mission_profile_or_driving,
                    "worksheet_name_sha256": hashlib.sha256(sheet_name.encode()).hexdigest(),
                    "observation_count": len(observations),
                    "first_coordinate": observations[0].coordinate,
                    "fifth_coordinate": observations[4].coordinate if len(observations) >= 5 else None,
                    "last_coordinate": observations[-1].coordinate,
                    "variants": variants,
                }
            )
    primary = "first_crossing_80"
    terminal = Counter(row["variants"][primary]["terminal_reason"] for row in ledgers)
    at_risk_rows = [row["variants"][primary] for row in ledgers if row["variants"][primary]["at_risk"]]
    events = [row for row in at_risk_rows if row["event_observed"]]
    censored = [row for row in at_risk_rows if not row["event_observed"]]
    persistence = Counter(row["persistence_confirmation_status"] for row in events)
    recovery = sum(bool(row["later_recovery_observed"]) for row in events)
    widths = [row["right_coordinate"] - row["left_coordinate"] for row in events]
    strata: dict[str, Counter[str]] = defaultdict(Counter)
    for ledger in ledgers:
        value = ledger["variants"][primary]
        key = f"{ledger['cell_type']}|{ledger['protocol_stratum']}"
        strata[key]["total"] += 1
        strata[key][value["terminal_reason"]] += 1
        if value["at_risk"]:
            strata[key]["event" if value["event_observed"] else "right_censored"] += 1
    variants_aggregate: dict[str, Any] = {}
    for variant in (
        "first_crossing_79",
        "first_crossing_80",
        "first_crossing_81",
        "persistence_confirmed_80",
    ):
        values = [row["variants"][variant] for row in ledgers]
        variants_aggregate[variant] = {
            "at_risk": sum(bool(row["at_risk"]) for row in values),
            "interval_event": sum(
                bool(row["at_risk"] and row["event_observed"]) for row in values
            ),
            "right_censored": sum(
                bool(row["at_risk"] and not row["event_observed"]) for row in values
            ),
            "terminal_reasons": dict(Counter(row["terminal_reason"] for row in values)),
        }
    aggregate = {
        "schema_version": "lifetwin.farasis_a56.rpt_observation_qualification.aggregate.v1",
        "source_family_id": SOURCE_FAMILY_ID,
        "estimand": "source_specific_RPT_observation_index_after_RPT5_not_p100_not_physical_cycle",
        "total_workbooks": len(ledgers),
        "unique_anonymous_cells": len({row["anonymous_cell_key"] for row in ledgers}),
        "mission_profile_or_driving_cells": sum(
            bool(row["mission_profile_or_driving"]) for row in ledgers
        ),
        "primary_flow": {
            "total": len(ledgers),
            "workbook_contract_failure": terminal.get("workbook_contract_failure", 0),
            "reference_incomplete": terminal.get("reference_incomplete", 0),
            "already_failed_at_or_before_RPT5": terminal.get(
                "already_failed_at_or_before_RPT5", 0
            ),
            "no_post_landmark_followup": terminal.get("no_post_landmark_followup", 0),
            "at_risk": len(at_risk_rows),
            "interval_event": len(events),
            "right_censored": len(censored),
        },
        "variants": variants_aggregate,
        "persistence_confirmation_status": dict(persistence),
        "later_recovery_after_first_crossing_count": recovery,
        "event_interval_width_RPT_index": {
            "minimum": min(widths) if widths else None,
            "median": statistics.median(widths) if widths else None,
            "maximum": max(widths) if widths else None,
        },
        "stratified_flow": {key: dict(value) for key, value in sorted(strata.items())},
        "support_gate": {
            "minimum_at_risk": 25,
            "minimum_interval_events": 25,
            "passed": len(at_risk_rows) >= 25 and len(events) >= 25,
        },
        "measurement_construct_gate": {
            "C_over_3_RPT_summary_representation_consistent": len(ledgers) == 123,
            "physical_cycle_or_EFC_coordinate_established": False,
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
    flow = aggregate["primary_flow"]
    if flow["total"] != sum(
        flow[key]
        for key in (
            "workbook_contract_failure",
            "reference_incomplete",
            "already_failed_at_or_before_RPT5",
            "no_post_landmark_followup",
            "at_risk",
        )
    ):
        raise FarasisA56ContractError("primary ITT terminal flow does not conserve")
    if flow["at_risk"] != flow["interval_event"] + flow["right_censored"]:
        raise FarasisA56ContractError("primary at-risk flow does not conserve")
    return aggregate, ledgers


__all__ = [
    "FarasisA56ContractError",
    "RPTObservation",
    "WorkbookIdentity",
    "inventory_members",
    "parse_rpt_workbook",
    "qualify_archive",
]
