from __future__ import annotations

from pathlib import Path

from lifetwin.experiments.a44_source_comparability_audit import run


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    print(run(workspace_root=root, output_root=root / "research/early_cycle_shift/q1_v2_outputs"))
