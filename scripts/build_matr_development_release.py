from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from lifetwin.data.matr_development_release import (
    build_matr_development_release,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build the frozen MATR development prefix/label package. Source "
            "access fails closed unless an exact TRAIN_AUTHORIZATION exists."
        )
    )
    parser.add_argument("source_directory", type=Path)
    parser.add_argument("output_directory", type=Path)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--train-authorization", type=Path, required=True)
    parser.add_argument("--source-snapshot", type=Path, required=True)
    parser.add_argument("--qualification-summary", type=Path, required=True)
    parser.add_argument("--qualification-rule", type=Path, required=True)
    parser.add_argument("--assignment", type=Path, required=True)
    args = parser.parse_args()
    try:
        manifest = build_matr_development_release(
            args.source_directory,
            args.output_directory,
            plan_artifact=args.plan,
            train_authorization_artifact=args.train_authorization,
            source_snapshot_artifact=args.source_snapshot,
            qualification_summary_artifact=args.qualification_summary,
            qualification_rule_artifact=args.qualification_rule,
            assignment_artifact=args.assignment,
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(
            json.dumps(
                {
                    "status": "failed_closed",
                    "error": str(exc),
                    "source_release_written": False,
                    "model_training_performed": False,
                    "holdout_input_opened": False,
                },
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 1
    print(
        json.dumps(
            {
                "status": "development_release_written",
                "package_id": manifest["package_id"],
                "manifest_content_sha256": manifest[
                    "manifest_content_sha256"
                ],
                "model_training_performed": False,
                "holdout_input_opened": False,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
