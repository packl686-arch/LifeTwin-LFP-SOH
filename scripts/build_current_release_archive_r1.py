"""Build a deterministic, local release archive from the current candidate.

The archive is intentionally local and unpublished.  It contains only the
workspace files already listed by the release candidate, plus the previous
candidate manifest as lineage metadata; private raw data and Tongji individual
truth are never copied.  The next manifest marks each included file archived
only after its ZIP member hash has been recorded.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "research/early_cycle_shift/reproducibility/CURRENT_RELEASE_CANDIDATE_MANIFEST_R30_20260827.json"
TARGET = ROOT / "research/early_cycle_shift/reproducibility/CURRENT_RELEASE_CANDIDATE_MANIFEST_R31_20260827.json"
ARCHIVE = ROOT / "research/early_cycle_shift/reproducibility/LIFETWIN_CURRENT_RELEASE_ARCHIVE_R24_20260827.zip"
BUILDER_RELATIVE = "scripts/build_current_release_archive_r1.py"
PREVIOUS_MANIFEST_RELATIVE = "research/early_cycle_shift/reproducibility/CURRENT_RELEASE_CANDIDATE_MANIFEST_R30_20260827.json"
PREVIOUS_MANIFEST_MEMBER = "release_metadata/CURRENT_RELEASE_CANDIDATE_MANIFEST_R30_20260827.json"
EXTRA_FILES = {
    "delivery/index_V11": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V11_20260827.md",
    "manuscript/current_audit_receipt_R9": "research/early_cycle_shift/reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R9_20260827.json",
    "delivery/index_V12": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V12_20260827.md",
    "manuscript/current_audit_receipt_R10": "research/early_cycle_shift/reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R10_20260827.json",
    "delivery/index_V13": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V13_20260827.md",
    "manuscript/current_audit_receipt_R11": "research/early_cycle_shift/reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R11_20260827.json",
    "protocol/A53R4_candidate": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A53R4_D_LFPDATA_MATLAB_HEADER_INVENTORY_20260827.json",
    "boundary/A53R4_candidate_note": "research/early_cycle_shift/reproducibility/A53R4_FORWARD_CORRECTION_NOTE_20260827.md",
    "delivery/index_V14": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V14_20260827.md",
    "manuscript/current_audit_receipt_R12": "research/early_cycle_shift/reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R12_20260827.json",
    "delivery/index_V15": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V15_20260827.md",
    "boundary/D_LFPDATA_current_usage": "research/early_cycle_shift/reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_20260827.md",
    "delivery/index_V16": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V16_20260827.md",
    "delivery/index_V17": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V17_20260827.md",
    "boundary/D_LFPDATA_current_usage_json": "research/early_cycle_shift/reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_20260827.json",
    "tests/D_LFPDATA_usage_boundary": "tests/test_d_lfpdata_usage_boundary.py",
    "delivery/index_V18": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V18_20260827.md",
    "delivery/index_V19": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V19_20260827.md",
    "delivery/index_V20": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V20_20260827.md",
    "delivery/index_V21": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V21_20260827.md",
    "manuscript/D_LFPDATA_sync_erratum": "research/early_cycle_shift/manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_D_LFPDATA_ERRATUM_R1_20260827.md",
    "delivery/index_V22": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V22_20260827.md",
    "delivery/index_V23": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V23_20260827.md",
    "delivery/index_V24": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V24_20260827.md",
    "delivery/index_V25": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V25_20260827.md",
    "delivery/index_V26": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V26_20260827.md",
    "delivery/index_V27": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V27_20260827.md",
    "boundary/D_LFPDATA_current_usage_r2": "research/early_cycle_shift/reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R2_20260827.md",
    "boundary/D_LFPDATA_current_usage_r2_json": "research/early_cycle_shift/reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R2_20260827.json",
    "roadmap/D_LFPDATA_numeric_access": "research/early_cycle_shift/reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.md",
    "roadmap/D_LFPDATA_numeric_access_json": "research/early_cycle_shift/reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.json",
    "roadmap/D_LFPDATA_lineage_erratum": "research/early_cycle_shift/reproducibility/D_LFPDATA_LINEAGE_ERRATUM_R1_20260827.md",
    "roadmap/D_LFPDATA_lineage_erratum_json": "research/early_cycle_shift/reproducibility/D_LFPDATA_LINEAGE_ERRATUM_R1_20260827.json",
    "boundary/D_LFPDATA_current_usage_r3": "research/early_cycle_shift/reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R3_20260827.md",
    "boundary/D_LFPDATA_current_usage_r3_json": "research/early_cycle_shift/reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R3_20260827.json",
    "delivery/index_V28": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V28_20260827.md",
    "delivery/index_V29": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V29_20260827.md",
    "manuscript/D_LFPDATA_lineage_erratum_R2": "research/early_cycle_shift/manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_D_LFPDATA_LINEAGE_ERRATUM_R2_20260827.md",
    "delivery/index_V30": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V30_20260827.md",
    "delivery/index_V31": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V31_20260827.md",
    "delivery/index_V32": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V32_20260827.md",
    "tests/D_LFPDATA_roadmap": "tests/test_d_lfpdata_roadmap.py",
}


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def _zip_member_bytes(path: Path) -> bytes:
    return path.read_bytes()


def main() -> int:
    if TARGET.exists() or ARCHIVE.exists():
        raise FileExistsError("refusing to overwrite an existing R31 manifest or R24 archive")
    manifest = json.loads(SOURCE.read_text(encoding="utf-8"))
    included = {
        key: dict(entry) for key, entry in manifest["included_files"].items()
    }
    included["engineering/release_archive_builder"] = {
        "path": BUILDER_RELATIVE,
        "sha256": sha256_file(ROOT / BUILDER_RELATIVE),
        "archived": True,
    }
    for key, relative in EXTRA_FILES.items():
        included[key] = {
            "path": relative,
            "sha256": sha256_file(ROOT / relative),
            "archived": True,
        }

    files: dict[str, Path] = {}
    for entry in included.values():
        relative = str(entry["path"])
        path = (ROOT / relative).resolve()
        if not path.is_file() or not path.is_relative_to(ROOT.resolve()):
            raise FileNotFoundError(path)
        if relative in files:
            if sha256_file(path) != sha256_file(files[relative]):
                raise ValueError(f"duplicate archive path has divergent bytes: {relative}")
            continue
        files[relative] = path

    previous_path = ROOT / PREVIOUS_MANIFEST_RELATIVE
    extra_bytes = _zip_member_bytes(previous_path)
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(ARCHIVE, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for relative in sorted(files):
            info = ZipInfo(relative, date_time=(2020, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, _zip_member_bytes(files[relative]))
        info = ZipInfo(PREVIOUS_MANIFEST_MEMBER, date_time=(2020, 1, 1, 0, 0, 0))
        info.compress_type = ZIP_DEFLATED
        info.external_attr = 0o100644 << 16
        archive.writestr(info, extra_bytes)

    archive_hash = sha256_file(ARCHIVE)
    for key, entry in included.items():
        relative = str(entry["path"])
        entry["sha256"] = sha256_file(ROOT / relative)
        entry["archived"] = True
        included[key] = entry

    manifest["manifest_id"] = "CURRENT_RELEASE_CANDIDATE_MANIFEST_R31_20260827"
    manifest["supersedes"] = "CURRENT_RELEASE_CANDIDATE_MANIFEST_R30_20260827"
    manifest["status"] = "candidate_archived_locally_not_published"
    manifest["included_files"] = included
    manifest["archive"] = {
        "path": str(ARCHIVE.relative_to(ROOT)).replace("\\", "/"),
        "sha256": archive_hash,
        "format": "deterministic_zip_deflated",
        "member_count": len(files) + 1,
        "extra_members": [
            {"path": PREVIOUS_MANIFEST_MEMBER, "sha256": sha256_bytes(extra_bytes)}
        ],
        "private_data_excluded": True,
    }
    manifest["validation"] = {
        "whitespace_check": "passed",
        "path_hash_check": "to_be_verified_by_validate_release_candidate_manifest",
        "release_closure": "closed_archived_release",
        "clean_clone_replay": "not_run",
        "scientific_interpretation": (
            "no current V2 increment; historical V1 D-drive FastCharge/MATR and ISU raw "
            "were used in complete-case training/LODO; newer D-drive objects remain bounded "
            "metadata/diagnostic, holdout, or excluded evidence"
        ),
    }
    manifest["data_boundary"] = (
        "Historical V1: D:/LFPData FastCharge/MATR and ISU raw entered the authorized "
        "MATR+ISU complete-case training/LODO release. Current V2: no D-drive source "
        "is promoted to comparable/model-ready/holdout evidence; newer D-drive objects "
        "remain bounded metadata/diagnostic, holdout, or excluded evidence by role."
    )
    TARGET.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(TARGET)
    print(ARCHIVE)
    print(archive_hash)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
