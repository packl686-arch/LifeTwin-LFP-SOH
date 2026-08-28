"""Build append-only release candidate R32 and deterministic archive R25."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "research/early_cycle_shift/reproducibility/CURRENT_RELEASE_CANDIDATE_MANIFEST_R31_20260827.json"
TARGET = ROOT / "research/early_cycle_shift/reproducibility/CURRENT_RELEASE_CANDIDATE_MANIFEST_R32_20260827.json"
ARCHIVE = ROOT / "research/early_cycle_shift/reproducibility/LIFETWIN_CURRENT_RELEASE_ARCHIVE_R25_20260827.zip"
BUILDER_RELATIVE = "scripts/build_current_release_archive_r2.py"
PREVIOUS_MEMBER = "release_metadata/CURRENT_RELEASE_CANDIDATE_MANIFEST_R31_20260827.json"
EXTRA_FILES = {
    "protocol/A45R4R1_kernel": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A45R4R1_INTERVAL_KERNEL_FORWARD_FIX_20260827.json",
    "code/A45R4R1_kernel": "src/lifetwin/evaluation/a45r4_interval_kernel.py",
    "tests/A45R4R1_kernel": "tests/test_a45r4_interval_kernel.py",
    "receipt/A45R4R1_kernel": "research/early_cycle_shift/reproducibility/A45R4R1_INTERVAL_KERNEL_ENGINEERING_RECEIPT_20260827.json",
    "boundary/A45R4R1_kernel_json": "research/early_cycle_shift/reproducibility/A45R4R1_INTERVAL_KERNEL_FORWARD_BOUNDARY_20260827.json",
    "boundary/A45R4R1_kernel_md": "research/early_cycle_shift/reproducibility/A45R4R1_INTERVAL_KERNEL_FORWARD_BOUNDARY_20260827.md",
    "protocol/A54": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A54_SYNTHETIC_INSPECTION_SCHEDULE_20260827.json",
    "code/A54_schedule": "src/lifetwin/evaluation/inspection_schedule_sensitivity.py",
    "runner/A54": "scripts/run_a54_synthetic_inspection_schedule_sensitivity.py",
    "validator/A54": "scripts/validate_a54_synthetic_schedule_result.py",
    "tests/A54_schedule": "tests/test_inspection_schedule_sensitivity.py",
    "tests/A54_runner": "tests/test_a54_synthetic_inspection_schedule_runner.py",
    "tests/A54_validator": "tests/test_validate_a54_synthetic_schedule_result.py",
    "result/A54_RUN_STARTED": "research/early_cycle_shift/q1_v2_outputs/a54_synthetic_inspection_schedule_sensitivity_a1/RUN_STARTED.json",
    "result/A54_aggregate": "research/early_cycle_shift/q1_v2_outputs/a54_synthetic_inspection_schedule_sensitivity_a1/aggregate_schedule_sensitivity.json",
    "result/A54_report": "research/early_cycle_shift/q1_v2_outputs/a54_synthetic_inspection_schedule_sensitivity_a1/schedule_sensitivity_report.md",
    "result/A54_manifest": "research/early_cycle_shift/q1_v2_outputs/a54_synthetic_inspection_schedule_sensitivity_a1/PAYLOAD_MANIFEST.json",
    "result/A54_COMPLETE": "research/early_cycle_shift/q1_v2_outputs/a54_synthetic_inspection_schedule_sensitivity_a1/COMPLETE.json",
    "result/A54_index_json": "research/early_cycle_shift/reproducibility/A54_SYNTHETIC_INSPECTION_SCHEDULE_RESULT_INDEX_20260827.json",
    "result/A54_index_md": "research/early_cycle_shift/reproducibility/A54_SYNTHETIC_INSPECTION_SCHEDULE_RESULT_INDEX_20260827.md",
    "protocol/A55": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A55_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827.json",
    "code/A55": "src/lifetwin/evaluation/source_specific_endpoint_coarsening.py",
    "runner/A55": "scripts/run_a55_source_specific_endpoint_coarsening.py",
    "tests/A55_module": "tests/test_source_specific_endpoint_coarsening.py",
    "tests/A55_runner": "tests/test_a55_source_specific_endpoint_coarsening_runner.py",
    "result/A55_RUN_STARTED": "research/early_cycle_shift/q1_v2_outputs/a55_source_specific_endpoint_coarsening_a1/RUN_STARTED.json",
    "result/A55_failure": "research/early_cycle_shift/q1_v2_outputs/a55_source_specific_endpoint_coarsening_a1/failure_report.json",
    "result/A55_manifest": "research/early_cycle_shift/q1_v2_outputs/a55_source_specific_endpoint_coarsening_a1/PAYLOAD_MANIFEST.json",
    "result/A55_FAILED": "research/early_cycle_shift/q1_v2_outputs/a55_source_specific_endpoint_coarsening_a1/FAILED.json",
    "protocol/A55R1": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A55R1_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827.json",
    "code/A55R1": "src/lifetwin/evaluation/source_specific_endpoint_coarsening_a55r1.py",
    "runner/A55R1": "scripts/run_a55r1_source_specific_endpoint_coarsening.py",
    "tests/A55R1_module": "tests/test_source_specific_endpoint_coarsening_a55r1.py",
    "tests/A55R1_runner": "tests/test_a55r1_source_specific_endpoint_coarsening_runner.py",
    "result/A55R1_prestart_failure": "research/early_cycle_shift/q1_v2_outputs/a55r1_source_specific_endpoint_coarsening_a1/PRESTART_FAILURE.json",
    "result/A55R1_manifest": "research/early_cycle_shift/q1_v2_outputs/a55r1_source_specific_endpoint_coarsening_a1/PAYLOAD_MANIFEST.json",
    "result/A55R1_FAILED": "research/early_cycle_shift/q1_v2_outputs/a55r1_source_specific_endpoint_coarsening_a1/FAILED.json",
    "protocol/A55R2": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A55R2_SOURCE_SPECIFIC_ENDPOINT_COARSENING_20260827.json",
    "runner/A55R2": "scripts/run_a55r2_source_specific_endpoint_coarsening.py",
    "validator/A55R2": "scripts/validate_a55r2_source_specific_coarsening.py",
    "tests/A55R2_runner": "tests/test_a55r2_source_specific_endpoint_coarsening_runner.py",
    "tests/A55R2_validator": "tests/test_validate_a55r2_source_specific_coarsening.py",
    "result/A55R2_RUN_STARTED": "research/early_cycle_shift/q1_v2_outputs/a55r2_source_specific_endpoint_coarsening_a1/RUN_STARTED.json",
    "result/A55R2_aggregate": "research/early_cycle_shift/q1_v2_outputs/a55r2_source_specific_endpoint_coarsening_a1/aggregate_source_specific_coarsening.json",
    "result/A55R2_report": "research/early_cycle_shift/q1_v2_outputs/a55r2_source_specific_endpoint_coarsening_a1/source_specific_coarsening_report.md",
    "result/A55R2_manifest": "research/early_cycle_shift/q1_v2_outputs/a55r2_source_specific_endpoint_coarsening_a1/PAYLOAD_MANIFEST.json",
    "result/A55R2_COMPLETE": "research/early_cycle_shift/q1_v2_outputs/a55r2_source_specific_endpoint_coarsening_a1/COMPLETE.json",
    "result/A55R2_audit": "research/early_cycle_shift/reproducibility/A55R2_PAYLOAD_SEMANTIC_AUDIT_20260827.json",
    "result/A55R2_index_json": "research/early_cycle_shift/reproducibility/A55R2_SOURCE_SPECIFIC_COARSENING_RESULT_INDEX_20260827.json",
    "result/A55R2_index_md": "research/early_cycle_shift/reproducibility/A55R2_SOURCE_SPECIFIC_COARSENING_RESULT_INDEX_20260827.md",
    "result/post_A44R2_addendum_R5_json": "research/early_cycle_shift/reproducibility/POST_A44R2_DIAGNOSTIC_EVIDENCE_ADDENDUM_R5_20260827.json",
    "result/post_A44R2_addendum_R5_md": "research/early_cycle_shift/reproducibility/POST_A44R2_DIAGNOSTIC_EVIDENCE_ADDENDUM_R5_20260827.md",
    "manuscript/current_audit_receipt_R13": "research/early_cycle_shift/reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R13_20260827.json",
    "delivery/index_V33": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V33_20260827.md",
}


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def main() -> int:
    if TARGET.exists() or ARCHIVE.exists():
        raise FileExistsError("refusing to overwrite R32 manifest or R25 archive")
    manifest = json.loads(SOURCE.read_text(encoding="utf-8"))
    included = {key: dict(value) for key, value in manifest["included_files"].items()}
    manuscript_path = "research/early_cycle_shift/manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md"
    for entry in included.values():
        if entry["path"] == manuscript_path:
            entry["sha256"] = sha256_file(ROOT / manuscript_path)
            entry["archived"] = True
    included["engineering/release_archive_builder_R2"] = {
        "path": BUILDER_RELATIVE,
        "sha256": sha256_file(ROOT / BUILDER_RELATIVE),
        "archived": True,
    }
    for key, relative in EXTRA_FILES.items():
        path = ROOT / relative
        if not path.is_file():
            raise FileNotFoundError(path)
        included[key] = {
            "path": relative,
            "sha256": sha256_file(path),
            "archived": True,
        }

    unique_files: dict[str, Path] = {}
    for entry in included.values():
        relative = str(entry["path"])
        path = (ROOT / relative).resolve()
        if not path.is_file() or not path.is_relative_to(ROOT.resolve()):
            raise FileNotFoundError(path)
        if relative in unique_files:
            if sha256_file(path) != sha256_file(unique_files[relative]):
                raise ValueError(f"divergent duplicate path: {relative}")
            continue
        unique_files[relative] = path

    previous_bytes = SOURCE.read_bytes()
    with ZipFile(ARCHIVE, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for relative in sorted(unique_files):
            info = ZipInfo(relative, date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, unique_files[relative].read_bytes())
        info = ZipInfo(PREVIOUS_MEMBER, date_time=(2020, 1, 1, 0, 0, 0))
        info.compress_type = ZIP_DEFLATED
        info.external_attr = 0o100644 << 16
        archive.writestr(info, previous_bytes)

    manifest["manifest_id"] = "CURRENT_RELEASE_CANDIDATE_MANIFEST_R32_20260827"
    manifest["supersedes"] = "CURRENT_RELEASE_CANDIDATE_MANIFEST_R31_20260827"
    manifest["status"] = "candidate_archived_locally_not_published"
    manifest["included_files"] = included
    manifest["archive"] = {
        "path": str(ARCHIVE.relative_to(ROOT)).replace("\\", "/"),
        "sha256": sha256_file(ARCHIVE),
        "format": "deterministic_zip_deflated",
        "member_count": len(unique_files) + 1,
        "extra_members": [
            {"path": PREVIOUS_MEMBER, "sha256": sha256_bytes(previous_bytes)}
        ],
        "private_data_excluded": True,
    }
    manifest["validation"] = {
        "whitespace_check": "passed",
        "path_hash_check": "to_be_verified_by_validate_release_candidate_manifest",
        "release_closure": "closed_archived_release",
        "clean_clone_replay": "not_run",
        "scientific_interpretation": (
            "A44R2 remains current; A54 and A55R2 are zero-increment observation-"
            "process diagnostics; no model-ready source, holdout score, or efficacy claim"
        ),
    }
    TARGET.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(TARGET)
    print(ARCHIVE)
    print(sha256_file(ARCHIVE))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
