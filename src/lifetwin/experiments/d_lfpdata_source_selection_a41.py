from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Sequence

from lifetwin.experiments.q1_protocol_v2_a41_candidate import validate_a41_file
from lifetwin.experiments.run_reservation import finalize_run, reserve_run, verify_finalized_run


RUN_ID = "D_LFPDATA_SOURCE_SELECTION_V2_1_A1"
RUN_BASENAME = "d_lfpdata_selection_a41a1"
PROTOCOL = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "PROTOCOL_V2_1_AMENDMENT_A41_D_LFPDATA_NASA_SOURCE_SELECTION_20260826.json"
)


class DLFPSSelectionA41Error(RuntimeError):
    pass


def _validate_output_root_contract(output_root: Path) -> None:
    if output_root.name == RUN_BASENAME:
        raise DLFPSSelectionA41Error(
            "A41 expects a parent output root; do not pass the run directory itself"
        )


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


def _metadata_inventory(root: Path) -> dict[str, Any]:
    rw_root = root / "11. Randomized Battery Usage Data Set"
    ageing_root = root / "5. Battery Data Set"
    if not rw_root.is_dir() or not ageing_root.is_dir():
        raise DLFPSSelectionA41Error("NASA candidate directories are missing")
    # Deliberately use directory entries/stat only. No file is opened or hashed.
    rw_files = [p for p in rw_root.rglob("*") if p.is_file()]
    ageing_files = [p for p in ageing_root.rglob("*") if p.is_file()]
    rw_mat = [p for p in rw_files if p.suffix.lower() == ".mat"]
    rw_rda = [p for p in rw_files if p.suffix.lower() == ".rda"]
    rw_readme = [p for p in rw_files if p.suffix.lower() in {".html", ".rmd"} and "README" in p.name.upper()]
    ageing_mat = [p for p in ageing_files if p.suffix.lower() == ".mat"]
    battery_ids = sorted({match.group(1).upper() for p in ageing_mat if (match := re.match(r"(B\d{4})\.mat$", p.name, re.I))})
    if (len(rw_mat), len(rw_rda), len(rw_readme), len(ageing_mat), len(battery_ids)) != (28, 28, 14, 38, 34):
        raise DLFPSSelectionA41Error("metadata counts differ from frozen candidate contract")
    readme_groups = sorted({p.relative_to(rw_root).parts[0] for p in rw_readme})
    if len(readme_groups) != 7:
        raise DLFPSSelectionA41Error("random-walk README group count differs from contract")
    duplicate_ids = sorted({physical_id for physical_id in battery_ids if sum(1 for p in ageing_mat if p.stem.upper() == physical_id) > 1})
    return {
        "random_walk": {
            "file_count": len(rw_files),
            "mat_count": len(rw_mat),
            "rda_mirror_count": len(rw_rda),
            "readme_group_count": len(readme_groups),
            "readme_groups": readme_groups,
            "filename_identity_count": len({p.stem.upper() for p in rw_mat}),
        },
        "ordinary_ageing": {
            "file_count": len(ageing_files),
            "mat_path_count": len(ageing_mat),
            "unique_battery_id_count": len(battery_ids),
            "duplicate_identity_ids": duplicate_ids,
        },
        "payload_opened": False,
        "individual_rows_opened": False,
        "numeric_or_endpoint_values_opened": False,
    }


