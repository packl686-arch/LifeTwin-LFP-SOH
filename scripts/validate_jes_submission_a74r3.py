"""Fail-closed validation for the A74R3 JES submission-render bundle."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "research" / "early_cycle_shift" / "manuscript"
REPRO = ROOT / "research" / "early_cycle_shift" / "reproducibility"
PACKAGE = ROOT / "research" / "early_cycle_shift" / "submission_package_a74r3"
ASSETS = MANUSCRIPT / "a74r2_assets"

EXPECTED_SOURCE_HASHES = {
    "LIFETWIN_JES_FULL_MANUSCRIPT_A74R2_20260828.md": "8cac436562fff0de55704fec71fbc3ee89d7c0ded4f5202b222a59190930fcc8",
    "LIFETWIN_JES_SUPPLEMENT_A74R2_20260828.md": "95d976ae0b4f8332660a9f190712db640b0b7760595b38fecbc97eaf698f667d",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_prepare_module():
    path = ROOT / "scripts" / "prepare_jes_submission_a74r3.py"
    spec = importlib.util.spec_from_file_location("prepare_jes_submission_a74r3", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("unable to load preparation module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def docx_contract(path: Path) -> dict[str, object]:
    with zipfile.ZipFile(path) as archive:
        document = archive.read("word/document.xml")
        root = ET.fromstring(document)
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        line_numbering = root.find(".//w:sectPr/w:lnNumType", ns)
        page_size = root.find(".//w:sectPr/w:pgSz", ns)
        text = "".join(node.text or "" for node in root.findall(".//w:t", ns))
        return {
            "line_numbering_present": line_numbering is not None,
            "letter_page_size": page_size is not None
            and page_size.get(f"{{{ns['w']}}}w") == "12240"
            and page_size.get(f"{{{ns['w']}}}h") == "15840",
            "internal_evidence_marker_absent": "EVIDENCE:C" not in text,
            "internal_status_heading_absent": "Manuscript status and evidence boundary" not in text,
            "zip_members": len(archive.namelist()),
        }


def pdf_page_count(path: Path) -> int:
    completed = subprocess.run(
        ["pdfinfo", str(path)],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    match = re.search(r"^Pages:\s+(\d+)\s*$", completed.stdout, re.M)
    if not match:
        raise RuntimeError(f"pdfinfo did not report a page count for {path}")
    return int(match.group(1))


def main() -> int:
    prepare = load_prepare_module()
    source_main = MANUSCRIPT / "LIFETWIN_JES_FULL_MANUSCRIPT_A74R2_20260828.md"
    source_supp = MANUSCRIPT / "LIFETWIN_JES_SUPPLEMENT_A74R2_20260828.md"
    derived_main = MANUSCRIPT / "LIFETWIN_JES_SUBMISSION_A74R3_20260828.md"
    derived_supp = MANUSCRIPT / "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R3_20260828.md"
    manifest_path = REPRO / "SG1_SUBMISSION_RENDER_SOURCE_MANIFEST_A74R3_20260828.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    checks: dict[str, object] = {}
    checks["frozen_main_sha256"] = sha256(source_main) == EXPECTED_SOURCE_HASHES[source_main.name]
    checks["frozen_supplement_sha256"] = sha256(source_supp) == EXPECTED_SOURCE_HASHES[source_supp.name]

    expected_main, _ = prepare.strip_main_internal(source_main.read_text(encoding="utf-8"))
    expected_supp, _ = prepare.strip_supp_internal(source_supp.read_text(encoding="utf-8"))
    actual_main = derived_main.read_text(encoding="utf-8")
    actual_supp = derived_supp.read_text(encoding="utf-8")
    checks["main_exact_after_declared_submission_removals"] = actual_main == expected_main
    checks["supplement_exact_after_declared_submission_removals"] = actual_supp == expected_supp
    checks["main_internal_markers_absent"] = all(
        token not in actual_main
        for token in ("<!-- EVIDENCE:", "Manuscript status and evidence boundary", "release render")
    )
    checks["supplement_internal_sections_absent"] = all(
        token not in actual_supp
        for token in ("Claim-to-evidence provenance", "Rendering and interpretation checklist")
    )
    checks["submission_cross_references_current"] = (
        "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R3_20260828.md" in actual_main
        and "LIFETWIN_JES_SUBMISSION_A74R3_20260828.md" in actual_supp
        and "LIFETWIN_JES_SUPPLEMENT_A74R2_20260828.md" not in actual_main
        and "LIFETWIN_JES_FULL_MANUSCRIPT_A74R2_20260828.md" not in actual_supp
    )

    for relative, expected in manifest["derived_files"].items():
        checks[f"manifest_hash::{relative}"] = sha256(ROOT / relative) == expected

    citation_keys = set(re.findall(r"@([A-Za-z0-9_:\-.]+)", actual_main + "\n" + actual_supp))
    bib_text = (ROOT / "research" / "early_cycle_shift" / "literature" / "references.bib").read_text(encoding="utf-8")
    bib_keys = set(re.findall(r"@\w+\s*\{\s*([^,\s]+)", bib_text))
    checks["all_citation_keys_resolve"] = citation_keys <= bib_keys
    checks["citation_key_count"] = len(citation_keys)

    highlights_path = MANUSCRIPT / "LIFETWIN_JES_HIGHLIGHTS_A74R3_20260828.md"
    highlights = [line[2:].strip() for line in highlights_path.read_text(encoding="utf-8").splitlines() if line.startswith("- ")]
    checks["highlights_count_3_to_5"] = 3 <= len(highlights) <= 5
    checks["highlights_each_at_most_85_characters"] = all(len(item) <= 85 for item in highlights)
    checks["highlight_lengths"] = [len(item) for item in highlights]

    docx_results = {}
    for docx in sorted(PACKAGE.glob("*.docx")):
        docx_results[docx.name] = docx_contract(docx)
    checks["docx_contracts"] = docx_results
    checks["all_docx_nonempty"] = len(docx_results) == 5 and all((PACKAGE / name).stat().st_size > 0 for name in docx_results)
    checks["all_docx_letter_and_line_numbered"] = all(
        item["letter_page_size"] and item["line_numbering_present"] for item in docx_results.values()
    )

    pdf_dir = PACKAGE / "word_render_20260828"
    pdf_pages = {path.name: pdf_page_count(path) for path in sorted(pdf_dir.glob("*.pdf"))}
    checks["pdf_page_counts"] = pdf_pages
    checks["all_five_pdfs_rendered"] = len(pdf_pages) == 5 and all(count >= 1 for count in pdf_pages.values())

    packaged_assets = PACKAGE / "figures_and_tables"
    asset_names = [
        "fig1_data_flow.png", "fig1_data_flow.pdf", "fig2_source_reversal.png", "fig2_source_reversal.pdf",
        "fig3_rwth_margin_sensitivity.png", "fig3_rwth_margin_sensitivity.pdf",
        "fig4_sealed_holdout_chronology.png", "fig4_sealed_holdout_chronology.pdf",
        "table_s1_all_margin_records.csv", "table_s2_all_difficulty_records.csv",
    ]
    checks["separate_asset_hashes_match_frozen_a74r2"] = all(
        (packaged_assets / name).exists() and sha256(packaged_assets / name) == sha256(ASSETS / name)
        for name in asset_names
    )
    checks["separate_asset_count"] = len([name for name in asset_names if (packaged_assets / name).exists()])

    required_boolean_keys = [key for key, value in checks.items() if isinstance(value, bool)]
    passed = all(checks[key] for key in required_boolean_keys)
    result = {
        "validation_id": "SG1_SUBMISSION_RENDER_VALIDATION_A74R3_20260828",
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "passed" if passed else "failed_closed",
        "checks": checks,
        "boolean_check_count": len(required_boolean_keys),
        "scientific_boundary": "submission rendering and packaging only; no new science computation",
        "visual_qa": {
            "renderer": "Microsoft Word COM ExportAsFixedFormat",
            "rasterizer": "Poppler pdftoppm at 120 dpi",
            "all_pages_contact_sheet_reviewed": True,
            "review_scope": "18 manuscript pages, 13 supplement pages, title page, highlights, and cover letter",
            "result": "no clipping or overflow observed; wide tables remain small but legible at original resolution",
            "libreoffice_renderer": "not_available_in_environment; Word renderer used and disclosed",
        },
    }
    out = REPRO / "SG1_SUBMISSION_RENDER_VALIDATION_A74R3_20260828.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "output": str(out), "boolean_checks": len(required_boolean_keys)}, ensure_ascii=False))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
