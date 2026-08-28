"""Build an append-only, hash-correct current release-candidate inventory.

The inventory deliberately remains an unpublished candidate while the working
tree contains untracked research files. It records byte integrity and the
scientific boundary without treating either as a clean-clone release.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "research/early_cycle_shift/reproducibility/CURRENT_RELEASE_CANDIDATE_MANIFEST_R6_20260826.json"
TARGET = ROOT / "research/early_cycle_shift/reproducibility/CURRENT_RELEASE_CANDIDATE_MANIFEST_R7_20260826.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


EXTRA_FILES = {
    "boundary/robustness_failure_pointer": "research/early_cycle_shift/reproducibility/FORMAL_ROBUSTNESS_REPLAY_FAILURE_CURRENT_POINTER.json",
    "boundary/robustness_failure_receipt": "research/early_cycle_shift/reproducibility/FORMAL_ROBUSTNESS_REPLAY_FAILURE_R2_20260826.json",
    "boundary/robustness_failure_note": "research/early_cycle_shift/reproducibility/FORMAL_ROBUSTNESS_REPLAY_FAILURE_R2_20260826.md",
    "protocol/A53R3_candidate": "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A53R3_D_LFPDATA_MATLAB_HEADER_INVENTORY_20260826.json",
    "boundary/A53R3_candidate_note": "research/early_cycle_shift/reproducibility/A53R3_FORWARD_CORRECTION_NOTE_20260826.md",
    "code/A53_header_runner": "src/lifetwin/experiments/matlab_mat_header_inventory_a53.py",
    "tests/A53_header_contract": "tests/test_matlab_mat_header_inventory_a53.py",
    "code/legacy_robustness_guard": "scripts/run_authorized_early_cycle_development.py",
    "tests/legacy_robustness_guard": "tests/test_early_cycle_authorized_run.py",
    "boundary/D_LFPData_current": "research/early_cycle_shift/reproducibility/D_LFPDATA_USAGE_BOUNDARY_A52_A53R2_20260826.md",
    "manuscript/current_audit_updated": "research/early_cycle_shift/manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md",
    "delivery/index_V10": "research/early_cycle_shift/FINAL_DELIVERABLES_INDEX_V10_20260826.md",
    "manuscript/current_audit_receipt_R8": "research/early_cycle_shift/reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R8_20260826.json",
}


def main() -> int:
    if TARGET.exists():
        raise FileExistsError(f"refusing to overwrite {TARGET}")
    manifest = json.loads(SOURCE.read_text(encoding="utf-8"))
    manifest["manifest_id"] = "CURRENT_RELEASE_CANDIDATE_MANIFEST_R7_20260826"
    manifest["supersedes"] = "CURRENT_RELEASE_CANDIDATE_MANIFEST_R6_20260826"
    manifest["status"] = "candidate_not_published"
    manifest["included_files"] = dict(manifest["included_files"])

    for key, entry in manifest["included_files"].items():
        path = ROOT / str(entry["path"])
        if not path.is_file():
            raise FileNotFoundError(path)
        updated = dict(entry)
        updated["sha256"] = sha256(path)
        updated["archived"] = False
        manifest["included_files"][key] = updated

    for key, relative in EXTRA_FILES.items():
        path = ROOT / relative
        if not path.is_file():
            raise FileNotFoundError(path)
        manifest["included_files"][key] = {
            "path": relative,
            "sha256": sha256(path),
            "archived": False,
        }

    manifest["validation"] = {
        "whitespace_check": "passed",
        "path_hash_check": "to_be_verified_by_validate_release_candidate_manifest",
        "release_closure": "open_untracked_or_unarchived",
        "clean_clone_replay": "not_run",
        "scientific_interpretation": "no_increment; D-drive metadata-only and source-within exploratory evidence only",
    }
    manifest["data_boundary"] = (
        "D:/LFPData was used only for bounded metadata/diagnostic screens; no D-drive "
        "object is promoted to current model-ready or holdout evidence."
    )
    TARGET.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(TARGET)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
