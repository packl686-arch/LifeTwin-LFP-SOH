from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research" / "early_cycle_shift"
OUT = RESEARCH / "reproducibility"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    result = OUT / "A73_RWTH_CELL_CLUSTER_BOOTSTRAP_20260828.json"
    protocol = RESEARCH / "q1_protocol_v2" / "PROTOCOL_V2_1_AMENDMENT_A73_RWTH_CELL_CLUSTER_BOOTSTRAP_20260828.json"
    pair = RESEARCH / "q1_v2_outputs" / "rwth_a72r2" / "rwth_accepted_pair_truth_and_scores.jsonl"
    endpoint = RESEARCH / "q1_v2_outputs" / "rwth_a72r2" / "rwth_endpoint_ledger.jsonl"
    code = ROOT / "src" / "lifetwin" / "experiments" / "a73_rwth_cell_cluster_bootstrap.py"
    test = ROOT / "tests" / "test_a73_rwth_cell_cluster_bootstrap.py"
    result_data = json.loads(result.read_text(encoding="utf-8"))
    receipt = {
        "schema_version": "lifetwin.a73.rwth_cell_cluster_bootstrap.receipt.v1",
        "status": "completed_exploratory_supplementary",
        "protocol_id": result_data["protocol_id"],
        "command": "scripts/run_a73_rwth_cell_cluster_bootstrap.py --score-dir research/early_cycle_shift/q1_v2_outputs/rwth_a72r2 --output research/early_cycle_shift/reproducibility/A73_RWTH_CELL_CLUSTER_BOOTSTRAP_20260828.json --replicates 5000 --seed 20260828",
        "exit_code": 0,
        "python": sys.version,
        "platform": platform.platform(),
        "inputs": {
            "protocol_sha256": sha(protocol),
            "pair_file_sha256": sha(pair),
            "endpoint_file_sha256": sha(endpoint),
            "implementation_sha256": sha(code),
            "test_sha256": sha(test),
        },
        "output": {
            "path": "research/early_cycle_shift/reproducibility/A73_RWTH_CELL_CLUSTER_BOOTSTRAP_20260828.json",
            "sha256": sha(result),
            "cell_count": result_data["cell_count"],
            "identifiable_pair_count": result_data["identifiable_pair_count"],
            "replicates_requested": result_data["replicates_requested"],
            "replicates_non_degenerate": result_data["replicates_non_degenerate"],
        },
        "scientific_boundary": result_data["interpretation"],
        "model_or_holdout_mutation": False,
    }
    receipt_path = OUT / "A73_RWTH_CELL_CLUSTER_BOOTSTRAP_RECEIPT_20260828.json"
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": "receipt_written", "sha256": sha(receipt_path)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
