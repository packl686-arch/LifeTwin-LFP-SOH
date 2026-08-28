from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from lifetwin.data.stanford_first_party_landing_a18 import (
    audit_stanford_first_party_landing_a18,
)
from lifetwin.experiments.q1_protocol_v2_a18 import validate_protocol_a18


RUN_ID = "STANFORD_FIRST_PARTY_LANDING_DISCOVERY_V2_1_A18_A1"
URL = "https://data.matr.io/8/"
MAXIMUM_BYTES = 5_000_000
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_FIRST_PARTY_LANDING_IMPLEMENTATION_LOCK_A18_20260824.json"
)


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _validate_lock(root: Path, protocol_hash: str) -> dict[str, str]:
    path = root / LOCK_PATH
    lock = json.loads(path.read_text(encoding="utf-8"))
    if lock.get("run_id") != RUN_ID or lock.get("protocol_effective_sha256") != protocol_hash:
        raise ValueError("A18 implementation-lock identity drifted")
    for relative, expected in lock.get("implementation_sha256", {}).items():
        if _sha256_file(root / relative) != expected:
            raise ValueError(f"A18 implementation drifted: {relative}")
    return {"path": LOCK_PATH.as_posix(), "sha256": _sha256_file(path)}


def _fetch() -> tuple[bytes, dict[str, object]]:
    request = Request(URL, headers={"User-Agent": "LifeTwin-A18-lineage-audit/1.0"})
    with urlopen(request, timeout=60) as response:
        payload = response.read(MAXIMUM_BYTES + 1)
        receipt = {
            "requested_url": URL,
            "http_status": int(response.status),
            "final_url": response.geturl(),
            "content_type": response.headers.get("Content-Type"),
        }
    if receipt["http_status"] != 200 or receipt["final_url"] != URL:
        raise ValueError("A18 exact landing-page response identity drifted")
    if len(payload) > MAXIMUM_BYTES:
        raise ValueError("A18 landing response exceeded frozen limit")
    receipt["response_byte_count"] = len(payload)
    receipt["response_sha256"] = _sha256_bytes(payload)
    return payload, receipt


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("Stanford A18 output already exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    temporary.mkdir(parents=True)
    protocol = validate_protocol_a18(root)
    lock = _validate_lock(root, protocol["effective_protocol_chain_sha256"])
    try:
        payload, response_receipt = _fetch()
        audit = audit_stanford_first_party_landing_a18(payload)
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "response_receipt": response_receipt,
            "landing_page_audit": audit,
            "implementation_lock": lock,
            "hyperlinks_followed": False,
            "local_Stanford_archives_or_members_opened": False,
            "payload_schema_numeric_outcome_or_support_access": False,
            "third_party_split_future_role": "processed_wrapper_provenance_only",
            "first_party_186_to_processed_181_boundary_status": "unresolved",
            "development_family_count_increment": 0,
            "training_authorized": False,
        }
        result_path = temporary / "stanford_first_party_landing_audit.json"
        _write_json(result_path, result)
        manifest_path = temporary / "manifest.json"
        _write_json(
            manifest_path,
            {
                "run_id": RUN_ID,
                "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
                "implementation_lock_sha256": lock["sha256"],
                "result_sha256": _sha256_file(result_path),
                "hyperlinks_followed": False,
                "payload_or_numeric_access": False,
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
                "hyperlinks_followed": False,
                "payload_or_numeric_access": False,
                "source_count_increment": 0,
                "training_authorized": False,
            },
        )
        temporary.replace(output)
        raise
    temporary.replace(output)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
