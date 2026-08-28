"""Frozen Michigan formation qualification for the LifeTwin Q1 V2 protocol.

The exact BatteryLife v11 archive is treated as a published processed source
representation.  Pickle bytecode is screened before the exact pinned payloads
are deserialized; this is not a general-purpose safe-Pickle implementation.
"""

from __future__ import annotations

from collections import Counter
import csv
import hashlib
import json
import pickle
import pickletools
from pathlib import Path
import re
from typing import Any, Iterable, Mapping, Sequence
import zipfile

import numpy as np

from lifetwin.data.nasa_ames_aging_qualification_v2 import derive_landmark_outcome
from lifetwin.experiments.q1_protocol_v2 import validate_amendment_a3


RULE_FILES = (
    "MICHIGAN_FORMATION_QUALIFICATION_RULE_V2_0_20260823.json",
    "MICHIGAN_FORMATION_QUALIFICATION_RULE_V2_0_20260823.md",
    "MICHIGAN_FORMATION_KNOWN_INFORMATION_20260823.md",
)
RULE_RECEIPT = "MICHIGAN_FORMATION_QUALIFICATION_RULE_V2_0_RECEIPT.json"

DOCUMENTED_KEYS = frozenset(
    {
        "cell_id",
        "cycle_data",
        "cycle_number",
        "current_in_A",
        "voltage_in_V",
        "charge_capacity_in_Ah",
        "discharge_capacity_in_Ah",
        "time_in_s",
        "temperature_in_C",
        "internal_resistance_in_ohm",
        "form_factor",
        "anode_material",
        "cathode_material",
        "electrolyte_material",
        "nominal_capacity_in_Ah",
        "depth_of_charge",
        "depth_of_discharge",
        "already_spent_cycles",
        "max_voltage_limit_in_V",
        "min_voltage_limit_in_V",
        "max_current_limit_in_A",
        "min_current_limit_in_A",
        "reference",
        "description",
        "charge_protocol",
        "discharge_protocol",
        "SOC_interval",
    }
)

DISALLOWED_PICKLE_OPCODES = frozenset(
    {
        "GLOBAL",
        "STACK_GLOBAL",
        "REDUCE",
        "BUILD",
        "PERSID",
        "BINPERSID",
        "EXT1",
        "EXT2",
        "EXT4",
        "OBJ",
        "INST",
        "NEWOBJ",
        "NEWOBJ_EX",
    }
)


