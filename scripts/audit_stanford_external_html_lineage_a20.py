from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

from lifetwin.data.stanford_external_html_lineage_a20 import (
    select_external_html_candidates_a20,
)
from lifetwin.data.stanford_publication_lineage_a19 import (
    parse_publication_lineage_a19,
)
from lifetwin.experiments.q1_protocol_v2_a20 import validate_protocol_a20


RUN_ID = "STANFORD_EXTERNAL_HTML_LINEAGE_V2_1_A20_A1"
LANDING_URL = "https://data.matr.io/8/"
LANDING_SHA256 = "e3001d7d4b273700d74f74ab1c84f6e2f5e659e94a7236061b4445fdc0542d2a"
LOCK_PATH = Path(
    "research/early_cycle_shift/q1_protocol_v2/"
    "STANFORD_EXTERNAL_HTML_LINEAGE_IMPLEMENTATION_LOCK_A20_20260824.json"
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
        raise ValueError("A20 implementation-lock identity drifted")
    for relative, expected in lock.get("implementation_sha256", {}).items():
        if _sha256_file(root / relative) != expected:
            raise ValueError(f"A20 implementation drifted: {relative}")
    return {"path": LOCK_PATH.as_posix(), "sha256": _sha256_file(path)}


def _fetch_landing() -> bytes:
    request = Request(LANDING_URL, headers={"User-Agent": "LifeTwin-A20-lineage/1.0"})
    with urlopen(request, timeout=60) as response:
        payload = response.read(5_000_001)
        if int(response.status) != 200 or response.geturl() != LANDING_URL:
            raise ValueError("A20 landing response identity drifted")
    if len(payload) > 5_000_000 or _sha256_bytes(payload) != LANDING_SHA256:
        raise ValueError("A20 landing bytes drifted from A18")
    return payload


def _fetch_candidate(url: str) -> dict[str, object]:
    recorder = _RedirectRecorder()
    opener = build_opener(recorder)
    request = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 LifeTwin-A20-public-lineage-audit/1.0",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    try:
        with opener.open(request, timeout=60) as response:
            content_type = response.headers.get("Content-Type", "")
            receipt: dict[str, object] = {
                "requested_url": url,
                "redirect_hop_count": len(recorder.redirects),
                "final_url": response.geturl(),
                "http_status": int(response.status),
                "content_type": content_type,
            }
            if int(response.status) != 200 or "html" not in content_type.casefold():
                receipt["candidate_status"] = "not_read_non_success_or_non_HTML"
                receipt["response_body_read"] = False
                return receipt
            payload = response.read(10_000_001)
    except HTTPError as exc:
        return {
            "requested_url": url,
            "redirect_hop_count": len(recorder.redirects),
            "final_url": exc.geturl(),
            "http_status": exc.code,
            "content_type": exc.headers.get("Content-Type") if exc.headers else None,
            "candidate_status": "HTTP_error_body_not_read",
            "response_body_read": False,
        }
    except URLError as exc:
        return {
            "requested_url": url,
            "redirect_hop_count": len(recorder.redirects),
            "candidate_status": "transport_error",
            "error_type": type(exc).__name__,
            "response_body_read": False,
        }
    if len(payload) > 10_000_000:
        raise ValueError("A20 candidate HTML exceeded frozen limit")
    receipt["candidate_status"] = "completed_HTML_metadata_parse"
    receipt["response_body_read"] = True
    receipt["response_byte_count"] = len(payload)
    receipt["response_sha256"] = _sha256_bytes(payload)
    receipt["publication_metadata"] = parse_publication_lineage_a19(payload)
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.workspace_root.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError("Stanford A20 output already exists")
    temporary = output.with_name(f"{output.name}.inprogress-{os.getpid()}")
    temporary.mkdir(parents=True)
    protocol = validate_protocol_a20(root)
    lock = _validate_lock(root, protocol["effective_protocol_chain_sha256"])
    try:
        candidates = select_external_html_candidates_a20(_fetch_landing())
        candidate_results = [_fetch_candidate(url) for url in candidates]
        excerpts: list[str] = []
        explicit = False
        for candidate in candidate_results:
            metadata = candidate.get("publication_metadata")
            if not isinstance(metadata, dict):
                continue
            excerpt = metadata.get("aggregate_181_or_186_statement_excerpt")
            if isinstance(excerpt, str) and excerpt:
                excerpts.append(excerpt)
            explicit = explicit or bool(
                metadata.get("explicit_non_outcome_186_to_181_exclusion_explanation")
            )
        words = " ".join(excerpts).split()[:200]
        result = {
            "run_id": RUN_ID,
            "execution_status": "completed",
            "selected_candidate_count": len(candidates),
            "candidate_results": candidate_results,
            "combined_aggregate_181_or_186_excerpt": " ".join(words),
            "combined_excerpt_word_count": len(words),
            "explicit_non_outcome_186_to_181_explanation_found": explicit,
            "first_party_186_to_processed_181_boundary_status": (
                "explicit_non_outcome_explanation_present"
                if explicit
                else "unresolved_processed_selected_181_cell_cohort"
            ),
            "implementation_lock": lock,
            "same_host_or_archive_links_followed": False,
            "links_inside_external_pages_followed": False,
            "local_Stanford_payload_or_numeric_access": False,
            "third_party_split_firewall_persists": True,
            "development_family_count_increment": 0,
            "training_authorized": False,
        }
        result_path = temporary / "stanford_external_html_lineage_audit.json"
        _write_json(result_path, result)
        manifest_path = temporary / "manifest.json"
        _write_json(
            manifest_path,
            {
                "run_id": RUN_ID,
                "protocol_effective_sha256": protocol["effective_protocol_chain_sha256"],
                "implementation_lock_sha256": lock["sha256"],
                "result_sha256": _sha256_file(result_path),
                "same_host_archive_or_nested_link_follow": False,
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
                "same_host_archive_or_nested_link_follow": False,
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