def execute_selection(
    workspace_root: Path,
    output_root: Path,
    *,
    d_lfpdata_root: Path = Path(r"D:/LFPData"),
    stdout_path: Path,
    stderr_path: Path,
    argv: Sequence[str] | None = None,
) -> Path:
    root = workspace_root.resolve()
    validate_a41_file(root)
    _validate_output_root_contract(output_root.resolve())
    protocol_sha = _sha(root / PROTOCOL)
    selection = _metadata_inventory(d_lfpdata_root)
    reservation = reserve_run(
        output_root.resolve(),
        basename=RUN_BASENAME,
        run_id=RUN_ID,
        implementation_sha256=_sha(Path(__file__)),
        protocol_sha256=protocol_sha,
        stdout_path=stdout_path,
        stderr_path=stderr_path,
        argv=argv,
        cwd=root,
    )
    try:
        aggregate = {
            "schema_version": "lifetwin.d_lfpdata.source_selection.a41.aggregate.v0.1",
            "run_id": RUN_ID,
            "source_family_id": "NASA_AMES_18650",
            "candidate_role": "prior_exposed_development_only_candidate",
            "selection_status": "selected_for_new_coordinate_endpoint_protocol",
            "metadata_inventory": selection,
            "deduplication": {
                "random_walk_mat_and_rda_mirrors_one_family": True,
                "ordinary_ageing_duplicate_b0025_b0028_one_physical_record": True,
                "all_nasa_ames_campaigns_one_source_family": True,
            },
            "calce_a123_disposition": "existing_CALCE_A123_SOC_task_incompatible_not_selected",
            "oxford_disposition": "existing_OXFORD_KOKAM_POUCH_small_cohort_diagnostic_not_selected",
            "farasis_disposition": "physical_cycle_p100_route_excluded_by_A40",
            "payload_bytes_opened": False,
            "individual_rows_opened": False,
            "numeric_or_endpoint_values_opened": False,
            "support_gate_evaluated": False,
            "measurement_comparability_evaluated": False,
            "endpoint_events_created": False,
            "support_or_model_count_increment": 0,
            "analysis_eligible_comparable_family_increment": 0,
            "model_ready_family_increment": 0,
            "holdout_family_increment": 0,
            "training_authorized": False,
            "next_run_id": "NASA_AMES_RANDOM_WALK_COORDINATE_ENDPOINT_A42_V2_1_A1",
            "output_path_contract": {
                "canonical_terminal_directory": str(reservation.final_directory).replace("\\", "/"),
                "historical_nested_basename_is_preserved": True,
                "future_runner_accepts_parent_output_root_only": True,
            },
        }
        _write_exclusive(reservation.inprogress_directory / "source_selection_aggregate.json", _json_bytes(aggregate))
        report = (
            "# D:/LFPData A41 source selection\n\n"
            "NASA Ames random-walk and ordinary-ageing directories are one prior-exposed development family.\n\n"
            "No raw payload, MATLAB/R object, spreadsheet cell, numeric value, individual row, endpoint, or life label was opened.\n\n"
            "CALCE A123 remains task-incompatible characterization data; Oxford remains an eight-cell diagnostic cohort; Farasis physical-cycle/p100 was excluded by A40.\n\n"
            "This selection adds zero source/model/holdout counts. A42 must freeze coordinate and endpoint rules before any numeric read.\n"
        )
        _write_exclusive(reservation.inprogress_directory / "source_selection_report.md", report.encode("utf-8"))
        terminal = finalize_run(reservation, status="COMPLETE", details={
            "computation_status": "completed",
            "scientific_support_gate_status": "not_evaluated_selection_only",
            "support_or_model_count_increment": 0,
            "training_authorized": False,
        })
        verify_finalized_run(terminal.parent)
        return terminal
    except Exception as error:
        if not reservation.final_directory.exists() and not any((reservation.inprogress_directory / name).exists() for name in ("FINALIZE_STARTED.json", "PAYLOAD_MANIFEST.json")):
            _write_exclusive(reservation.inprogress_directory / "failure_report.json", _json_bytes({"schema_version": "lifetwin.d_lfpdata.source_selection.a41.failure.v0.1", "run_id": RUN_ID, "computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "failure_stage": type(error).__name__, "exception_message": str(error), "support_or_model_count_increment": 0}))
            finalize_run(reservation, status="FAILED", details={"computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "support_or_model_count_increment": 0})
        raise
