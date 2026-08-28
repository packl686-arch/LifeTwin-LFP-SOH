from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

from lifetwin.data.stanford_publication_lineage_a19 import (
    parse_publication_lineage_a19,
    select_unique_doi_link_a19,
)
from lifetwin.experiments.q1_protocol_v2_a19 import validate_protocol_a19


RUN_ID = "STANFORD_FIRST_PARTY_DOI_LINEAGE_V2_1_A19_A1"
LANDING_URL = "https://data.matr.io/8/"
LANDING_SHA256 = "e3001d7d4b273700d74f74ab1c84f6e2f5e659e94a7236061b4445fdc0542d2a"
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_FIRST_PARTY_DOI_LINEAGE_IMPLEMENTATION_LOCK_A19_20260824.json"
)


class _RedirectRecorder(HTTPRedirectHandler):
    def __init__(self) -> None:
        super().__init__()
        self.redirects: list[str] = []

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        self.redirects.append(new_url)
        return super().redirect_request(request, file_pointer, code, message, headers, new_url)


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
        raise ValueError("A19 implementation-lock identity drifted")
    for relative, expected in lock.get("implementation_sha256", {}).items():
        if _sha256_file(root / relative) != expected:
            raise ValueError(f"A19 implementation drifted: {relative}")
    return {"path": LOCK_PATH.as_posix(), "sha256": _sha256_file(path)}


def _fetch_landing() -> bytes:
    request = Request(LANDING_URL, headers={"User-Agent": "LifeTwin-A19-lineage/1.0"})
    with urlopen(request, timeout=60) as response:
        payload = response.read(5_000_001)
        if int(response.status) != 200 or response.geturl() != LANDING_URL:
            raise ValueError("A19 landing response identity drifted")
    if len(payload) > 5_000_000 or _sha256_bytes(payload) != LANDING_SHA256:
        raise ValueError("A19 landing bytes drifted from A18")
    return payload


def _fetch_publication(doi_url: str) -> tuple[bytes, dict[str, object]]:
    recorder = _RedirectRecorder()
    opener = build_opener(recorder)
    request = Request(
        doi_url,
        headers={
            "User-Agent": "Mozilla/5.0 LifeTwin-A19-public-lineage-audit/1.0",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    with opener.open(request, timeout=60) as response:
        payload = response.read(10_000_001)
        content_type = response.headers.get("Content-Type", "")
        receipt = {
            "DOI_url": doi_url,
            "redirect_hop_count": len(recorder.redirects),
            "final_publication_url": response.geturl(),
            "http_status": int(response.status),
            "content_type": content_type,
        }
    if receipt["http_status"] != 200 or "html" not in content_type.casefold():
        raise ValueError("A19 final publication response is not successful HTML")
    if len(payload) > 10_000_000:
        raise ValueError("A19 publication HTML exceeded frozen limit")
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
        raise FileExistsError("Stanford A19 output already exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    temporary.mkdir(parents=True)
    protocol = validate_protocol_a19(root)
    lock = _validate_lock(root, protocol["effective_protocol_chain_sha256"])
    try:
        landing = _fetch_landing()
        doi_url = select_unique_doi_link_a19(landing)
        publication, response_receipt = _fetch_publication(doi_url)
        audit = parse_publication_lineage_a19(publication)
        boundary = (
            "explicit_non_outcome_explanation_present"
            if audit["explicit_non_outcome_186_to_181_exclusion_explanation"]
            else "unresolved_processed_selected_181_cell_cohort"
        )
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "publication_response_receipt": response_receipt,
            "publication_lineage_audit": audit,
            "implementation_lock": lock,
            "first_party_186_to_processed_181_boundary_status": boundary,
            "non_DOI_links_followed": False,
            "PDF_supplement_archive_API_or_dataset_payload_fetched": False,
            "local_Stanford_archives_or_members_opened": False,
            "payload_schema_numeric_outcome_or_support_access": False,
            "third_party_split_firewall_persists": True,
            "development_family_count_increment": 0,
            "training_authorized": False,
        }
        result_path = temporary / "stanford_publication_lineage_audit.json"
        _write_json(result_path, result)
        manifest_path = temporary / "manifest.json"
        _write_json(
            manifest_path,
            {
                "run_id": RUN_ID,
                "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
                "implementation_lock_sha256": lock["sha256"],
                "result_sha256": _sha256_file(result_path),
                "PDF_supplement_payload_access": False,
                "local_payload_or_numeric_access": False,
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
                "PDF_supplement_payload_access": False,
                "local_payload_or_numeric_access": False,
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
