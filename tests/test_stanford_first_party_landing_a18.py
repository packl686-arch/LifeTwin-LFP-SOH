from lifetwin.data.stanford_first_party_landing_a18 import (
    audit_stanford_first_party_landing_a18,
)


def test_a18_landing_parser_outputs_aggregates_without_links() -> None:
    html = b"""<!doctype html><html lang='en'><head><title>Stanford data</title></head>
    <body><p>The Stanford release reports 186 aggregate activities.</p>
    <a href='/8/download.zip'>Archive</a><a href='https://doi.org/10.1/x'>Paper</a>
    <script>Stanford_regular_001.pkl</script></body></html>"""
    result = audit_stanford_first_party_landing_a18(html)
    assert result["html_title"] == "Stanford data"
    assert result["hyperlink_count"] == 2
    assert result["first_party_paper_documentation_or_supplement_candidate_exists"]
    assert "186" in result["aggregate_181_or_186_statement_excerpt"]
    assert "download.zip" not in repr(result)
    assert "Stanford_regular" not in repr(result)
    assert result["hyperlinks_followed"] is False


def test_a18_excerpt_rejects_identity_like_statement() -> None:
    html = b"<html><body>Stanford 181 cell_id Stanford_regular_001.pkl.</body></html>"
    result = audit_stanford_first_party_landing_a18(html)
    assert result["aggregate_181_or_186_statement_excerpt"] == ""


def test_a18_deduplicates_link_set_but_preserves_total_count() -> None:
    html = b"<html><body><a href='/a'>A</a><a href='/a'>A2</a></body></html>"
    result = audit_stanford_first_party_landing_a18(html)
    assert result["hyperlink_count"] == 2
    assert result["unique_hyperlink_count"] == 1
