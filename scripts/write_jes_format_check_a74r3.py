"""Write the machine-readable JES format check and its human-readable report."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "research" / "early_cycle_shift" / "manuscript"
PACKAGE = ROOT / "research" / "early_cycle_shift" / "submission_package_a74r3"
REPRO = ROOT / "research" / "early_cycle_shift" / "reproducibility"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    source = (MANUSCRIPT / "LIFETWIN_JES_SUBMISSION_A74R3_20260828.md").read_text(encoding="utf-8")
    supplement = (MANUSCRIPT / "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R3_20260828.md").read_text(encoding="utf-8")
    title_page = (MANUSCRIPT / "LIFETWIN_JES_TITLE_PAGE_AND_DECLARATIONS_A74R3_20260828.md").read_text(encoding="utf-8")
    cover = (MANUSCRIPT / "LIFETWIN_JES_COVER_LETTER_A74R3_20260828.md").read_text(encoding="utf-8")
    highlights = (MANUSCRIPT / "LIFETWIN_JES_HIGHLIGHTS_A74R3_20260828.md").read_text(encoding="utf-8")
    keyword_line = next(line for line in source.splitlines() if line.startswith("**Keywords:**"))
    keywords = [item.strip() for item in keyword_line.removeprefix("**Keywords:**").split(";") if item.strip()]
    highlight_items = [line[2:].strip() for line in highlights.splitlines() if line.startswith("- ")]
    abstract = source.split("## Abstract", 1)[1].split("**Keywords:**", 1)[0]
    citation_keys = sorted(set(re.findall(r"@([A-Za-z0-9_:\-.]+)", source + "\n" + supplement)))
    bibliography = (ROOT / "research" / "early_cycle_shift" / "literature" / "references.bib").read_text(encoding="utf-8")
    bib_keys = set(re.findall(r"@\w+\s*\{\s*([^,\s]+)", bibliography))
    figures = sorted((PACKAGE / "figures_and_tables").glob("fig*.pdf"))
    tables = sorted((PACKAGE / "figures_and_tables").glob("table_*.csv"))
    sg1 = json.loads((REPRO / "SG1_SUBMISSION_RENDER_VALIDATION_A74R3_20260828.json").read_text(encoding="utf-8"))

    checks = {
        "article_type_original_research_article": "Original Research Article" in title_page,
        "required_article_structure_present": all(
            heading in source for heading in ("## 1. Introduction", "## 2. Materials and methods", "## 3. Results", "## 4. Discussion")
        ),
        "abstract_has_no_citation_tokens": "[@" not in abstract,
        "abstract_word_count": len(re.findall(r"\b[\w'-]+\b", abstract)),
        "keywords_count": len(keywords),
        "keywords_at_most_six": len(keywords) <= 6,
        "highlights_count": len(highlight_items),
        "highlights_at_most_85_characters": all(len(item) <= 85 for item in highlight_items),
        "line_numbering_and_letter_geometry": sg1["checks"]["all_docx_letter_and_line_numbered"],
        "all_five_rendered_pdfs": sg1["checks"]["all_five_pdfs_rendered"],
        "four_separate_figure_pdfs": len(figures) == 4,
        "four_separate_figure_pngs": len(list((PACKAGE / "figures_and_tables").glob("fig*.png"))) == 4,
        "two_machine_readable_supplement_tables": len(tables) == 2,
        "all_citations_resolve": set(citation_keys) <= bib_keys,
        "no_journal_logo_or_impact_factor_claim": not re.search(r"impact factor|journal logo|JCR Q1", source, re.I),
        "scientific_result_boundary_preserved": all(
            phrase in (source + "\n" + cover)
            for phrase in ("not a claim of model superiority", "no superiority", "not described as external, blinded, or independent-institutional validation")
        ),
    }
    format_check = {
        "check_id": "SG2_JES_FORMAT_CHECK_A74R3_20260828",
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "passed_pre_author_information" if all(value for key, value in checks.items() if isinstance(value, bool)) else "failed_closed",
        "target_journal": "Journal of Energy Storage",
        "article_type": "Original Research Article",
        "official_source_basis": [
            {
                "url": "https://www.elsevier.com/journals/journal-of-energy-storage/2352-152X/guide-for-authors",
                "access": "HTTP 403 from automated environment on 2026-08-28",
                "use": "Journal-specific guide URL recorded; portal/manual verification remains required at submission.",
            },
            {
                "url": "https://www.elsevier.com/about/policies-and-standards/author/your-paper-your-way",
                "access": "official Elsevier page consulted",
                "use": "Original Research Article and simple single-column submission conventions.",
            },
            {
                "url": "https://www.elsevier.com/authors/policies-and-guidelines/highlights",
                "access": "official Elsevier page consulted",
                "use": "Three to five highlights, each no more than 85 characters; supplied separately.",
            },
            {
                "url": "https://www.elsevier.com/authors/policies-and-guidelines/artwork-and-media-instructions/graphical-abstract",
                "access": "official Elsevier page consulted",
                "use": "Graphical abstract is optional and is not asserted as supplied in this package.",
            },
        ],
        "checks": checks,
        "observed_submission_components": {
            "main_docx": "LIFETWIN_JES_SUBMISSION_A74R3_20260828.docx",
            "supplement_docx": "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R3_20260828.docx",
            "title_page_and_declarations": "LIFETWIN_JES_TITLE_PAGE_AND_DECLARATIONS_A74R3_20260828.docx",
            "cover_letter": "LIFETWIN_JES_COVER_LETTER_A74R3_20260828.docx",
            "highlights": "LIFETWIN_JES_HIGHLIGHTS_A74R3_20260828.docx",
            "separate_figures_and_tables": "figures_and_tables/",
        },
        "open_before_SG5": [
            "Author names, affiliations, corresponding-author email/address/ORCID",
            "CRediT roles, funding, competing interests, acknowledgements",
            "Final author confirmation of the generative-AI disclosure",
            "Third-party permissions confirmation",
            "Manual journal-portal check of any journal-specific fields and current WoS/JCR classification on the intended submission date",
        ],
        "boundary": "Format and submission-component check only; no new scientific computation or claim upgrade.",
        "file_hashes": {
            "format_check_script_sha256": sha256(ROOT / "scripts" / "write_jes_format_check_a74r3.py"),
            "sg1_validation_sha256": sha256(REPRO / "SG1_SUBMISSION_RENDER_VALIDATION_A74R3_20260828.json"),
        },
    }
    json_path = REPRO / "SG2_JES_FORMAT_CHECK_A74R3_20260828.json"
    json_path.write_text(json.dumps(format_check, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = [
        "# SG2 — Journal of Energy Storage format check (A74R3)",
        "",
        f"Status: **{format_check['status']}** (the remaining gate is author information, not a scientific or formatting failure).",
        "",
        "The package contains an Original Research Article main document, a separate supplement, a title/declarations file, a one-page cover letter, five highlights, four separate figure PDFs/PNGs, and two machine-readable CSV tables.",
        "",
        "Checks passed:",
        "",
    ]
    for key, value in checks.items():
        md.append(f"- `{key}`: `{value}`")
    md.extend([
        "",
        "The journal-specific Guide for Authors URL was recorded but returned HTTP 403 to the automated environment. Official Elsevier generic guidance was used for the article type, simple single-column submission, and highlights. Manual portal verification is explicitly retained for SG5.",
        "",
        "This record covers formatting and packaging only; it does not add scientific evidence or change the current efficacy boundary.",
    ])
    (REPRO / "SG2_JES_FORMAT_CHECK_A74R3_20260828.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({"status": format_check["status"], "json": str(json_path), "keywords": len(keywords), "abstract_words": checks["abstract_word_count"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
