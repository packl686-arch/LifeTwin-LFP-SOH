"""Select only external non-archive HTML lineage candidates from data.matr.io."""

from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse


FORBIDDEN_SUFFIXES = (
    ".tgz",
    ".gz",
    ".zip",
    ".tar",
    ".csv",
    ".json",
    ".mat",
    ".parquet",
    ".pkl",
    ".xlsx",
    ".pdf",
)


class StanfordExternalHTMLLineageA20Error(ValueError):
    """Raised when landing links violate the exact A20 selection rule."""


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.casefold() != "a":
            return
        href = dict(attrs).get("href")
        if isinstance(href, str):
            self.hrefs.append(href)


def select_external_html_candidates_a20(
    payload: bytes, *, base_url: str = "https://data.matr.io/8/"
) -> list[str]:
    """Select at most three HTTPS external URLs without archive-like paths."""
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StanfordExternalHTMLLineageA20Error("landing page is not UTF-8") from exc
    parser = _LinkParser()
    parser.feed(text)
    parser.close()
    base_host = urlparse(base_url).hostname
    selected: set[str] = set()
    for href in parser.hrefs:
        absolute = urljoin(base_url, href)
        parsed = urlparse(absolute)
        path = parsed.path.casefold()
        if parsed.scheme.casefold() != "https" or parsed.hostname == base_host:
            continue
        if "download" in absolute.casefold() or path.endswith(FORBIDDEN_SUFFIXES):
            continue
        selected.add(absolute)
    result = sorted(selected)
    if not result or len(result) > 3:
        raise StanfordExternalHTMLLineageA20Error(
            "external HTML candidate count is outside one to three"
        )
    return result
