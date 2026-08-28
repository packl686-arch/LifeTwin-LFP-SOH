from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "research/early_cycle_shift/manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md"
BIB = ROOT / "research/early_cycle_shift/literature/references.bib"
MATRIX = ROOT / "research/early_cycle_shift/manuscript/DIRECT_COMPETITOR_MATRIX_V2_20260826.csv"


def _cited_keys(text: str) -> set[str]:
    keys: set[str] = set()
    for match in re.finditer(r"\[([^\]]+)\]", text):
        for token in re.split(r"[;,]", match.group(1)):
            token = token.strip()
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9]+", token):
                keys.add(token)
    return keys


def test_every_manuscript_citation_key_exists_in_bib() -> None:
    manuscript = MANUSCRIPT.read_text(encoding="utf-8")
    bib = BIB.read_text(encoding="utf-8")
    bib_keys = set(re.findall(r"^@\w+\{([^,]+),", bib, flags=re.MULTILINE))
    assert _cited_keys(manuscript) <= bib_keys


def test_direct_comparators_have_explicit_execution_boundary() -> None:
    manuscript = MANUSCRIPT.read_text(encoding="utf-8")
    for key in (
        "Severson2019DataDriven",
        "Tan2025BatteryLife",
        "Zhang2025BatLiNet",
        "Zhang2026MetaLearning",
        "Zhang2026FoundationCrossDataset",
    ):
        assert f"[{key}]" in manuscript
    assert "not executed under A35R1" in manuscript
    assert "Not executed" in manuscript
    assert "independently checked" not in manuscript
    assert "independent read-only audit" not in manuscript
    assert "checked by a separate read-only automated validator in the same repository" in manuscript
    assert "123(8), 15" in manuscript
    assert "article 074783" not in manuscript


def test_competitor_matrix_separates_retrieval_and_conformal_boundaries() -> None:
    matrix = MATRIX.read_text(encoding="utf-8")
    assert '"Zou2026Retrieval"' in matrix
    assert '"Liu2026BatteryConformal"' in matrix
    assert "targeted XJTU external confirmation reported" in matrix
    assert "123 industrial pouch cells plus public data/code" in matrix
    assert "Point observed 80%-threshold lifetime; no censoring-aware objective reported" in matrix
    assert "non-events removed" not in matrix


def test_direct_comparator_bibliography_has_doi_or_explicit_preprint_boundary() -> None:
    bib = BIB.read_text(encoding="utf-8")
    for key in (
        "Severson2019DataDriven",
        "Tan2025BatteryLife",
        "Zhang2025BatLiNet",
        "Zou2026Retrieval",
        "Liu2026BatteryConformal",
        "Zhang2026MetaLearning",
        "Zhang2026FoundationCrossDataset",
        "Zhang2026DiscoveryLearning",
    ):
        match = re.search(rf"@\w+\{{{re.escape(key)},", bib)
        assert match is not None
        start = match.start()
        block = bib[start : bib.index("\n}", start)]
        assert re.search(r"\bdoi\s*=", block)
    liu = bib[bib.index("@article{Liu2026BatteryConformal,") :]
    liu = liu[: liu.index("\n}")]
    assert "volume  = {123}" in liu
    assert "number  = {8}" in liu
    assert "pages   = {15}" in liu
    assert "doi     = {10.32604/ee.2026.074783}" in liu
    assert "eid" not in liu
