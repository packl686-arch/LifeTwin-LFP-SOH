"""A37R1 structure audit with the observed nested protocol-directory contract."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import zipfile
from typing import Any, Mapping, Sequence

from lifetwin.experiments.farasis_a37_source_lock import sha
from lifetwin.experiments.farasis_a37r1_source_lock import (
    LOCK,
    LOCK_RECEIPT,
    RUN_BASENAME,
    RUN_ID,
    SOURCE_ARCHIVE,
)
from lifetwin.experiments.farasis_a37_structure_runner import _schema_from_parquet
from lifetwin.experiments.run_reservation import finalize_run, reserve_run, verify_finalized_run


class FarasisA37R1StructureError(RuntimeError):
    pass


_CELL_FILE_R1 = re.compile(r"^raw_data/(?P<cell_type>[^/]+)/(?P<rest>(?:[^/]+/)*)(?P<cell_index>\d+)_single_parquet_with_soc_and_corrections\.parquet$")


def _member_match(name: str) -> re.Match[str] | None:
    parts = name.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        return None
    return _CELL_FILE_R1.fullmatch(name)


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _write_exclusive(path: Path, payload: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())


def _read_json(path: Path) -> Mapping[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise FarasisA37R1StructureError(f"JSON object required: {path}")
    return value


def execute_farasis_a37r1_structure_audit(workspace_root: Path, output_root: Path, *, stdout_path: Path, stderr_path: Path, argv: Sequence[str] | None = None) -> Path:
    root = workspace_root.resolve()
    output_root = output_root.resolve()
    lock = _read_json(root / LOCK)
    receipt = _read_json(root / LOCK_RECEIPT)
    if lock.get("run_id") != RUN_ID or lock.get("status") != "locked_for_single_forward_structure_audit":
        raise FarasisA37R1StructureError("A37R1 lock identity/status drifted")
    if receipt.get("source_implementation_lock_sha256") != sha(root / LOCK):
        raise FarasisA37R1StructureError("A37R1 receipt does not bind lock")
    reservation = reserve_run(output_root, basename=RUN_BASENAME, run_id=RUN_ID, implementation_sha256=str(lock["implementation_bundle_sha256"]), protocol_sha256=str(lock["overlay_manifest_sha256"]), stdout_path=stdout_path, stderr_path=stderr_path, argv=argv, cwd=root)
    try:
        with zipfile.ZipFile(SOURCE_ARCHIVE) as container:
            infos = [info for info in container.infolist() if not info.is_dir()]
            members: list[tuple[zipfile.ZipInfo, str, int]] = []
            for info in infos:
                match = _member_match(info.filename)
                if match is None:
                    raise FarasisA37R1StructureError(f"unexpected Farasis member path: {info.filename}")
                members.append((info, match.group("cell_type"), int(match.group("cell_index"))))
            if len(members) != 123 or len({cell for _, _, cell in members}) != 123:
                raise FarasisA37R1StructureError("Farasis member/cell identity count is not 123")
            by_type: dict[str, list[tuple[zipfile.ZipInfo, int]]] = {}
            for info, cell_type, cell_index in members:
                by_type.setdefault(cell_type, []).append((info, cell_index))
            samples = [sorted(values, key=lambda item: item[1])[0][0] for _, values in sorted(by_type.items())]
            temp_root = Path(tempfile.mkdtemp(prefix="farasis37r1a1-", dir=r"D:\LFPData\_lifetwin_pytest"))
            schemas: dict[str, list[dict[str, str]]] = {}
            try:
                for info in samples:
                    target = temp_root / (info.filename.replace("/", "__"))
                    with container.open(info, "r") as source, target.open("wb") as destination:
                        shutil.copyfileobj(source, destination, length=1024 * 1024)
                    schemas[info.filename.split("/")[1]] = _schema_from_parquet(target)
            finally:
                shutil.rmtree(temp_root, ignore_errors=True)
        union = sorted({(row["column"], row["type"]) for schema in schemas.values() for row in schema})
        aggregate = {
            "schema_version": "lifetwin.farasis_a37r1.structure_audit.aggregate.v0.1",
            "run_id": RUN_ID,
            "source_family_id": "FARASIS_COMMERCIAL_NMC",
            "computation_status": "completed",
            "scientific_support_gate_status": "not_evaluated_structure_only",
            "member_file_count": len(members),
            "unique_physical_cell_count": len({cell for _, _, cell in members}),
            "cell_type_count": len(by_type),
            "cell_type_member_counts": {key: len(value) for key, value in sorted(by_type.items())},
            "sampled_cell_type_count": len(schemas),
            "sample_schema_union": union,
            "nested_protocol_directory_seen": any("/" in info.filename[len("raw_data/"):].strip("/") for info, _, _ in members),
            "member_payloads_read": True,
            "parquet_footer_schema_read": True,
            "parquet_row_values_read": False,
            "numeric_or_endpoint_values_read": False,
            "number_relationship_xlsx_opened": False,
            "imported_cycle_life_or_efc_labels_opened": False,
            "support_or_model_count_increment": 0,
            "analysis_eligible_comparable_family_increment": 0,
            "model_ready_family_increment": 0,
            "training_authorized": False,
        }
        _write_exclusive(reservation.inprogress_directory / "aggregate_structure_audit.json", _json_bytes(aggregate))
        _write_exclusive(reservation.inprogress_directory / "structure_audit_report.md", b"# Farasis A37R1 raw Parquet structure audit\n\nNested protocol-directory path correction after preserved A37/A1 failure. Footer schemas only; no row values or endpoint qualification.\n")
        terminal = finalize_run(reservation, status="COMPLETE", details={"computation_status": "completed", "scientific_support_gate_status": "not_evaluated_structure_only", "support_or_model_count_increment": 0, "row_values_read": False, "training_authorized": False})
        verify_finalized_run(terminal.parent)
        return terminal
    except Exception as error:
        if not reservation.final_directory.exists() and not any((reservation.inprogress_directory / name).exists() for name in ("FINALIZE_STARTED.json", "PAYLOAD_MANIFEST.json")):
            _write_exclusive(reservation.inprogress_directory / "failure_report.json", _json_bytes({"schema_version": "lifetwin.farasis_a37r1.structure_audit.failure.v0.1", "run_id": RUN_ID, "source_family_id": "FARASIS_COMMERCIAL_NMC", "computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "failure_stage": type(error).__name__, "exception_message": str(error), "row_values_read": False, "training_authorized": False}))
            finalize_run(reservation, status="FAILED", details={"computation_status": "failed", "scientific_support_gate_status": "not_evaluable_execution_failure", "support_or_model_count_increment": 0})
        raise
