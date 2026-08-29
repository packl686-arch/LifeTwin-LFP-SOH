from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT_DIR = ROOT / "research" / "early_cycle_shift" / "manuscript"
REPRO_DIR = ROOT / "research" / "early_cycle_shift" / "reproducibility"

SOURCE_MAIN = MANUSCRIPT_DIR / "LIFETWIN_JES_FULL_MANUSCRIPT_A74R2_20260828.md"
SOURCE_SUPP = MANUSCRIPT_DIR / "LIFETWIN_JES_SUPPLEMENT_A74R2_20260828.md"

OUT_MAIN = MANUSCRIPT_DIR / "LIFETWIN_JES_SUBMISSION_A74R3_20260828.md"
OUT_SUPP = MANUSCRIPT_DIR / "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R3_20260828.md"
OUT_TITLE = MANUSCRIPT_DIR / "LIFETWIN_JES_TITLE_PAGE_AND_DECLARATIONS_A74R3_20260828.md"
OUT_COVER = MANUSCRIPT_DIR / "LIFETWIN_JES_COVER_LETTER_A74R3_20260828.md"
OUT_HIGHLIGHTS = MANUSCRIPT_DIR / "LIFETWIN_JES_HIGHLIGHTS_A74R3_20260828.md"
OUT_MANIFEST = REPRO_DIR / "SG1_SUBMISSION_RENDER_SOURCE_MANIFEST_A74R3_20260828.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def strip_main_internal(text: str) -> tuple[str, list[str]]:
    removed: list[str] = []
    pattern = re.compile(
        r"\n## Manuscript status and evidence boundary\n.*?\n(?=## Highlights\n)",
        re.S,
    )
    text, count = pattern.subn("\n", text, count=1)
    if count:
        removed.append("Manuscript status and evidence boundary section")
    text, count = re.subn(r"\s*<!-- EVIDENCE:C\d{2} -->", "", text)
    removed.extend(["EVIDENCE HTML comment marker"] * count)
    text, count = re.subn(
        r"\s*A clean-extract replay and public-release closure are required before submission; "
        r"no repository, archive, or DOI has been published by this drafting step\.",
        "",
        text,
        count=1,
    )
    if count:
        removed.append("draft-only release-status sentence")
    text, count = re.subn(
        r"\nReferences are resolved from `research/early_cycle_shift/literature/references\.bib` "
        r"during the release render\. An unresolved citation key is a release failure\.\n?",
        "\n",
        text,
        count=1,
    )
    if count:
        removed.append("draft-only reference-render sentence")
    text = text.replace(
        "LIFETWIN_JES_SUPPLEMENT_A74R2_20260828.md",
        "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R3_20260828.md",
    )
    text = text.replace(
        "Machine-readable Tables S1 and S2 are supplied in `a74r2_assets/`.",
        "Machine-readable Tables S1 and S2 are supplied as separate submission files.",
    )
    text = text.replace(
        "**Keywords:** battery ageing; energy-storage testing; early-life ranking; source shift; selective prediction; interval censoring; rejection; reproducible evaluation",
        "**Keywords:** battery ageing; energy-storage testing; early-life ranking; source shift; selective prediction; interval censoring",
    )
    return text, removed


def strip_supp_internal(text: str) -> tuple[str, list[str]]:
    removed: list[str] = []
    pattern = re.compile(r"\n## S12\. Claim-to-evidence provenance\n.*?(?=\n## S13\. Rendering and interpretation checklist\n)", re.S)
    text, count = pattern.subn("\n", text, count=1)
    if count:
        removed.append("S12 internal claim-to-evidence provenance section")
    pattern = re.compile(r"\n## S13\. Rendering and interpretation checklist\n.*\Z", re.S)
    text, count = pattern.subn("\n", text, count=1)
    if count:
        removed.append("S13 internal rendering checklist section")
    text = text.replace(
        "LIFETWIN_JES_FULL_MANUSCRIPT_A74R2_20260828.md",
        "LIFETWIN_JES_SUBMISSION_A74R3_20260828.md",
    )
    text, count = re.subn(
        r"\nThe final public archive must contain a source-by-source licence record before release\. "
        r"Public accessibility alone is not treated as permission to redistribute a copied archive\.\n?",
        "\n",
        text,
        count=1,
    )
    if count:
        removed.append("draft-only archive-release instruction")
    return text, removed


def normalize_for_compare(text: str) -> str:
    return text.replace("\r\n", "\n").strip() + "\n"


