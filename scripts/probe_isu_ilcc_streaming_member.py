from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import zipfile

import ijson

from lifetwin.data.integrity import canonical_json_sha256
from lifetwin.data.isu_ilcc_archive_inventory import (
    load_archive_snapshot,
    verify_archive_snapshot,
)
from lifetwin.data.isu_ilcc_member_probe import (
    ISU_ILCC_STREAMING_ACCESS_RULE_FILE_SHA256,
    probe_smallest_paired_member,
)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_inventory(path: Path) -> dict[str, object]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("schema_version") != "lifetwin.isu_ilcc_archive_inventory.v0.2":
        raise ValueError("streaming probe requires the V1/v0.2 archive inventory")
    content_hash = payload.get("inventory_content_sha256")
    content = {
        key: value
        for key, value in payload.items()
        if key != "inventory_content_sha256"
    }
    if canonical_json_sha256(content) != content_hash:
        raise ValueError("archive inventory content hash mismatch")
    if payload.get("pair_conservation", {}).get("identity_gate_passed") is not True:
        raise ValueError("archive identity gate did not pass")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Run one deterministic bounded-memory ISU-ILCC raw member pair "
            "probe without exporting identity, trajectory, or outcome"
        )
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("streaming_rule", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"refusing to overwrite existing artifact: {args.output}")

    rule_file_hash = _sha256_file(args.streaming_rule)
    if rule_file_hash != ISU_ILCC_STREAMING_ACCESS_RULE_FILE_SHA256:
        raise ValueError("frozen streaming access rule bytes changed")
    rule = json.loads(args.streaming_rule.read_text(encoding="utf-8"))
    inventory = _load_inventory(args.inventory)
    if _sha256_file(args.inventory) != rule["upstream_gates"][
        "inventory_v1_file_sha256"
    ]:
        raise ValueError("streaming rule points to a different inventory file")
    if inventory["inventory_content_sha256"] != rule["upstream_gates"][
        "inventory_v1_content_sha256"
    ]:
        raise ValueError("streaming rule points to a different inventory content")
    if ijson.__version__ != "3.5.1":
        raise ValueError("unexpected ijson version")

    snapshot = load_archive_snapshot(args.snapshot)
    verified = verify_archive_snapshot(args.root, snapshot)
    with (
        zipfile.ZipFile(verified["Cycling_json.zip"], mode="r") as cycling_archive,
        zipfile.ZipFile(verified["RPT_json.zip"], mode="r") as rpt_archive,
    ):
        probe = probe_smallest_paired_member(
            cycling_archive,
            rpt_archive,
            raw_chunk_size=int(
                rule["streaming_implementation"]["raw_chunk_size_bytes"]
            ),
            max_projected_bytes=int(
                rule["streaming_implementation"][
                    "maximum_selected_projection_bytes_per_member"
                ]
            ),
        )

    payload = {
        "schema_version": "lifetwin.isu_ilcc_streaming_member_probe.v0.1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(
            timespec="milliseconds"
        ).replace("+00:00", "Z"),
        "campaign_id": snapshot["campaign_id"],
        "snapshot_id": snapshot["snapshot_id"],
        "streaming_rule_id": rule["rule_id"],
        "streaming_rule_file_sha256": rule_file_hash,
        "archive_inventory_content_sha256": inventory[
            "inventory_content_sha256"
        ],
        "ijson_version": ijson.__version__,
        "probe": probe,
        "assertions": {
            "snapshot_reverified_before_member_access": True,
            "one_deterministic_pair_only": True,
            "all_opened_members_drained_to_eof": True,
            "member_extracted_to_disk": False,
            "individual_identity_exported": False,
            "individual_capacity_l80_or_followup_exported": False,
            "supplemental_m_opened": False,
            "downloaded_code_executed": False,
            "model_training_performed": False,
            "training_authorized": False,
        },
        "status": "streaming_probe_passed_not_a_qualification_result",
    }
    report = {**payload, "probe_content_sha256": canonical_json_sha256(payload)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
