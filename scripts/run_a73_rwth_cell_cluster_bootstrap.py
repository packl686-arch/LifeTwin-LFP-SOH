from __future__ import annotations

import argparse
import json
from pathlib import Path

from lifetwin.experiments.a73_rwth_cell_cluster_bootstrap import load_identifiable_pairs, run_bootstrap


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--score-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--replicates", type=int, default=5000)
    parser.add_argument("--seed", type=int, default=20260828)
    args = parser.parse_args()
    cells, pairs = load_identifiable_pairs(args.score_dir / "rwth_accepted_pair_truth_and_scores.jsonl")
    result = run_bootstrap(cells, pairs, replicates=args.replicates, seed=args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": "completed_exploratory", "cells": len(cells), "pairs": len(pairs), "output": str(args.output)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
