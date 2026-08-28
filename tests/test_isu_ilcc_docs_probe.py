from __future__ import annotations

import pytest

from lifetwin.data.isu_ilcc_docs_probe import (
    ISUILLCDocumentProbeError,
    analyze_python_source_static,
    build_identity_commitment,
    parse_valid_cell_identity_text,
)


def test_identity_probe_exports_counts_not_identifiers() -> None:
    report = parse_valid_cell_identity_text("cell_id\ncell_001\ncell-002\n")

    assert report["header_present"] is True
    assert report["identity_count"] == 2
    assert report["duplicate_identity_count"] == 0
    assert len(report["normalized_identity_set_sha256"]) == 64
    assert report["individual_identifiers_exported"] is False


def test_identity_probe_rejects_outcome_columns_and_duplicates() -> None:
    with pytest.raises(ISUILLCDocumentProbeError, match="one field"):
        parse_valid_cell_identity_text("cell_id,capacity\ncell_001,1.0\n")
    with pytest.raises(ISUILLCDocumentProbeError, match="duplicate"):
        parse_valid_cell_identity_text("cell_001\nCELL_001\n")


def test_python_probe_parses_without_execution() -> None:
    report = analyze_python_source_static(
        "import json\n"
        "def load_cycle(path):\n"
        "    return json.load(open(path / 'Cycling_json.zip'))\n"
    )

    assert report["syntax_valid"] is True
    assert report["imports"] == ["json"]
    assert report["function_names"] == ["load_cycle"]
    assert "Cycling_json.zip" in report["schema_or_path_strings"]
    assert report["source_imported"] is False
    assert report["source_executed"] is False


def test_identity_commitment_exports_only_count_and_digest(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "Valid_cells.csv").write_text(
        "cell_id\nCell_B\ncell_a\n", encoding="utf-8"
    )
    manifest = {
        "campaign_id": "ISU_ILCC_2024",
        "source_family_id": "UCONN_ISU_ILCC_AGING",
        "snapshot_id": "docs-test",
    }
    monkeypatch.setattr(
        "lifetwin.data.isu_ilcc_docs_probe.verify_document_snapshot",
        lambda root, snapshot: None,
    )

    first = build_identity_commitment(
        tmp_path, manifest, generated_at_utc="2026-08-23T00:00:00.000Z"
    )
    (tmp_path / "Valid_cells.csv").write_text(
        "cell_id\nCELL_A\ncell_b\n", encoding="utf-8"
    )
    second = build_identity_commitment(
        tmp_path, manifest, generated_at_utc="2026-08-23T00:00:00.000Z"
    )

    assert first["identity_count"] == 2
    assert first["normalized_identity_set_sha256"] == second[
        "normalized_identity_set_sha256"
    ]
    assert "cell_a" not in str(first).casefold()