class MichiganFormationQualificationError(ValueError):
    """Raised when the frozen source rule or exact source snapshot is violated."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise MichiganFormationQualificationError(message)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json_sha256(value: object) -> str:
    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _member_identity_sha256(infos: Sequence[zipfile.ZipInfo]) -> str:
    material = "".join(
        f"{info.filename}\0{info.file_size}\0{info.compress_size}\0{info.CRC:08x}\n"
        for info in sorted(infos, key=lambda item: item.filename)
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def validate_michigan_formation_rule(protocol_dir: str | Path) -> dict[str, Any]:
    """Validate the pre-numeric Michigan rule against frozen Amendment A3."""

    directory = Path(protocol_dir).resolve()
    a3_live = validate_amendment_a3(directory)
    missing = [name for name in RULE_FILES if not (directory / name).is_file()]
    _require(not missing, f"missing Michigan rule files: {missing}")
    rule = json.loads((directory / RULE_FILES[0]).read_text(encoding="utf-8"))

    _require(
        rule["rule_id"]
        == "LIFETWIN_Q1_V2_MICHIGAN_FORMATION_QUALIFICATION_20260823",
        "Michigan rule id changed",
    )
    _require(
        rule["amendment_a3_bundle_sha256"]
        == a3_live["amendment_a3_bundle_sha256"],
        "Michigan rule A3 hash changed",
    )
    _require(
        rule["source_family_id"] == "MICHIGAN_BATTERY_LAB_NMC",
        "Michigan source family changed",
    )
    _require(not rule["can_be_holdout"], "Michigan cannot be a holdout")
    known = rule["known_information_at_rule_freeze"]
    _require(known["all_40_pickle_members_static_opcode_audited"], "static audit")
    for key in (
        "pickle_objects_deserialized",
        "cycle_numbers_read",
        "capacity_values_read",
        "individual_l80_or_life_values_read",
        "imported_batterylife_life_labels_read",
    ):
        _require(known[key] is False, f"pre-rule numeric boundary: {key}")
    _require(
        known["literature_level_aggregate_outcome_statements_seen"],
        "prior aggregate exposure must remain disclosed",
    )
    _require(not known["outcome_blind_holdout_claim_allowed"], "outcome-blind claim")

    snapshot = rule["snapshot"]
    _require(snapshot["archive"] == "MICH.zip", "archive name")
    _require(snapshot["archive_size_bytes"] == 120_262_152, "archive size")
    _require(
        snapshot["archive_sha256"]
        == "cc1108acd1ffa6a1a5da5916ceb216da16cdcc0c01d19ff79dfbd932e539fdee",
        "archive sha256",
    )
    _require(snapshot["expected_pickle_member_count"] == 40, "member count")
    _require(
        snapshot["member_identity_sha256"]
        == "773fbc2b1504b3292dae68678859e061219a52fcc64f9760dfbe08b43a7542f1",
        "member identity hash",
    )

    pickle_gate = rule["pickle_access_gate"]
    _require(pickle_gate["exact_archive_hash_required_before_deserialization"], "hash gate")
    _require(not pickle_gate["reconstruction_globals_allowed"], "global reconstruction")
    _require(
        set(pickle_gate["disallowed_opcodes"]) == DISALLOWED_PICKLE_OPCODES,
        "disallowed opcode set",
    )
    _require(not pickle_gate["arbitrary_pickle_safety_claim"], "arbitrary Pickle claim")

    coordinate = rule["cycle_coordinate"]
    _require(coordinate["use_stored_value_exactly"], "stored cycle coordinate")
    for key in (
        "list_position_fallback",
        "renumber_missing_cycles",
        "sort_or_reorder_cycles",
        "raw_maccor_cycle_equivalence_assumed",
    ):
        _require(coordinate[key] is False, f"cycle-coordinate boundary: {key}")
    _require(coordinate["require_strictly_increasing_in_stored_order"], "cycle order")

    capacity = rule["capacity_observation"]
    _require(capacity["statistic"] == "maximum_of_full_stored_cycle_array", "capacity statistic")
    _require(capacity["require_all_numeric_finite"], "finite capacity")
    _require(capacity["require_all_nonnegative"], "nonnegative capacity")
    for key in (
        "interpolation",
        "extrapolation",
        "smoothing",
        "monotonic_repair",
        "fallback_to_charge_or_imported_label",
    ):
        _require(capacity[key] is False, f"capacity boundary: {key}")

    endpoint = rule["endpoint"]
    _require(endpoint["primary_landmark"] == 100, "primary landmark")
    _require(endpoint["secondary_landmark"] == 50, "secondary landmark")
    _require(endpoint["threshold_fraction"] == 0.8, "L80 threshold")
    _require(not endpoint["imported_life_label"], "imported life label")
    family_gate = rule["family_gate"]
    _require(family_gate["minimum_at_risk_cells_p100"] == 25, "at-risk gate")
    _require(family_gate["minimum_observed_post_p100_events"] == 25, "event gate")
    _require(not family_gate["threshold_reduction_after_result_allowed"], "threshold reduction")
    _require(
        not family_gate["campaigns_or_protocol_groups_count_as_independent_families"],
        "nested group independence",
    )
    _require(not rule["training_authorized_by_this_rule"], "training boundary")
    _require(not rule["tongji_accessed_by_this_rule"], "Tongji boundary")

    hashes = {name: _sha256(directory / name) for name in RULE_FILES}
    material = a3_live["amendment_a3_bundle_sha256"] + "\n" + "".join(
        f"{name}\0{hashes[name]}\n" for name in sorted(hashes)
    )
    return {
        "rule_id": rule["rule_id"],
        "amendment_a3_bundle_sha256": a3_live["amendment_a3_bundle_sha256"],
        "rule_bundle_sha256": hashlib.sha256(material.encode("utf-8")).hexdigest(),
        "files": hashes,
        "assertions": {
            "pre_numeric_rule": True,
            "prior_aggregate_exposure_disclosed": True,
            "michigan_development_only": True,
            "exact_processed_snapshot_locked": True,
            "stored_cycle_coordinate_preserved": True,
            "no_capacity_repair_or_imported_label": True,
            "p100_25_25_gate_unchanged": True,
            "mich_exp_excluded": True,
            "tongji_boundary_unchanged": True,
            "training_still_no_go": True,
        },
        "decision": "michigan_rule_frozen_exact_archive_qualification_may_start_development_only",
    }


def write_michigan_formation_rule_receipt(
    protocol_dir: str | Path,
    output_path: str | Path,
) -> dict[str, Any]:
    receipt = validate_michigan_formation_rule(protocol_dir)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(receipt, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return receipt


def audit_pickle_payload(payload: bytes) -> dict[str, Any]:
    """Statically screen one exact payload without executing constructors."""

    opcode_counts: Counter[str] = Counter()
    keys_seen: set[str] = set()
    protocol = 0
    for opcode, argument, _position in pickletools.genops(payload):
        opcode_counts[opcode.name] += 1
        if opcode.name == "PROTO":
            protocol = int(argument)
        if opcode.name in {"SHORT_BINUNICODE", "BINUNICODE", "UNICODE"}:
            value = str(argument)
            if value in DOCUMENTED_KEYS:
                keys_seen.add(value)
    disallowed_seen = sorted(set(opcode_counts) & DISALLOWED_PICKLE_OPCODES)
    return {
        "pickle_protocol": protocol,
        "documented_keys_seen": sorted(keys_seen),
        "disallowed_opcodes_seen": disallowed_seen,
        "opcode_count": int(sum(opcode_counts.values())),
    }


def safe_load_exact_builtin_pickle(payload: bytes) -> Mapping[str, Any]:
    """Load a screened builtin-only payload from the already hash-pinned archive."""

    audit = audit_pickle_payload(payload)
    _require(audit["pickle_protocol"] == 4, "unexpected Pickle protocol")
    _require(not audit["disallowed_opcodes_seen"], "unsafe Pickle opcode")
    _require(
        set(audit["documented_keys_seen"]) == DOCUMENTED_KEYS,
        "documented Pickle key set changed",
    )
    value = pickle.loads(payload)  # noqa: S301 - exact hash plus opcode gate above
    _require(isinstance(value, Mapping), "Pickle top level is not a mapping")
    return value


def published_cycle_capacity(
    values: Sequence[float] | np.ndarray,
    *,
    minimum_samples: int = 2,
    maximum_capacity_ah: float = 3.0,
) -> dict[str, Any]:
    """Apply the frozen format-2 maximum-capacity observation rule."""

    try:
        array = np.asarray(values, dtype=float).reshape(-1)
    except (TypeError, ValueError):
        return {"eligible": False, "reason": "array_conversion_failed"}
    if array.size < minimum_samples:
        return {"eligible": False, "reason": "fewer_than_minimum_samples"}
    if not np.isfinite(array).all():
        return {"eligible": False, "reason": "nonfinite_value"}
    if np.any(array < 0.0):
        return {"eligible": False, "reason": "negative_value"}
    capacity = float(np.max(array))
    if capacity <= 0.0:
        return {"eligible": False, "reason": "nonpositive_capacity"}
    if capacity > maximum_capacity_ah:
        return {"eligible": False, "reason": "capacity_above_frozen_maximum"}
    return {
        "eligible": True,
        "reason": "qualified",
        "capacity_ah": capacity,
        "sample_count": int(array.size),
    }


def _positive_integer(value: object) -> int | None:
    if isinstance(value, (bool, np.bool_)):
        return None
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return None
    if not np.isfinite(numeric) or numeric < 1 or not numeric.is_integer():
        return None
    return int(numeric)


def derive_cell_qualification(
    payload: Mapping[str, Any],
    member_name: str,
    rule: Mapping[str, Any],
) -> dict[str, Any]:
    """Derive per-cell capacities and p50/p100 records without coordinate repair."""

    expected_cell_id = Path(member_name).stem
    cell_id = str(payload.get("cell_id", ""))
    _require(cell_id == expected_cell_id, f"cell id mismatch for {member_name}")
    nominal = payload.get("nominal_capacity_in_Ah")
    _require(
        nominal is not None and np.isclose(float(nominal), 2.36, rtol=0.0, atol=1e-12),
        f"nominal capacity changed for {cell_id}",
    )
    cycle_data = payload.get("cycle_data")
    _require(isinstance(cycle_data, list), f"cycle_data is not a list for {cell_id}")

    coordinate_reason = "qualified"
    cycle_numbers: list[int] = []
    for cycle in cycle_data:
        if not isinstance(cycle, Mapping):
            coordinate_reason = "cycle_record_not_mapping"
            break
        number = _positive_integer(cycle.get("cycle_number"))
        if number is None:
            coordinate_reason = "cycle_number_not_positive_integer"
            break
        cycle_numbers.append(number)
    if coordinate_reason == "qualified" and len(cycle_numbers) != len(set(cycle_numbers)):
        coordinate_reason = "duplicate_cycle_number"
    if coordinate_reason == "qualified" and any(
        current <= previous
        for previous, current in zip(cycle_numbers, cycle_numbers[1:])
    ):
        coordinate_reason = "cycle_number_not_strictly_increasing"

    capacities: dict[int, float] = {}
    observation_rows: list[dict[str, Any]] = []
    qc: Counter[str] = Counter()
    if coordinate_reason == "qualified":
        capacity_rule = rule["capacity_observation"]
        for number, cycle in zip(cycle_numbers, cycle_data):
            result = published_cycle_capacity(
                cycle.get("discharge_capacity_in_Ah", []),
                minimum_samples=int(capacity_rule["minimum_samples"]),
                maximum_capacity_ah=float(
                    capacity_rule["maximum_capacity_ah_inclusive"]
                ),
            )
            reason = str(result["reason"])
            qc[reason] += 1
            capacity = result.get("capacity_ah")
            if result["eligible"]:
                capacities[number] = float(capacity)
            observation_rows.append(
                {
                    "cell_id": cell_id,
                    "stored_cycle_number": number,
                    "capacity_eligible": bool(result["eligible"]),
                    "capacity_reason": reason,
                    "published_capacity_ah": capacity,
                    "sample_count": result.get("sample_count"),
                }
            )
    else:
        qc[coordinate_reason] += 1

    p50 = derive_landmark_outcome(capacities, landmark=50)
    p100 = derive_landmark_outcome(capacities, landmark=100)
    filename_group = "BLForm" if "_BLForm" in cell_id else "MCForm"
    match = re.search(r"_(25|45)C_", cell_id)
    _require(match is not None, f"temperature metadata missing for {cell_id}")
    cell_row = {
        "source_family_id": rule["source_family_id"],
        "campaign_id": rule["campaign_id"],
        "cell_id": cell_id,
        "member_name": member_name,
        "filename_formation_group": filename_group,
        "temperature_c": int(match.group(1)),
        "coordinate_eligible": coordinate_reason == "qualified",
        "coordinate_reason": coordinate_reason,
        "stored_cycle_record_count": len(cycle_data),
        "qualifying_capacity_observations": len(capacities),
        "capacity_qc_failure_count": len(cycle_data) - len(capacities),
        "baseline_qualifying_count": p100["baseline_qualifying_count"],
        "baseline_min5_sensitivity": p100["baseline_min5_sensitivity"],
        "reference_capacity_ah": p100["reference_capacity_ah"],
        "p50_at_risk": p50["at_risk"],
        "p50_evaluable": p50["evaluable_after_landmark"],
        "p50_event_observed": p50["event_observed"],
        "p50_event_or_censor_cycle": p50["event_or_censor_cycle"],
        "p50_reason": p50["reason"],
        "p100_at_risk": p100["at_risk"],
        "p100_evaluable": p100["evaluable_after_landmark"],
        "p100_event_observed": p100["event_observed"],
        "p100_event_or_censor_cycle": p100["event_or_censor_cycle"],
        "p100_reason": p100["reason"],
        "qc_reason_counts_json": json.dumps(
            dict(sorted(qc.items())), separators=(",", ":")
        ),
    }
    return {"cell_row": cell_row, "observation_rows": observation_rows}


def qualify_michigan_formation(
    archive_path: str | Path,
    protocol_directory: str | Path,
) -> dict[str, Any]:
    """Run the single immutable qualification pass on the exact v11 archive."""

    archive = Path(archive_path).resolve()
    protocol_dir = Path(protocol_directory).resolve()
    live_receipt = validate_michigan_formation_rule(protocol_dir)
    frozen_receipt_path = protocol_dir / RULE_RECEIPT
    _require(frozen_receipt_path.is_file(), "Michigan rule receipt missing")
    frozen_receipt = json.loads(frozen_receipt_path.read_text(encoding="utf-8"))
    _require(
        frozen_receipt["rule_bundle_sha256"] == live_receipt["rule_bundle_sha256"],
        "Michigan rule changed after receipt",
    )
    rule = json.loads((protocol_dir / RULE_FILES[0]).read_text(encoding="utf-8"))
    snapshot = rule["snapshot"]
    _require(archive.is_file(), "Michigan archive missing")
    _require(archive.stat().st_size == snapshot["archive_size_bytes"], "archive size changed")
    _require(_sha256(archive) == snapshot["archive_sha256"], "archive SHA-256 changed")

    with zipfile.ZipFile(archive) as source:
        infos = sorted(
            (
                info
                for info in source.infolist()
                if not info.is_dir() and info.filename.lower().endswith(".pkl")
            ),
            key=lambda item: item.filename,
        )
        _require(len(infos) == snapshot["expected_pickle_member_count"], "member count changed")
        _require(
            all(info.filename.startswith(snapshot["allowed_member_root"]) for info in infos),
            "member root changed",
        )
        _require(
            _member_identity_sha256(infos) == snapshot["member_identity_sha256"],
            "member identity hash changed",
        )

        static_rows: list[dict[str, Any]] = []
        expected_key_set: set[str] | None = None
        for info in infos:
            audit = audit_pickle_payload(source.read(info))
            _require(audit["pickle_protocol"] == snapshot["pickle_protocol"], "Pickle protocol changed")
            _require(not audit["disallowed_opcodes_seen"], f"unsafe Pickle opcode in {info.filename}")
            current_keys = set(audit["documented_keys_seen"])
            expected_key_set = current_keys if expected_key_set is None else expected_key_set
            _require(current_keys == expected_key_set == DOCUMENTED_KEYS, "documented key set changed")
            static_rows.append(
                {
                    "member_name": info.filename,
                    "uncompressed_size_bytes": info.file_size,
                    "compressed_size_bytes": info.compress_size,
                    "crc32": f"{info.CRC:08x}",
                    "pickle_protocol": audit["pickle_protocol"],
                    "opcode_count": audit["opcode_count"],
                    "disallowed_opcode_count": 0,
                }
            )

        cell_rows: list[dict[str, Any]] = []
        observation_rows: list[dict[str, Any]] = []
        for info in infos:
            payload = safe_load_exact_builtin_pickle(source.read(info))
            derived = derive_cell_qualification(payload, info.filename, rule)
            cell_rows.append(derived["cell_row"])
            observation_rows.extend(derived["observation_rows"])

    p100_at_risk = sum(bool(row["p100_at_risk"]) for row in cell_rows)
    p100_evaluable = sum(bool(row["p100_evaluable"]) for row in cell_rows)
    p100_events = sum(bool(row["p100_event_observed"]) for row in cell_rows)
    p50_at_risk = sum(bool(row["p50_at_risk"]) for row in cell_rows)
    p50_events = sum(bool(row["p50_event_observed"]) for row in cell_rows)
    gate = rule["family_gate"]
    family_qualified = (
        p100_at_risk >= int(gate["minimum_at_risk_cells_p100"])
        and p100_events >= int(gate["minimum_observed_post_p100_events"])
    )

    subgroup_rows: list[dict[str, Any]] = []
    for filename_group in ("BLForm", "MCForm"):
        for temperature_c in (25, 45):
            rows = [
                row
                for row in cell_rows
                if row["filename_formation_group"] == filename_group
                and row["temperature_c"] == temperature_c
            ]
            subgroup_rows.append(
                {
                    "filename_formation_group": filename_group,
                    "temperature_c": temperature_c,
                    "cell_count": len(rows),
                    "p100_at_risk_count": sum(bool(row["p100_at_risk"]) for row in rows),
                    "p100_evaluable_count": sum(bool(row["p100_evaluable"]) for row in rows),
                    "p100_event_count": sum(bool(row["p100_event_observed"]) for row in rows),
                    "p50_at_risk_count": sum(bool(row["p50_at_risk"]) for row in rows),
                    "p50_event_count": sum(bool(row["p50_event_observed"]) for row in rows),
                }
            )

    snapshot_rows = [
        {
            "member_name": row["member_name"],
            "uncompressed_size_bytes": row["uncompressed_size_bytes"],
            "compressed_size_bytes": row["compressed_size_bytes"],
            "crc32": row["crc32"],
        }
        for row in static_rows
    ]
    summary = {
        "status": "completed",
        "rule_id": rule["rule_id"],
        "rule_bundle_sha256": live_receipt["rule_bundle_sha256"],
        "source_family_id": rule["source_family_id"],
        "campaign_id": rule["campaign_id"],
        "evidence_role": rule["role"],
        "source_snapshot_sha256": _json_sha256(snapshot_rows),
        "archive_sha256": snapshot["archive_sha256"],
        "measurement_class": rule["cycle_coordinate"]["interpretation"],
        "counts": {
            "pickle_members": len(cell_rows),
            "coordinate_eligible_cells": sum(bool(row["coordinate_eligible"]) for row in cell_rows),
            "stored_cycle_records": sum(int(row["stored_cycle_record_count"]) for row in cell_rows),
            "qualifying_capacity_observations": sum(
                int(row["qualifying_capacity_observations"]) for row in cell_rows
            ),
            "p50_at_risk_cells": p50_at_risk,
            "p50_observed_events": p50_events,
            "p100_at_risk_cells": p100_at_risk,
            "p100_evaluable_cells": p100_evaluable,
            "p100_observed_events": p100_events,
        },
        "subgroups_nested_in_one_source_family": subgroup_rows,
        "gate": {
            "minimum_at_risk_cells_p100": gate["minimum_at_risk_cells_p100"],
            "minimum_observed_post_p100_events": gate[
                "minimum_observed_post_p100_events"
            ],
            "michigan_family_qualified": family_qualified,
            "subgroups_counted_as_independent_families": False,
            "threshold_lowered_after_result": False,
        },
        "rights_boundary": rule["rights_boundary"],
        "imported_life_labels_used": False,
        "mich_exp_used": False,
        "tongji_accessed": False,
        "training_authorized": False,
    }
    return {
        "summary": summary,
        "cell_rows": cell_rows,
        "observation_rows": observation_rows,
        "static_rows": static_rows,
    }


def _write_csv(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    materialized = list(rows)
    if not materialized:
        raise MichiganFormationQualificationError(f"cannot write empty CSV: {path.name}")
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(materialized[0]))
        writer.writeheader()
        writer.writerows(materialized)


def write_michigan_formation_qualification(
    archive_path: str | Path,
    protocol_directory: str | Path,
    output_directory: str | Path,
) -> dict[str, Any]:
    """Write an immutable internal qualification artifact directory."""

    output = Path(output_directory)
    if output.exists():
        raise FileExistsError(f"Michigan qualification output exists: {output}")
    result = qualify_michigan_formation(archive_path, protocol_directory)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir(exist_ok=False)
    (output / "aggregate_qualification.json").write_text(
        json.dumps(result["summary"], indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    _write_csv(output / "cell_qualification_development_only.csv", result["cell_rows"])
    _write_csv(
        output / "capacity_observations_development_only.csv",
        result["observation_rows"],
    )
    _write_csv(output / "pickle_static_audit.csv", result["static_rows"])

    counts = result["summary"]["counts"]
    passed = result["summary"]["gate"]["michigan_family_qualified"]
    decision = (
        "Michigan passes the frozen p100 25/25 development-family gate."
        if passed
        else "Michigan fails the frozen p100 25/25 development-family gate; no threshold was lowered."
    )
    report = f"""# Michigan formation V2 qualification

