from __future__ import annotations

import argparse
from pathlib import Path


REPLACEMENTS = (
    (
        "# When Selective Battery Lifetime Prediction Fails under Complete Dataset Shift: A Leakage-Controlled and Auditable Development Benchmark",
        "# When Selective Battery Lifetime Prediction Fails under Complete Dataset Shift: A Leakage-Controlled Two-Source Development Audit",
    ),
    ("**Full manuscript:** Version 1", "**Full manuscript:** Version 2"),
    (
        "**Evidence role:** Development-only retrospective benchmark; not external confirmation",
        "**Evidence role:** Two-source exploratory development audit; not external confirmation",
    ),
    (
        "- Hash-linked failures preserved an untouched candidate holdout.",
        "- Identifiability gates exposed tie-driven pseudo-stability before confirmation.",
    ),
    (
        "We developed a leakage-controlled, leave-one-source-family-out benchmark to test point prediction, prediction intervals, and abstention under this stronger shift.",
        "We conducted a leakage-controlled, leave-one-source-family-out development audit of point prediction, prediction intervals, and abstention under this stronger shift.",
    ),
    (
        "the latter paired 95% bootstrap interval was [0.0107, 0.0850].",
        "the latter paired 95% interval was [0.0107, 0.0850] under conditional cell resampling within the two observed campaigns.",
    ),
    (
        "as auditable failure modes that prospective cross-dataset battery benchmarks should test before confirmation.",
        "as failure modes that larger prospective cross-dataset battery studies should test before confirmation.",
    ),
    (
        "We therefore designed an evidence-first development benchmark with four aims.",
        "We therefore conducted an evidence-first two-source development audit with four aims.",
    ),
    (
        "We therefore treat the analysis as a diagnostic development benchmark, not as evidence of chemistry-invariant generalization.",
        "We therefore treat the analysis as an exploratory two-source development audit, not as evidence of chemistry-invariant generalization.",
    ),
    (
        "Physical cells were resampled within campaign in 2,000 paired bootstrap replicates, with the same resamples reused across methods and model seeds.",
        "Physical cells were resampled within campaign in 2,000 paired bootstrap replicates, with the same resamples reused across methods and model seeds. These intervals condition on the two observed campaigns and on the completed development selection; they are not source-population inference.",
    ),
    (
        "The paired 95% bootstrap interval was [-0.0211, +0.0944] for AURC difference and [+0.0107, +0.0850] for 80%-coverage risk difference.",
        "The paired 95% bootstrap interval was [-0.0211, +0.0944] for AURC difference and [+0.0107, +0.0850] for 80%-coverage risk difference. These are conditional cell-level intervals within the two observed campaigns after configuration selection, not uncertainty intervals over future source families.",
    ),
    (
        "This contribution should be described as a benchmark and failure-mode analysis, not as algorithmic superiority.",
        "This contribution should be described as a two-source development audit and failure-mode analysis, not as algorithmic superiority or a mature multi-source benchmark.",
    ),
    (
        "A leakage-controlled two-family development benchmark showed that selective early-cycle battery lifetime prediction can fail before its average metrics reveal the problem.",
        "A leakage-controlled two-family development audit showed that selective early-cycle battery lifetime prediction can fail before its average metrics reveal the problem.",
    ),
    (
        "The analysis code, frozen protocol records, machine-readable aggregate reports, figure data, and failure logs are being organized for a reproducibility package. Raw public battery data are not redistributed in the manuscript repository; users will be directed to the original providers and must reproduce the source-specific qualification steps. The untouched Tongji candidate package was not opened or scored in the present analysis. Exact public-release paths and repository revision will be inserted after the Week 19 reproducibility audit.",
        "A local hash-only candidate inventory now covers the manuscript, protocols, aggregate reports, plot-ready figure data, selected source code, tests, and environment declarations. The inventory is governed by `research/early_cycle_shift/reproducibility/PAPER_RELEASE_POLICY_V1_20260823.json` and documented in `research/early_cycle_shift/reproducibility/PUBLIC_REPRODUCIBILITY_README_V0_20260823.md`. It has not been published, has no DOI, and has not yet passed an independent clean-clone rebuild. Raw public battery data and individual-level derived rows are not redistributed in this candidate; users must obtain source data from the original providers and rerun source-specific qualification under applicable terms. The untouched Tongji candidate package was not opened or scored. A citable revision and archive DOI must replace this draft statement before submission.",
    ),
)


def revise(text: str) -> str:
    revised = text
    for old, new in REPLACEMENTS:
        count = revised.count(old)
        if count != 1:
            raise ValueError(f"expected exactly one replacement target, found {count}: {old}")
        revised = revised.replace(old, new)
    return revised


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Apply the deterministic Week 19 evidence-boundary revision."
    )
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source = args.input.read_text(encoding="utf-8")
    output = revise(source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(output, encoding="utf-8", newline="\n")
    print(f"revised={args.output}")
    print(f"replacement_count={len(REPLACEMENTS)}")


if __name__ == "__main__":
    main()