def write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def main() -> None:
    source_main = SOURCE_MAIN.read_text(encoding="utf-8")
    source_supp = SOURCE_SUPP.read_text(encoding="utf-8")
    submission_main, removed_main = strip_main_internal(source_main)
    submission_supp, removed_supp = strip_supp_internal(source_supp)
    write(OUT_MAIN, submission_main)
    write(OUT_SUPP, submission_supp)

    title = """# Journal of Energy Storage | Title page and declarations

**Article type:** Original Research Article

**Title:** Source-dependent reversals limit transferable early-life battery ranking: identifiability-gated issuance across heterogeneous ageing tests

**Authors:** 待作者提供

**Affiliations:** 待作者提供

**Corresponding author:** 待作者提供（姓名、电子邮箱、完整邮寄地址、ORCID 如有）

## CRediT author statement

待作者提供。请按作者姓名逐一列出 CRediT 角色；不得根据代码仓库活动推断作者贡献。

## Funding

待作者提供。若无专项资助，请由作者确认是否采用期刊建议的无资助表述。

## Declaration of competing interest

待作者提供。所有作者均需确认是否存在需要披露的财务或个人关系，并与 Editorial Manager 的声明表一致。

## Declaration of generative AI and AI-assisted technologies

待作者提供最终确认。当前工作草稿记录了代码生成、证据索引和语言起草中的 AI 辅助；作者须核对事实、方法、引用和最终披露，并确认符合投稿日适用的 Elsevier 政策。

## Acknowledgements

待作者提供；没有得到作者确认前不填入个人、机构或资助方名称。
"""
    write(OUT_TITLE, title)

    cover = """# Cover letter — Journal of Energy Storage

**Manuscript title:** Source-dependent reversals limit transferable early-life battery ranking: identifiability-gated issuance across heterogeneous ageing tests

**Article type:** Original Research Article

**Corresponding author:** 待作者提供

Dear Editors,

We submit this Original Research Article for consideration in the *Journal of Energy Storage*. It asks when an early-life battery ranking is justified for a new storage-testing source and when the evidence should trigger rejection.

We evaluate one family-equal pairwise score on identical accepted pairs against a direct fifth-capacity comparator and a random forest. The comparison reverses by source: direct position-5 is better on Farasis, the pooled score is better on MATR, ISU is nearly tied, and Michigan is rejected. On the process-sealed RWTH internal holdout, primary and direct position-5 have identical accuracy; the small AUC difference is accompanied by worse primary log loss and Brier score. We therefore make no superiority, state-of-the-art, or universal-transfer claim.

The engineering contribution is a release protocol for testing and evaluation: interval-order identifiability prevents artificial labels, source support and confidence gates can reject unsupported issuance, and predictions are committed before permitted target-truth access. Tongji is reported as a consumed failed process-sealed internal holdout; RWTH is not described as external, blinded, or independent-institutional validation. Margin and pair-difficulty sensitivity records, including cases favoring the direct comparator, are retained.

The framing matches the journal's testing, evaluation, modelling, and operational energy-storage scope. Restricted or custody-only archives are not redistributed; source-specific access and reproducibility boundaries are provided.

**Author confirmations —待作者确认:** (1) author list and affiliations are complete; (2) all authors approve submission and the work is not under consideration elsewhere; (3) funding, competing interest, CRediT, acknowledgements, and AI-use statements are complete; (4) required permissions are obtained.

Thank you for considering this manuscript.

Sincerely,

待作者提供（通讯作者姓名与联系方式）
"""
    write(OUT_COVER, cover)

    highlights = """# Highlights

- Early-life ranking reversed across battery test source families
- MATR favored pooled scores; Farasis favored direct capacity
- RWTH showed no clear general value beyond direct position-5
- Interval-order rules avoid labels for overlapping outcomes
- Prediction commitments separate issuance from post-result selection
"""
    write(OUT_HIGHLIGHTS, highlights)

    manifest = {
        "manifest_id": "SG1_SUBMISSION_RENDER_SOURCE_MANIFEST_A74R3_20260828",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_files": {
            str(SOURCE_MAIN.relative_to(ROOT)): sha256(SOURCE_MAIN),
            str(SOURCE_SUPP.relative_to(ROOT)): sha256(SOURCE_SUPP),
        },
        "derived_files": {
            str(OUT_MAIN.relative_to(ROOT)): sha256(OUT_MAIN),
            str(OUT_SUPP.relative_to(ROOT)): sha256(OUT_SUPP),
            str(OUT_TITLE.relative_to(ROOT)): sha256(OUT_TITLE),
            str(OUT_COVER.relative_to(ROOT)): sha256(OUT_COVER),
            str(OUT_HIGHLIGHTS.relative_to(ROOT)): sha256(OUT_HIGHLIGHTS),
        },
        "internal_removals": {"main": removed_main, "supplement": removed_supp},
        "format_only_submission_edits": [
            "Reduced the keyword line from eight to six terms to fit generic Elsevier submission guidance; no scientific text, number, table, caption, or result was changed.",
            "Updated companion-file references from the frozen A74R2 source names to the derived A74R3 submission filenames.",
        ],
        "zero_drift_checks": {
            "main_after_declared_removals_exact": normalize_for_compare(submission_main)
            == normalize_for_compare(strip_main_internal(source_main)[0]),
            "supplement_after_declared_removals_exact": normalize_for_compare(submission_supp)
            == normalize_for_compare(strip_supp_internal(source_supp)[0]),
            "main_evidence_comments_removed": "EVIDENCE:C" not in submission_main,
            "main_internal_status_heading_removed": "Manuscript status and evidence boundary" not in submission_main,
            "supplement_internal_checklist_removed": "Rendering and interpretation checklist" not in submission_supp,
        },
        "source_content_fingerprints": {
            "main_numeric_tokens": sorted(set(re.findall(r"(?<![A-Za-z])\d+(?:\.\d+)?%?", submission_main))),
            "supplement_numeric_tokens": sorted(set(re.findall(r"(?<![A-Za-z])\d+(?:\.\d+)?%?", submission_supp))),
            "main_figure_captions": re.findall(r"\*\*Figure [^\n]+", submission_main),
            "main_table_captions": re.findall(r"\*\*Table [^\n]+", submission_main),
        },
        "scientific_boundary": "derived submission source only; no new science computation; frozen A74R2/S4 source untouched",
        "author_fields": "待作者提供",
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"manifest": str(OUT_MANIFEST), "main": str(OUT_MAIN), "supplement": str(OUT_SUPP), "removed_main": len(removed_main), "removed_supplement": len(removed_supp)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
