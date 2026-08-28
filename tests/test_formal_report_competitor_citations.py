from __future__ import annotations

import csv
import re
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = (
    ROOT
    / "research"
    / "early_cycle_shift"
    / "literature"
    / "formal_report_reference_catalog_v1_20260824.csv"
)
REFERENCE_BIB_PATH = (
    ROOT / "research" / "early_cycle_shift" / "literature" / "references.bib"
)
OPENING_PATH = (
    ROOT
    / "research"
    / "early_cycle_shift"
    / "formal_reports"
    / "LIFETWIN_FORMAL_OPENING_REPORT_R5_CITATION_FORWARD_AMENDMENT_20260824.md"
)
MIDTERM_PATH = (
    ROOT
    / "research"
    / "early_cycle_shift"
    / "formal_reports"
    / "LIFETWIN_FORMAL_MIDTERM_REPORT_R5_CITATION_FORWARD_AMENDMENT_20260824.md"
)
COMPETITOR_MATRIX_PATH = (
    ROOT
    / "research"
    / "early_cycle_shift"
    / "manuscript"
    / "DIRECT_COMPETITOR_MATRIX_V1_20260823.csv"
)
COMPETITOR_CITATION_MAP_PATH = (
    ROOT
    / "research"
    / "early_cycle_shift"
    / "manuscript"
    / "DIRECT_COMPETITOR_CITATION_MAP_V1_20260824.csv"
)
MANUSCRIPT_PATH = (
    ROOT
    / "research"
    / "early_cycle_shift"
    / "manuscript"
    / "LIFETWIN_FULL_MANUSCRIPT_V3_20260823.md"
)


class CitationAuditError(ValueError):
    """Raised when a formal-report citation chain is incomplete."""


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _catalog_by_marker(
    catalog_rows: list[dict[str, str]],
) -> dict[str, dict[str, str]]:
    return {row["citation_marker"]: row for row in catalog_rows}


def _reference_table_entries(markdown: str) -> dict[str, str]:
    pattern = re.compile(
        r"^\|\s*(\[\d+\])\s*\|\s*([A-Za-z0-9]+)\s*\|",
        flags=re.MULTILINE,
    )
    return dict(pattern.findall(markdown))


def _competitor_table_markers(markdown: str) -> list[str]:
    pattern = re.compile(
        r"^\|\s*(?!\[)([^|]+?)\s*\|\s*(\[\d+\])\s*\|",
        flags=re.MULTILINE,
    )
    return [marker for _, marker in pattern.findall(markdown)]


def _body_before_reference_replacement(markdown: str) -> str:
    heading = "## 三、替换 R4"
    if heading not in markdown:
        raise CitationAuditError("reference replacement heading is missing")
    return markdown.split(heading, maxsplit=1)[0]


def _validate_report_against_catalog(
    markdown: str,
    catalog_rows: list[dict[str, str]],
) -> None:
    catalog = _catalog_by_marker(catalog_rows)
    expected_markers = set(catalog)
    reference_entries = _reference_table_entries(markdown)
    if set(reference_entries) != expected_markers:
        raise CitationAuditError("reference table and shared catalog differ")
    for marker, row in catalog.items():
        if reference_entries[marker] != row["work_key"]:
            raise CitationAuditError(f"{marker} maps to the wrong work key")

    competitor_markers = _competitor_table_markers(markdown)
    if not competitor_markers:
        raise CitationAuditError("no explicitly numbered competitor rows found")
    unknown = set(competitor_markers) - expected_markers
    if unknown:
        raise CitationAuditError(f"competitor rows use unknown citations: {unknown}")

    body_markers = set(
        re.findall(r"\[\d+\]", _body_before_reference_replacement(markdown))
    )
    uncited = expected_markers - body_markers
    if uncited:
        raise CitationAuditError(f"catalog references are not cited in body: {uncited}")


def _parse_bibtex_entries(text: str) -> dict[str, str]:
    entry_pattern = re.compile(
        r"^@\w+\{([^,]+),\s*\n(.*?)^\}",
        flags=re.MULTILINE | re.DOTALL,
    )
    return {key: body for key, body in entry_pattern.findall(text)}


def _bibtex_field(entry: str, field: str) -> str:
    match = re.search(rf"^\s*{field}\s*=\s*(.+?)\s*,?\s*$", entry, re.MULTILINE)
    if match is None:
        return ""
    value = match.group(1).strip().removesuffix(",").strip()
    if value.startswith("{") and value.endswith("}"):
        value = value[1:-1]
    return value.replace("{", "").replace("}", "")


