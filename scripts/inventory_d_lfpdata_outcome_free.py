"""Metadata-only inventory of D:/LFPData; never opens payload bytes."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from collections import Counter
from pathlib import Path


ROOT = Path("D:/LFPData")
OUT = Path("research/early_cycle_shift/reproducibility/D_LFPDATA_OUTCOME_FREE_INVENTORY_V0_20260826.json")
EXCLUDED_PREFIXES = {"_lifetwin_"}


def iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).astimezone().isoformat()


def main() -> int:
    if not ROOT.is_dir():
        raise SystemExit(f"missing source root: {ROOT}")
    entries = []
    for child in sorted(ROOT.iterdir(), key=lambda p: p.name.casefold()):
        if child.is_dir():
            file_count = 0
            byte_count = 0
            extensions: Counter[str] = Counter()
            latest_mtime = child.stat().st_mtime
            nested_dir_count = 0
            for current, dirs, files in os.walk(child):
                nested_dir_count += len(dirs)
                for name in files:
                    path = Path(current) / name
                    try:
                        info = path.stat()
                    except OSError:
                        continue
                    file_count += 1
                    byte_count += int(info.st_size)
                    extensions[path.suffix.casefold() or "<none>"] += 1
                    latest_mtime = max(latest_mtime, info.st_mtime)
            entries.append({
                "name": child.name,
                "role": "project_scratch_or_custody" if child.name.startswith("_lifetwin_") or child.name in {"LifeTwin_process_custody"} else "source_candidate_unassessed",
                "file_count": file_count,
                "nested_directory_count": nested_dir_count,
                "byte_count": byte_count,
                "extension_counts": dict(sorted(extensions.items())),
                "latest_mtime": iso(latest_mtime),
                "payload_bytes_opened": False,
                "scientific_qualification_evaluated": False,
            })
        elif child.is_file():
            entries.append({
                "name": child.name,
                "role": "root_file_unassessed",
                "file_count": 1,
                "nested_directory_count": 0,
                "byte_count": int(child.stat().st_size),
                "extension_counts": {child.suffix.casefold() or "<none>": 1},
                "latest_mtime": iso(child.stat().st_mtime),
                "payload_bytes_opened": False,
                "scientific_qualification_evaluated": False,
            })
    payload = {
        "schema_version": "lifetwin.d_lfpdata.outcome_free_inventory.v0.1",
        "status": "metadata_only_inventory_not_scientific_result",
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(),
        "root": "D:/LFPData",
        "scan_contract": {
            "directory_names_read": True,
            "file_stat_metadata_read": True,
            "payload_bytes_opened": False,
            "capacity_or_lifetime_values_read": False,
            "individual_labels_read": False,
            "source_family_qualification_performed": False,
            "model_training_performed": False,
        },
        "entries": entries,
        "next_step": "freeze a dated source-specific protocol only after identity, measurement construct, endpoint and license audits",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUT), "entry_count": len(entries), "source_candidate_count": sum(item["role"] == "source_candidate_unassessed" for item in entries)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
