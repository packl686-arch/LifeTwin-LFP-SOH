"""Create A74R10 submission and full manuscript from A74R9 by swapping the
four polished figure paths and absorbing the removed in-figure notes into
the fig3/fig4 captions. All other bytes are unchanged."""

from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "research/early_cycle_shift/manuscript"

FIG1_OLD = "a74r8_assets/fig1_data_flow_a74r8.png"
FIG1_NEW = "a74r10_assets/fig1_data_flow_a74r10.png"
FIG2_OLD = "a74r2_assets/fig2_source_reversal.png"
FIG2_NEW = "a74r10_assets/fig2_source_reversal_a74r10.png"

FIG3_OLD = (
    "![RWTH coverage and same-pair probability metrics over all eight margins. "
    "The dashed line marks margin 0.10, selected after development results were "
    "observed.](a74r2_assets/fig3_rwth_margin_sensitivity.png)"
)
FIG3_NEW = (
    "![RWTH coverage and same-pair probability metrics over all eight margins. "
    "The dashed line marks margin 0.10, selected after development results were "
    "observed. The bottom-right panel re-plots the same eight margins as a "
    "coverage-accuracy trade-off; higher margins select easier accepted pairs, "
    "so the accuracy increase is not model-specific "
    "value-add.](a74r10_assets/fig3_rwth_margin_sensitivity_a74r10.png)"
)

FIG4_OLD = (
    "![Pre-truth commitments keep both outcomes binding: Tongji remains consumed "
    "after its failed gate, while RWTH proceeds to source-specific task scoring "
    "under a later frozen model generation.](a74r9_assets/"
    "fig4_pretruth_commitment_chronology_a74r9.png)"
)
FIG4_NEW = (
    "![Pre-truth commitments keep both outcomes binding: Tongji remains consumed "
    "after its failed gate, while RWTH proceeds to source-specific task scoring "
    "under a later frozen model generation. Predictions preceded truth in both "
    "sequences; the distinct model generations keep the two outcomes procedurally "
    "paired, not head-to-head.](a74r10_assets/"
    "fig4_pretruth_commitment_chronology_a74r10.png)"
)

PAIRS = [
    (FIG1_OLD, FIG1_NEW),
    (FIG2_OLD, FIG2_NEW),
    (FIG3_OLD, FIG3_NEW),
    (FIG4_OLD, FIG4_NEW),
]

JOBS = [
    ("LIFETWIN_JES_SUBMISSION_A74R9_20260829.md", "LIFETWIN_JES_SUBMISSION_A74R10_20260829.md"),
    ("LIFETWIN_JES_FULL_MANUSCRIPT_A74R9_20260829.md", "LIFETWIN_JES_FULL_MANUSCRIPT_A74R10_20260829.md"),
]


def main() -> int:
    for src_name, dst_name in JOBS:
        # Byte-level round-trip preserves the source line endings exactly.
        text = (DIR / src_name).read_bytes().decode("utf-8")
        counts = []
        for old, new in PAIRS:
            n = text.count(old)
            counts.append(n)
            text = text.replace(old, new)
        leftover = [p for p in (FIG1_OLD, FIG2_OLD) if p in text]
        (DIR / dst_name).write_bytes(text.encode("utf-8"))
        print(dst_name, "counts(fig1,fig2,fig3,fig4):", counts, "leftover:", leftover)
        if counts != [1, 1, 1, 1] or leftover:
            print("UNEXPECTED REPLACEMENT COUNT FOR", dst_name)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
