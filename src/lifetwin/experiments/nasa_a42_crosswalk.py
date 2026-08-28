from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Sequence

from lifetwin.experiments.q1_protocol_v2_a42r1_candidate import validate_a42r1_file
from lifetwin.experiments.run_reservation import finalize_run, reserve_run, verify_finalized_run


RUN_ID = "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42R1_V2_1_A1"
RUN_BASENAME = "nasa_a42r1a1"
PROTOCOL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A42R1_NASA_CROSSWALK_PATH_FIX_20260826.json"
)


class NASAA42CrosswalkError(RuntimeError):
    pass


def _sha(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _write_exclusive(path: Path, payload: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _crosswalk_metadata(d_lfpdata_root: Path) -> dict[str, Any]:
    rw_root = d_lfpdata_root / "11. Randomized Battery Usage Data Set"
    ageing_root = d_lfpdata_root / "5. Battery Data Set"
    if not rw_root.is_dir() or not ageing_root.is_dir():
        raise NASAA42CrosswalkError("A42 NASA directories are missing")
    rw_mat = sorted(p for p in rw_root.rglob("*.mat") if p.is_file())
    rw_rda = sorted(p for p in rw_root.rglob("*.Rda") if p.is_file())
    ageing_mat = sorted(p for p in ageing_root.rglob("*.mat") if p.is_file())
    rw_ids = sorted({p.stem.upper() for p in rw_mat})
    ageing_ids = sorted({match.group(1).upper() for p in ageing_mat if (match := re.match(r"(B\d{4})\.mat$", p.name, re.I))})
    duplicates = sorted({cell_id for cell_id in ageing_ids if sum(1 for p in ageing_mat if p.stem.upper() == cell_id) > 1})
    if (len(rw_mat), len(rw_rda), len(rw_ids), len(ageing_mat), len(ageing_ids), duplicates) != (28, 28, 28, 38, 34, ["B0025", "B0026", "B0027", "B0028"]):
        raise NASAA42CrosswalkError("A42 metadata crosswalk counts differ from A41 contract")
    return {
        "source_family_id": "NASA_AMES_18650",
        "campaigns": [
            {
                "campaign_id": "NASA_AMES_RANDOM_WALK",
                "candidate_cell_id_count": len(rw_ids),
                "candidate_cell_ids": rw_ids,
                "mat_path_count": len(rw_mat),
                "rda_mirror_count": len(rw_rda),
                "chemistry_status": "unknown_li_ion_not_lfp_confirmed",
                "coordinate_status": "reference_benchmark_schedule_not_physical_cycle_100_proven",
                "measurement_class_status": "not_read_not_harmonized",
                "endpoint_status": "not_read_not_constructed",
                "event_and_censor_counts": "not_opened",
                "schedule_status": "README_descriptive_only_not_record_audit",
            },
            {
                "campaign_id": "NASA_AMES_ORDINARY_AGEING",
                "candidate_cell_id_count": len(ageing_ids),
                "candidate_cell_ids": ageing_ids,
                "mat_path_count": len(ageing_mat),
                "duplicate_path_ids_deduplicated": duplicates,
                "chemistry_status": "unknown_li_ion_not_lfp_confirmed",
                "coordinate_status": "stored_cycle_operation_coordinate_requires_numeric_adapter_audit",
                "measurement_class_status": "2.7V_discharge_capacity_requires_new_contract_if_reused",
                "endpoint_status": "not_read_in_A42",
                "event_and_censor_counts": "not_opened",
                "schedule_status": "not_established_for_A42",
            },
        ],
        "family_deduplication": {
            "random_walk_and_ordinary_ageing_count_as_one_family": True,
            "mat_rda_mirrors_not_independent_cells": True,
            "duplicate_b0025_to_b0028_paths_not_independent_cells": True,
        },
        "raw_payload_opened": False,
        "numeric_values_opened": False,
        "individual_rows_opened": False,
        "endpoint_events_created": False,
        "support_or_model_count_increment": 0,
        "analysis_eligible_comparable_family_increment": 0,
        "model_ready_family_increment": 0,
        "holdout_family_increment": 0,
            "next_run_id": "NASA_AMES_RANDOM_WALK_NUMERIC_QUALIFICATION_A43_V2_1_A1",
    }


def execute_crosswalk(
    workspace_root: Path,
    output_root: Path,
    *,
    d_lfpdata_root: Path = Path(r"D:/LFPData"),
    stdout_path: Path,
    stderr_path: Path,
    argv: Sequence[str] | None = None,
) -> Path:
    root = workspace_root.resolve()
    validate_a42r1_file(root)
    if output_root.resolve().name == RUN_BASENAME:
        raise NASAA42CrosswalkError("A42 expects a parent output root, not the run directory")
    crosswalk = _crosswalk_metadata(d_lfpdata_root)
    reservation = reserve_run(
        output_root.resolve(),
        basename=RUN_BASENAME,
        run_id=RUN_ID,
        implementation_sha256=_sha(Path(__file__)),
        protocol_sha256=_sha(root / PROTOCOL),
        stdout_path=stdout_path,
        stderr_path=stderr_path,
        argv=argv,
        cwd=root,
    )
    try:
        aggregate = {
            "schema_version": "lifetwin.nasa.a42.crosswalk.aggregate.v0.1",
            "run_id": RUN_ID,
            "candidate_status": "metadata_crosswalk_complete_numeric_gate_pending",
            "crosswalk": crosswalk,
            "protocol_path": str(PROTOCOL).replace("\\", "/"),
            "protocol_sha256": _sha(root / PROTOCOL),
            "source_family_id": "NASA_AMES_18650",
            "prior_exposed_development_only": True,
            "training_authorized": False,
            "prediction_commitment_authorized": False,
        }
        _write_exclusive(reservation.inprogress_directory / "campaign_cell_crosswalk.json", _json_bytes(aggregate))
        report = (
            "# NASA A42 campaign/cell crosswalk\n\n"
            "Random-walk and ordinary-ageing campaigns are kept separate for coordinate, chemistry, schedule, measurement and endpoint review, while remaining one conservative NASA_AMES_18650 family.\n\n"
            "Chemistry remains unknown/not LFP-confirmed. No p100 equivalence, event count, censor count, endpoint, or model eligibility is claimed.\n\n"
            "This is an outcome-free metadata crosswalk; A43 must freeze and test the numeric adapter before any payload values are read.\n"
        )
        _write_exclusive(reservation.inprogress_directory / "campaign_cell_crosswalk_report.md", report.encode("utf-8"))
        terminal = finalize_run(reservation, status="COMPLETE", details={
            "computation_status": "completed",
            "scientific_support_gate_status": "not_evaluated_crosswalk_only",
            "support_or_model_count_increment": 0,
            "training_authorized": False,
        })
        verify_finalized_run(terminal.parent)
        return terminal
    except Exception as error:
        if not reservation.final_directory.exists() and not any((reservation.inprogress_directory / name).exists() for name in ("FINALIZE_STARTED.json", "PAYLOAD_MANIFEST.json")):
            _write_exclusive(reservation.inprogress_directory / "failure_report.json", _json_bytes({"schema_version": "lifetwin.nasa.a42.crosswalk.failure.v0.1", "run_id": RUN_ID, "computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "failure_stage": type(error).__name__, "exception_message": str(error), "support_or_model_count_increment": 0}))
            finalize_run(reservation, status="FAILED", details={"computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "support_or_model_count_increment": 0})
        raise
