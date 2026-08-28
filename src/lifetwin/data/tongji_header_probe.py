from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Mapping
import unicodedata
import zipfile

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.tongji_archive_inventory import (
    TONGJI_ARCHIVE_INVENTORY_SCHEMA_VERSION,
    TongjiArchiveInventoryError,
    verify_tongji_raw_snapshot,
)


TONGJI_HEADER_PROBE_RULE_SCHEMA_VERSION = (
    "lifetwin.tongji_header_schema_probe_rule.v0.1"
)
TONGJI_HEADER_PROBE_SCHEMA_VERSION = "lifetwin.tongji_header_schema_probe.v0.1"


class TongjiHeaderProbeError(ValueError):
    """Raised when a bounded Tongji header probe cannot be executed safely."""


def _normalize(value: str) -> str:
    return unicodedata.normalize("NFC", value).casefold()


def load_tongji_archive_inventory(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema_version") != TONGJI_ARCHIVE_INVENTORY_SCHEMA_VERSION:
        raise TongjiHeaderProbeError("unsupported Tongji archive inventory schema")
    expected_digest = payload.get("inventory_content_sha256")
    content = {
        key: value
        for key, value in payload.items()
        if key != "inventory_content_sha256"
    }
    if (
        not isinstance(expected_digest, str)
        or canonical_json_sha256(content) != expected_digest
    ):
        raise TongjiHeaderProbeError("Tongji archive inventory digest mismatch")
    return payload


def load_tongji_header_probe_rule(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema_version") != TONGJI_HEADER_PROBE_RULE_SCHEMA_VERSION:
        raise TongjiHeaderProbeError("unsupported Tongji header-probe rule schema")
    expected_digest = payload.get("rule_content_sha256")
    content = {
        key: value for key, value in payload.items() if key != "rule_content_sha256"
    }
    if (
        not isinstance(expected_digest, str)
        or canonical_json_sha256(content) != expected_digest
    ):
        raise TongjiHeaderProbeError("Tongji header-probe rule digest mismatch")
    return payload


def _select_smallest_csv_info(archive: zipfile.ZipFile) -> zipfile.ZipInfo:
    candidates = [
        info
        for info in archive.infolist()
        if not info.is_dir() and Path(info.filename).suffix.casefold() == ".csv"
    ]
    if not candidates:
        raise TongjiHeaderProbeError("archive has no CSV member")
    return min(candidates, key=lambda info: (info.file_size, _normalize(info.filename)))


def probe_tongji_headers(
    root: str | Path,
    snapshot: Mapping[str, Any],
    inventory: Mapping[str, Any],
    probe_rule: Mapping[str, Any],
    *,
    inventory_file_sha256: str,
    probe_rule_file_sha256: str,
) -> dict[str, Any]:
    try:
        verified = verify_tongji_raw_snapshot(root, snapshot)
    except TongjiArchiveInventoryError as exc:
        raise TongjiHeaderProbeError(str(exc)) from exc
    if inventory.get("snapshot_id") != snapshot.get("snapshot_id"):
        raise TongjiHeaderProbeError("inventory snapshot mismatch")
    if inventory.get("identity_conservation", {}).get("identity_gate_passed") is not True:
        raise TongjiHeaderProbeError("archive identity gate did not pass")
    if probe_rule.get("campaign_id") != snapshot.get("campaign_id"):
        raise TongjiHeaderProbeError("header-probe campaign mismatch")
    if probe_rule.get("snapshot_id") != snapshot.get("snapshot_id"):
        raise TongjiHeaderProbeError("header-probe snapshot mismatch")
    if probe_rule.get("archive_inventory_file_sha256") != inventory_file_sha256:
        raise TongjiHeaderProbeError("header-probe inventory-file hash mismatch")
    if (
        probe_rule.get("archive_inventory_content_sha256")
        != inventory.get("inventory_content_sha256")
    ):
        raise TongjiHeaderProbeError("header-probe inventory-content hash mismatch")
    if probe_rule.get("rule_frozen_before_first_csv_member_open") is not True:
        raise TongjiHeaderProbeError("header-probe rule was not frozen before access")

    try:
        maximum_header_bytes = int(
            probe_rule["access"]["maximum_header_bytes_per_member"]
        )
        expected_column_count = int(
            probe_rule["schema_gate"]["expected_header_column_count"]
        )
        required_names = {
            _normalize(str(value))
            for value in probe_rule["schema_gate"][
                "required_normalized_header_names"
            ]
        }
    except (KeyError, TypeError, ValueError) as exc:
        raise TongjiHeaderProbeError("invalid header-probe rule") from exc
    if maximum_header_bytes <= 0 or expected_column_count <= 0:
        raise TongjiHeaderProbeError("invalid header byte or column limit")

    observations: list[dict[str, Any]] = []
    headers: list[list[str]] = []
    issues: list[str] = []
    for archive_name in sorted(verified):
        with zipfile.ZipFile(verified[archive_name], mode="r") as archive:
            selected = _select_smallest_csv_info(archive)
            with archive.open(selected, mode="r") as member:
                header_bytes = member.readline(maximum_header_bytes + 1)
        observation: dict[str, Any] = {
            "archive_name": archive_name,
            "selected_member_uncompressed_bytes": selected.file_size,
            "selected_member_name_exported": False,
            "member_bytes_returned_to_probe": len(header_bytes),
            "member_drained_to_eof": False,
            "data_row_read": False,
        }
        if len(header_bytes) > maximum_header_bytes:
            issues.append(f"{archive_name}:header_exceeds_byte_limit")
            observations.append(observation)
            continue
        if not header_bytes.endswith((b"\n", b"\r")):
            issues.append(f"{archive_name}:first_logical_line_not_terminated")
            observations.append(observation)
            continue
        try:
            header_text = header_bytes.decode("utf-8-sig", errors="strict").rstrip(
                "\r\n"
            )
            parsed_rows = list(csv.reader([header_text], delimiter=",", strict=True))
        except (UnicodeDecodeError, csv.Error):
            issues.append(f"{archive_name}:header_decode_or_csv_parse_failed")
            observations.append(observation)
            continue
        if len(parsed_rows) != 1:
            issues.append(f"{archive_name}:header_parse_row_count_not_one")
            observations.append(observation)
            continue
        header = [value.strip() for value in parsed_rows[0]]
        headers.append(header)
        normalized_header = {_normalize(value) for value in header}
        observation.update(
            {
                "header_column_count": len(header),
                "header_sha256": canonical_json_sha256(header),
                "required_header_names_present": required_names <= normalized_header,
            }
        )
        if len(header) != expected_column_count:
            issues.append(f"{archive_name}:unexpected_header_column_count")
        if not required_names <= normalized_header:
            issues.append(f"{archive_name}:required_header_name_missing")
        observations.append(observation)

    exact_header_match = len(headers) == len(verified) and all(
        header == headers[0] for header in headers[1:]
    )
    if not exact_header_match:
        issues.append("selected_headers_do_not_match_exactly")
    schema_gate_passed = not issues
    shared_header = headers[0] if schema_gate_passed else None
    return {
        "schema_version": TONGJI_HEADER_PROBE_SCHEMA_VERSION,
        "campaign_id": snapshot["campaign_id"],
        "source_family_id": snapshot["source_family_id"],
        "snapshot_id": snapshot["snapshot_id"],
        "archive_inventory_file_sha256": inventory_file_sha256,
        "probe_rule_id": probe_rule["rule_id"],
        "probe_rule_file_sha256": probe_rule_file_sha256,
        "selection_rule": probe_rule["selection"]["selection_rule"],
        "archive_observations": observations,
        "shared_header": shared_header,
        "exact_header_match_across_strata": exact_header_match,
        "schema_gate_passed": schema_gate_passed,
        "issues": sorted(set(issues)),
        "assertions": {
            "full_archive_snapshot_verified_before_probe": True,
            "selected_member_count": len(observations),
            "selected_member_name_or_identity_exported": False,
            "only_first_logical_line_returned_to_probe": True,
            "data_row_read": False,
            "csv_numeric_value_parsed": False,
            "member_drained_to_eof": False,
            "member_extracted": False,
            "individual_capacity_l80_lifetime_or_followup_accessed": False,
            "qualification_claimed": False,
            "model_training_performed": False,
            "training_authorized": False,
        },
        "status": (
            "header_schema_probe_passed_not_qualification"
            if schema_gate_passed
            else "failed_closed_header_schema_probe"
        ),
    }

