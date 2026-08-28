from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from lifetwin.data.stanford_public_crosswalk_a17 import (
    audit_stanford_public_crosswalk_a17,
)
from lifetwin.experiments.q1_protocol_v2_a17 import validate_protocol_a17


RUN_ID = "STANFORD_PUBLIC_IDENTITY_CROSSWALK_V2_1_A17_A1"
TREE_URL = (
    "https://api.github.com/repos/Ruifeng-Tan/BatteryLife/git/trees/"
    "3b17bb53202e10711deae0448c91f84144bb3dd9?recursive=1"
)
SOURCE_URL = (
    "https://raw.githubusercontent.com/Ruifeng-Tan/BatteryLife/"
    "3b17bb53202e10711deae0448c91f84144bb3dd9/aging_conditions.py"
)
PRIMARY_PATH = Path(
    "D:/LFPData/_lifetwin_custody/"
    "STANFORD_181_PROCESSED_ACQUISITION_V2_1_A14_A1/Stanford_2.zip"
)
REFERENCE_PATH = Path("D:/LFPData/BatteryLife_v11_Stanford_processed/Stanford.zip")
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_PUBLIC_IDENTITY_CROSSWALK_IMPLEMENTATION_LOCK_A17_20260824.json"
)


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _fetch_exact(url: str, maximum_bytes: int) -> tuple[bytes, dict[str, object]]:
    request = Request(url, headers={"User-Agent": "LifeTwin-A17-audit/1.0"})
    with urlopen(request, timeout=60) as response:
        status = int(response.status)
        final_url = response.geturl()
        if status != 200 or final_url != url:
            raise ValueError("A17 public source response identity drifted")
        payload = response.read(maximum_bytes + 1)
    if len(payload) > maximum_bytes:
        raise ValueError("A17 public source response exceeded frozen safety limit")
    return payload, {
        "requested_url": url,
        "http_status": status,
        "final_url": final_url,
        "response_byte_count": len(payload),
        "response_sha256": _sha256_bytes(payload),
    }


def _validate_lock(root: Path, protocol_hash: str) -> dict[str, str]:
    path = root / LOCK_PATH
    lock = json.loads(path.read_text(encoding="utf-8"))
    if lock.get("run_id") != RUN_ID:
        raise ValueError("A17 implementation-lock run ID drifted")
    if lock.get("protocol_effective_sha256") != protocol_hash:
        raise ValueError("A17 implementation-lock protocol hash drifted")
    for relative_path, expected in lock.get("implementation_sha256", {}).items():
        if _sha256_file(root / relative_path) != expected:
            raise ValueError(f"A17 implementation drifted: {relative_path}")
    return {"path": LOCK_PATH.as_posix(), "sha256": _sha256_file(path)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("Stanford A17 output already exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    temporary.mkdir(parents=True)
    protocol = validate_protocol_a17(root)
    lock = _validate_lock(root, protocol["effective_protocol_chain_sha256"])
    try:
        tree_payload, tree_receipt = _fetch_exact(TREE_URL, 20 * 1024 * 1024)
        source_payload, source_receipt = _fetch_exact(SOURCE_URL, 5 * 1024 * 1024)
        audit = audit_stanford_public_crosswalk_a17(
            tree_payload=tree_payload,
            aging_conditions_source=source_payload,
            primary_181_archive=PRIMARY_PATH,
            reference_41_archive=REFERENCE_PATH,
        )
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "public_response_receipts": {
                "pinned_git_tree": tree_receipt,
                "pinned_aging_conditions_source": source_receipt,
            },
            "crosswalk_audit": audit,
            "implementation_lock": lock,
            "A16_failure_immutable": True,
            "individual_public_filenames_local_member_paths_or_tokens_exported": False,
            "additional_blobs_or_dataset_payloads_fetched": False,
            "member_payloads_or_pickle_opcodes_read": False,
            "numeric_or_outcome_values_seen": False,
            "development_family_count_increment": 0,
            "training_authorized": False,
        }
        result_path = temporary / "stanford_public_identity_crosswalk_audit.json"
        _write_json(result_path, result)
        manifest_path = temporary / "manifest.json"
        _write_json(
            manifest_path,
            {
                "run_id": RUN_ID,
                "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
                "implementation_lock_sha256": lock["sha256"],
                "result_sha256": _sha256_file(result_path),
                "A16_failure_immutable": True,
                "additional_blobs_or_dataset_payloads_fetched": False,
                "individual_names_paths_or_tokens_exported": False,
                "member_payloads_or_numeric_values_seen": False,
                "source_count_increment": 0,
                "completion_marker_written_last": True,
            },
        )
        _write_json(
            temporary / "COMPLETE.json",
            {
                "run_id": RUN_ID,
                "computation_status": "completed",
                "result_sha256": _sha256_file(result_path),
                "manifest_sha256": _sha256_file(manifest_path),
                "completion_marker_written_last": True,
            },
        )
    except Exception as exc:
        _write_json(
            temporary / "FAILED.json",
            {
                "run_id": RUN_ID,
                "computation_status": "failed",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "additional_blobs_or_dataset_payloads_fetched": False,
                "individual_names_paths_or_tokens_exported": False,
                "member_payloads_or_numeric_values_seen": False,
                "source_count_increment": 0,
                "training_authorized": False,
            },
        )
        temporary.replace(output)
        raise
    temporary.replace(output)
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
