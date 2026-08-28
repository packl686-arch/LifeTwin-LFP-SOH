import pytest

from lifetwin.data.stanford_publication_lineage_a19 import (
    StanfordPublicationLineageA19Error,
    parse_publication_lineage_a19,
    select_unique_doi_link_a19,
)


def test_a19_selects_exactly_one_doi_link() -> None:
    html = b"<html><a href='https://doi.org/10.123/example'>Paper</a><a href='/data.tgz'>Data</a></html>"
    assert select_unique_doi_link_a19(html) == "https://doi.org/10.123/example"


def test_a19_rejects_zero_or_multiple_doi_links() -> None:
    with pytest.raises(StanfordPublicationLineageA19Error, match="exactly one"):
        select_unique_doi_link_a19(b"<html></html>")
    with pytest.raises(StanfordPublicationLineageA19Error, match="exactly one"):
        select_unique_doi_link_a19(
            b"<a href='https://doi.org/10.1/a'>A</a><a href='https://doi.org/10.1/b'>B</a>"
        )


def test_a19_parses_citation_and_bounded_aggregate_statement() -> None:
    html = b"""<html><head><title>Formation study</title>
    <meta name='citation_title' content='Formation study'>
    <meta name='citation_doi' content='10.123/example'>
    <meta name='citation_author' content='A'><meta name='citation_author' content='B'>
    </head><body>The Stanford study tested 186 battery cells during formation.
    <script>Stanford_regular_001.pkl</script></body></html>"""
    result = parse_publication_lineage_a19(html)
    assert result["citation_DOI"] == "10.123/example"
    assert result["citation_author_count"] == 2
    assert result["mentions_186_cells"] is True
    assert "Stanford_regular" not in repr(result)


def test_a19_explicit_exclusion_requires_both_counts_and_reason() -> None:
    html = b"<html><body>We measured 186 cells and removed five duplicate records, leaving 181 cells.</body></html>"
    result = parse_publication_lineage_a19(html)
    assert result["explicit_non_outcome_186_to_181_exclusion_explanation"] is True
