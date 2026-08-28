from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from lifetwin.experiments.early_cycle_authorized_run import (
    prepare_authorized_development_inputs,
    run_authorized_development_lodo,
    run_authorized_h1_h2_analysis,
    run_authorized_robustness,
)


def guard_robustness_output_target(output: Path) -> None:
    """Reject persisted robustness targets before any expensive input read.

    ``robustness_v1`` is an immutable historical result.  The legacy CLI used
    to discover a collision only after loading and scoring a large prepared
    release, which made accidental replays both expensive and ambiguous.  A
    new robustness run must use a new, non-existing output directory.
    """

    target = output.resolve()
    if target.exists():
        if target.name.lower() == "robustness_v1":
            raise FileExistsError(
                "legacy robustness_v1 target already exists; use the canonical "
                "read-only verifier or a new execution version/output directory"
            )
        raise FileExistsError(
            f"robustness output target already exists; refusing to reuse: {target}"
        )


def _common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--workspace-root", type=Path, required=True)
    parser.add_argument("--train-authorization", type=Path, required=True)
    parser.add_argument("--development-release-plan", type=Path, required=True)
    parser.add_argument("--protocol-freeze-record", type=Path, required=True)
    parser.add_argument("--analysis-lock-v2", type=Path, required=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run the frozen authorized early-cycle development stages."
    )
    subparsers = parser.add_subparsers(dest="stage", required=True)
    prepare = subparsers.add_parser("prepare")
    _common(prepare)
    prepare.add_argument("--release-record", type=Path, required=True)
    prepare.add_argument("--output", type=Path, required=True)

    lodo = subparsers.add_parser("lodo")
    _common(lodo)
    lodo.add_argument("--prepared", type=Path, required=True)
    lodo.add_argument("--design-lock", type=Path, required=True)
    lodo.add_argument("--execution-lock", type=Path, required=True)
    lodo.add_argument("--output", type=Path, required=True)

    analysis = subparsers.add_parser("analyze")
    _common(analysis)
    analysis.add_argument("--prepared", type=Path, required=True)
    analysis.add_argument("--lodo", type=Path, required=True)
    analysis.add_argument("--design-lock", type=Path, required=True)
    analysis.add_argument("--execution-lock", type=Path, required=True)
    analysis.add_argument("--output", type=Path, required=True)

    robustness = subparsers.add_parser("robustness")
    _common(robustness)
    robustness.add_argument("--release-record", type=Path, required=True)
    robustness.add_argument("--prepared", type=Path, required=True)
    robustness.add_argument("--lodo", type=Path, required=True)
    robustness.add_argument("--design-lock", type=Path, required=True)
    robustness.add_argument("--execution-lock", type=Path, required=True)
    robustness.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(
            json.dumps(
                {
                    "status": "authorized_stage_preflight_started",
                    "stage": args.stage,
                }
            ),
            flush=True,
        )
        common = {
            "workspace_root": args.workspace_root,
            "train_authorization": args.train_authorization,
            "development_release_plan": args.development_release_plan,
            "protocol_freeze_record": args.protocol_freeze_record,
            "analysis_lock_v2": args.analysis_lock_v2,
        }
        if args.stage == "prepare":
            manifest = prepare_authorized_development_inputs(
                **common,
                release_record=args.release_record,
                output_directory=args.output,
            )
        elif args.stage == "lodo":
            print(
                json.dumps(
                    {
                        "status": "formal_lodo_fit_started",
                        "candidate_models": 7,
                        "model_seeds": 5,
                        "split_seeds": 5,
                        "sealed_holdout_opened": False,
                    }
                ),
                flush=True,
            )
            manifest = run_authorized_development_lodo(
                **common,
                prepared_directory=args.prepared,
                output_directory=args.output,
                design_lock=args.design_lock,
                execution_lock=args.execution_lock,
            )
        elif args.stage == "analyze":
            manifest = run_authorized_h1_h2_analysis(
                **common,
                prepared_directory=args.prepared,
                lodo_directory=args.lodo,
                output_directory=args.output,
                design_lock=args.design_lock,
                execution_lock=args.execution_lock,
            )
        else:
            guard_robustness_output_target(args.output)
            manifest = run_authorized_robustness(
                **common,
                release_record=args.release_record,
                prepared_directory=args.prepared,
                lodo_directory=args.lodo,
                output_directory=args.output,
                design_lock=args.design_lock,
                execution_lock=args.execution_lock,
            )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(
            json.dumps(
                {
                    "status": "failed_closed",
                    "stage": args.stage,
                    "error": str(exc),
                    "sealed_holdout_opened": False,
                },
                ensure_ascii=False,
            ),
            file=sys.stderr,
            flush=True,
        )
        return 1
    print(
        json.dumps(
            {
                "status": "completed",
                "stage": args.stage,
                "manifest_content_sha256": manifest["manifest_content_sha256"],
                "sealed_holdout_opened": False,
            },
            ensure_ascii=False,
        ),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