def _validate_matrix_map(
    matrix_rows: list[dict[str, str]],
    mapping_rows: list[dict[str, str]],
    catalog_rows: list[dict[str, str]],
) -> None:
    matrix_keys = {row["work_key"] for row in matrix_rows}
    mapping = {row["source_matrix_work_key"]: row for row in mapping_rows}
    if set(mapping) != matrix_keys:
        raise CitationAuditError("competitor matrix and citation map keys differ")

    catalog_by_key = {row["work_key"]: row for row in catalog_rows}
    for key, row in mapping.items():
        if row["external_work"] == "false":
            if row["citation_marker"] != "[internal evidence]":
                raise CitationAuditError(
                    f"internal row {key} has an invalid boundary marker"
                )
            continue
        if row["external_work"] != "true":
            raise CitationAuditError(f"external_work has invalid value for {key}")
        if row["bibliography_key"] not in catalog_by_key:
            raise CitationAuditError(f"external row {key} is absent from the catalog")
        catalog = catalog_by_key[row["bibliography_key"]]
        if row["citation_number"] != catalog["citation_number"]:
            raise CitationAuditError(f"citation number mismatch for {key}")
        if row["citation_marker"] != catalog["citation_marker"]:
            raise CitationAuditError(f"citation marker mismatch for {key}")


def test_shared_catalog_is_sequential_unique_and_bound_to_bibtex() -> None:
    catalog_rows = _read_csv(CATALOG_PATH)
    assert [int(row["citation_number"]) for row in catalog_rows] == list(
        range(1, len(catalog_rows) + 1)
    )
    assert len({row["work_key"] for row in catalog_rows}) == len(catalog_rows)
    assert len({row["citation_marker"] for row in catalog_rows}) == len(catalog_rows)

    entries = _parse_bibtex_entries(REFERENCE_BIB_PATH.read_text(encoding="utf-8"))
    for row in catalog_rows:
        assert row["work_key"] in entries
        assert _bibtex_field(entries[row["work_key"]], "title") == row["title"]
        if row["doi"]:
            assert _bibtex_field(entries[row["work_key"]], "doi") == row["doi"]


def test_review_verified_dois_are_exact_in_every_layer() -> None:
    required = {
        "Attia2026Limits": "10.1016/j.joule.2026.102423",
        "Zhang2026MetaLearning": "10.1016/j.ensm.2026.105296",
        "Zhang2026FoundationCrossDataset": "10.1016/j.egyai.2026.100771",
    }
    catalog = {row["work_key"]: row for row in _read_csv(CATALOG_PATH)}
    opening = OPENING_PATH.read_text(encoding="utf-8")
    midterm = MIDTERM_PATH.read_text(encoding="utf-8")
    bib = REFERENCE_BIB_PATH.read_text(encoding="utf-8")
    for key, doi in required.items():
        assert catalog[key]["doi"] == doi
        assert doi in opening
        assert doi in midterm
        assert doi in bib


@pytest.mark.parametrize("report_path", [OPENING_PATH, MIDTERM_PATH])
def test_every_competitor_is_numbered_and_every_reference_is_cited(
    report_path: Path,
) -> None:
    _validate_report_against_catalog(
        report_path.read_text(encoding="utf-8"),
        _read_csv(CATALOG_PATH),
    )


def test_competitor_matrix_has_a_complete_explicit_citation_map() -> None:
    matrix_rows = _read_csv(COMPETITOR_MATRIX_PATH)
    mapping_rows = _read_csv(COMPETITOR_CITATION_MAP_PATH)
    catalog_rows = _read_csv(CATALOG_PATH)
    _validate_matrix_map(matrix_rows, mapping_rows, catalog_rows)

    manuscript = MANUSCRIPT_PATH.read_text(encoding="utf-8")
    for row in mapping_rows:
        if row["external_work"] == "true":
            assert f"@{row['bibliography_key']}" in manuscript


def test_negative_competitor_row_without_reference_is_rejected() -> None:
    markdown = OPENING_PATH.read_text(encoding="utf-8").replace(
        "| Severson ΔQ(V) | [1] |",
        "| Severson ΔQ(V) |  |",
        1,
    )
    with pytest.raises(CitationAuditError, match="catalog references are not cited"):
        _validate_report_against_catalog(markdown, _read_csv(CATALOG_PATH))


def test_negative_uncited_catalog_reference_is_rejected() -> None:
    catalog_rows = _read_csv(CATALOG_PATH)
    extra = {
        **catalog_rows[-1],
        "citation_number": "99",
        "citation_marker": "[99]",
        "work_key": "SyntheticUncitedNegativeControl",
    }
    with pytest.raises(
        CitationAuditError, match="reference table and shared catalog differ"
    ):
        _validate_report_against_catalog(
            MIDTERM_PATH.read_text(encoding="utf-8"),
            [*catalog_rows, extra],
        )


def test_negative_missing_competitor_map_row_is_rejected() -> None:
    matrix_rows = _read_csv(COMPETITOR_MATRIX_PATH)
    mapping_rows = _read_csv(COMPETITOR_CITATION_MAP_PATH)
    with pytest.raises(CitationAuditError, match="matrix and citation map keys differ"):
        _validate_matrix_map(matrix_rows, mapping_rows[1:], _read_csv(CATALOG_PATH))
