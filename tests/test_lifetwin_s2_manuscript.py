from __future__ import annotations

import json

import pytest

from scripts import validate_lifetwin_s2_manuscript as s2


def test_current_s2_package_passes() -> None:
    result = s2.validate_package()
    assert result["status"] == "passed"
    assert result["scientific_evidence_increment"] == 0
    assert result["checks"]["manuscript_contract"]["claim_marker_count"] == 23
    assert result["checks"]["assets"]["margin_record_count"] == 40
    assert result["checks"]["assets"]["difficulty_record_count"] == 38


@pytest.mark.parametrize(
    "mutation",
    [
        lambda text: text.replace("Direct position-5 was better on Farasis", "Farasis omitted", 1),
        lambda text: text.replace("EVIDENCE:C14", "EVIDENCE:C15", 1),
        lambda text: text + "\nThis model demonstrates general superiority.\n",
        lambda text: text.replace(
            "log loss was worse (0.2173 versus 0.2052)",
            "log loss was favorable",
            1,
        ),
    ],
)
def test_manuscript_contract_fails_closed_on_claim_drift(mutation) -> None:
    source = s2.MANUSCRIPT.read_text(encoding="utf-8")
    with pytest.raises(s2.S2ValidationError):
        s2.validate_manuscript_text(mutation(source))


def test_claim_map_fails_closed_on_evidence_hash_drift(tmp_path) -> None:
    payload = json.loads(s2.CLAIM_MAP.read_text(encoding="utf-8"))
    payload["claims"][0]["evidence"][0]["sha256"] = "0" * 64
    changed = tmp_path / "claim_map.json"
    changed.write_text(json.dumps(payload), encoding="utf-8")
    manuscript_text = s2.MANUSCRIPT.read_text(encoding="utf-8")
    with pytest.raises(s2.S2ValidationError, match="hash mismatch"):
        s2.validate_claim_map(changed, manuscript_text)


def test_citation_validator_rejects_unknown_key() -> None:
    with pytest.raises(s2.S2ValidationError, match="unresolved citation"):
        s2.validate_citations(["Unresolved [@DefinitelyMissing2026]."], s2.REFERENCES)


def test_asset_tables_retain_all_sources_margins_and_difficulty_rows() -> None:
    result = s2.validate_assets(s2.ASSET_MANIFEST)
    assert result["margin_record_count"] == 5 * 8
    assert result["difficulty_record_count"] == 38
    assert result["difficulty_source_counts"]["RWTH_NMC"] == 12
