"""A71R1 RWTH prefix commitment with explicit exclusion of non-capacity sessions.

This forward correction preserves A71's frozen numeric rules.  The only change is
that the A70 inventory is filtered to session names carrying the predeclared
``TBA_*`` role before the A71 parser is called.  Non-capacity/unknown session
labels are an allowed excluded population; malformed eligible candidates still
fail closed through A71's exact-five contract.
"""

from __future__ import annotations

import re
from typing import Any
from pathlib import Path

from lifetwin.experiments import a71_rwth_prefix_prediction_commitment as a71


RUN_ID = "A71R1_RWTH_PREFIX_PREDICTION_COMMITMENT_A1_20260828"
RUN_BASENAME = "a71r1_rwth_prefix_prediction_commitment_a1"
PROTOCOL_ID = "LIFETWIN_Q1_V2_1_A71R1_RWTH_PREFIX_PREDICTION_COMMITMENT_20260828"
TBA_SESSION_PATTERN = re.compile(r"=TBA_[^=]+=", re.ASCII)


def _capacity_session_inventory(a70_result: dict[str, Any]) -> dict[str, Any]:
    """Drop explicitly non-TBA session roles before A71 identity parsing."""
    records = a70_result.get("session_records")
    if not isinstance(records, list):
        raise a71.A71ContractError("A70 session inventory is malformed")
    filtered = []
    for row in records:
        if not isinstance(row, dict):
            raise a71.A71ContractError("A70 session inventory row is malformed")
        name = row.get("session_member_name")
        if not isinstance(name, str) or not name:
            raise a71.A71ContractError("A70 session name is missing")
        if TBA_SESSION_PATTERN.search(name):
            filtered.append(row)
    return {**a70_result, "session_records": filtered}


def select_first_five_sessions(a70_result: dict[str, Any]):
    """Select A71's exact first-five sessions after role filtering."""
    return a71.select_first_five_sessions(_capacity_session_inventory(a70_result))


def extract_prefix_cells(
    outer_path: Path,
    *,
    nested_member_name: str,
    a70_result: dict[str, Any],
):
    """Run the A71 prefix extractor against the filtered inventory."""
    return a71.extract_prefix_cells(
        outer_path,
        nested_member_name=nested_member_name,
        a70_result=_capacity_session_inventory(a70_result),
    )


create_prediction_commitment = a71.create_prediction_commitment
anonymous_cell_key = a71.anonymous_cell_key
EXPECTED_CELL_TOKENS = a71.EXPECTED_CELL_TOKENS
ELIGIBLE_SESSION_TYPES = a71.ELIGIBLE_SESSION_TYPES
PrefixCell = a71.PrefixCell
A71ContractError = a71.A71ContractError


__all__ = [
    "A71ContractError",
    "ELIGIBLE_SESSION_TYPES",
    "EXPECTED_CELL_TOKENS",
    "PrefixCell",
    "RUN_BASENAME",
    "RUN_ID",
    "PROTOCOL_ID",
    "anonymous_cell_key",
    "create_prediction_commitment",
    "extract_prefix_cells",
    "select_first_five_sessions",
]
