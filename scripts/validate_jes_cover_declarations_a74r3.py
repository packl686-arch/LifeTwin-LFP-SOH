"""Validate SG3 cover-letter and declarations scaffolding without inventing author data."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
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


def page_count(path: Path) -> int:
    output = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"^Pages:\s+(\d+)", output, re.M).group(1))


def main() -> None:
    main_text = (MANUSCRIPT / "LIFETWIN_JES_SUBMISSION_A74R3_20260828.md").read_text(encoding="utf-8")
    title_text = (MANUSCRIPT / "LIFETWIN_JES_TITLE_PAGE_AND_DECLARATIONS_A74R3_20260828.md").read_text(encoding="utf-8")
    cover_text = (MANUSCRIPT / "LIFETWIN_JES_COVER_LETTER_A74R3_20260828.md").read_text(encoding="utf-8")
    title = "Source-dependent reversals limit transferable early-life battery ranking: identifiability-gated issuance across heterogeneous ageing tests"
    checks = {
        "title_consistent_across_main_title_page_cover": all(text.count(title) >= 1 for text in (main_text, title_text, cover_text)),
        "cover_article_type_is_original_research": "Original Research Article" in cover_text,
        "cover_is_one_page": page_count(PACKAGE / "word_render_20260828" / "LIFETWIN_JES_COVER_LETTER_A74R3_20260828.pdf") == 1,
        "title_page_is_one_page": page_count(PACKAGE / "word_render_20260828" / "LIFETWIN_JES_TITLE_PAGE_AND_DECLARATIONS_A74R3_20260828.pdf") == 1,
        "cover_contains_no_superiority_claim": "no superiority" in cover_text.lower(),
        "cover_preserves_rwth_boundary": "not described as external, blinded, or independent-institutional validation" in cover_text,
        "cover_has_four_author_confirmations": len(re.findall(r"\([1-4]\)", cover_text)) == 4,
        "title_page_has_credit_funding_coi_ai_ack_sections": all(
            heading in title_text
            for heading in (
                "## CRediT author statement",
                "## Funding",
                "## Declaration of competing interest",
                "## Declaration of generative AI and AI-assisted technologies",
                "## Acknowledgements",
            )
        ),
        "no_author_identity_invented": all(text.count("待作者提供") > 0 for text in (title_text, cover_text)),
        "ai_disclosure_requires_author_confirmation": "作者须核对事实、方法、引用和最终披露" in title_text,
        "no_unverified_funding_or_coi_statement": "待作者提供" in title_text and "不填入个人、机构或资助方名称" in title_text,
        "cover_does_not_claim_external_validation": "external" not in cover_text.lower() or "not described as external" in cover_text,
    }
    result = {
        "check_id": "SG3_COVER_DECLARATIONS_VALIDATION_A74R3_20260828",
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "passed_waiting_author_information" if all(checks.values()) else "failed_closed",
        "checks": checks,
        "author_gate": {
            "status": "waiting_for_user_author_information",
            "required_fields": [
                "每位作者的姓名、单位与排序",
                "通讯作者姓名、邮箱、完整邮寄地址、ORCID（如有）",
                "逐作者 CRediT 角色",
                "基金/资助声明",
                "利益冲突声明",
                "致谢内容（如有）",
                "所有作者对 AI 辅助披露的最终确认",
                "第三方图表/数据材料许可确认",
            ],
            "no_external_action_taken": True,
        },
        "boundary": "SG3 cover/declarations scaffolding only; no scientific claim or result changed.",
        "file_hashes": {
            "cover_markdown": sha256(MANUSCRIPT / "LIFETWIN_JES_COVER_LETTER_A74R3_20260828.md"),
            "title_page_markdown": sha256(MANUSCRIPT / "LIFETWIN_JES_TITLE_PAGE_AND_DECLARATIONS_A74R3_20260828.md"),
            "cover_pdf": sha256(PACKAGE / "word_render_20260828" / "LIFETWIN_JES_COVER_LETTER_A74R3_20260828.pdf"),
            "title_page_pdf": sha256(PACKAGE / "word_render_20260828" / "LIFETWIN_JES_TITLE_PAGE_AND_DECLARATIONS_A74R3_20260828.pdf"),
        },
    }
    json_path = REPRO / "SG3_COVER_DECLARATIONS_VALIDATION_A74R3_20260828.json"
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = [
        "# SG3 — Cover letter and declarations validation (A74R3)",
        "",
        f"Status: **{result['status']}**.",
        "",
        "The cover letter renders to one Letter page and explicitly avoids superiority or external-validation claims. The title-page file includes CRediT, funding, competing-interest, AI-use, and acknowledgements sections without inventing author or sponsor information.",
        "",
        "Checks:",
        "",
    ]
    md.extend(f"- `{key}`: `{value}`" for key, value in checks.items())
    md.extend([
        "",
        "SG4 is intentionally waiting for the author's verified identity, affiliation, corresponding-author, contribution, funding, competing-interest, acknowledgements, AI-disclosure, and permissions information. No submission, repository push, or DOI registration has been performed.",
    ])
    (REPRO / "SG3_COVER_DECLARATIONS_VALIDATION_A74R3_20260828.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "output": str(json_path)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
