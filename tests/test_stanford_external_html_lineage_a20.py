import pytest

from lifetwin.data.stanford_external_html_lineage_a20 import (
    StanfordExternalHTMLLineageA20Error,
    select_external_html_candidates_a20,
)


def test_a20_selects_external_nonarchive_https_only() -> None:
    html = b"""<html><a href='/same'>Same</a>
    <a href='https://publisher.example/article/123'>Paper</a>
    <a href='https://archive.example/data.tgz'>Data</a>
    <a href='http://old.example/page'>Old</a></html>"""
    assert select_external_html_candidates_a20(html) == [
        "https://publisher.example/article/123"
    ]


def test_a20_rejects_more_than_three_candidates() -> None:
    html = "<html>" + "".join(
        f"<a href='https://h{index}.example/page'>x</a>" for index in range(4)
    ) + "</html>"
    with pytest.raises(StanfordExternalHTMLLineageA20Error, match="one to three"):
        select_external_html_candidates_a20(html.encode())


def test_a20_rejects_no_candidate() -> None:
    with pytest.raises(StanfordExternalHTMLLineageA20Error, match="one to three"):
        select_external_html_candidates_a20(b"<html><a href='/same'>same</a></html>")