Status: completed, development evidence only

The exact BatteryLife v11 archive contained {counts['pickle_members']} cells.
All {counts['coordinate_eligible_cells']} coordinate-eligible cells preserved
their published stored cycle coordinate without sorting, filling, or
renumbering. {counts['qualifying_capacity_observations']} capacity observations
passed the frozen format-2 numeric gate.

At p100, {counts['p100_at_risk_cells']} cells were at risk,
{counts['p100_evaluable_cells']} had post-landmark follow-up, and
{counts['p100_observed_events']} had an observed L80 event. {decision}

Temperature and filename formation groups remain nested within one Michigan
source family. The coordinate is the published BatteryLife processed coordinate,
not an asserted untouched raw Maccor operation count; measurement-class
stratification remains mandatory. Imported life labels and MICH_EXP were not
used. Tongji was not accessed and this qualification did not authorize model
training.

Individual rows and processed members are internal-only artifacts. Public
release remains limited to rules, code, aggregate counts, and non-individual
summaries pending institutional rights review.
"""
    (output / "qualification_report.md").write_text(report, encoding="utf-8")

    entries = []
    for path in sorted(item for item in output.iterdir() if item.is_file()):
        entries.append(
            {
                "relative_path": path.name,
                "byte_count": path.stat().st_size,
                "sha256": _sha256(path),
            }
        )
    manifest = {
        "rule_id": result["summary"]["rule_id"],
        "source_snapshot_sha256": result["summary"]["source_snapshot_sha256"],
        "entries": entries,
        "manifest_self_hash_excluded": True,
    }
    (output / "output_manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result
