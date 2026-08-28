"""Restricted DOI selection and publication-page parsing for Stanford A19."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse


class StanfordPublicationLineageA19Error(ValueError):
    """Raised when DOI or publication metadata violates A19."""


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.casefold() != "a":
            return
        href = dict(attrs).get("href")
        if isinstance(href, str):
            self.links.append(href)


class _PublicationParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.visible_parts: list[str] = []
        self.meta: dict[str, list[str]] = {}
        self._in_title = False
        self._suppressed_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        folded = tag.casefold()
        attributes = {key.casefold(): value for key, value in attrs}
        if folded in {"script", "style", "noscript"}:
            self._suppressed_depth += 1
        if folded == "title":
            self._in_title = True
        if folded == "meta":
            name = attributes.get("name") or attributes.get("property")
            content = attributes.get("content")
            if isinstance(name, str) and isinstance(content, str):
                self.meta.setdefault(name.casefold(), []).append(content.strip())

    def handle_endtag(self, tag: str) -> None:
        folded = tag.casefold()
        if folded in {"script", "style", "noscript"} and self._suppressed_depth:
            self._suppressed_depth -= 1
        if folded == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._suppressed_depth:
            return
        value = " ".join(data.split())
        if not value:
            return
        self.visible_parts.append(value)
        if self._in_title:
            self.title_parts.append(value)


def select_unique_doi_link_a19(
    landing_payload: bytes, *, base_url: str = "https://data.matr.io/8/"
) -> str:
    """Return the sole doi.org link inside the restricted process."""
    try:
        text = landing_payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StanfordPublicationLineageA19Error("landing page is not UTF-8") from exc
    parser = _LinkParser()
    parser.feed(text)
    parser.close()
    candidates = {
        urljoin(base_url, href)
        for href in parser.links
        if urlparse(urljoin(base_url, href)).hostname == "doi.org"
    }
    if len(candidates) != 1:
        raise StanfordPublicationLineageA19Error("landing page does not contain exactly one DOI link")
    return candidates.pop()


def parse_publication_lineage_a19(payload: bytes) -> dict[str, object]:
    """Parse citation metadata and bounded aggregate count statements."""
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StanfordPublicationLineageA19Error("publication page is not UTF-8") from exc
    parser = _PublicationParser()
    parser.feed(text)
    parser.close()

    def first(*keys: str) -> str | None:
        for key in keys:
            values = parser.meta.get(key, [])
            if values:
                return values[0]
        return None

    visible = " ".join(parser.visible_parts)
    selected: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+|[\r\n]+", visible):
        folded = sentence.casefold()
        if not ("181" in folded or "186" in folded):
            continue
        if not any(term in folded for term in ("cell", "formation", "stanford", "batter")):
            continue
        if any(marker in folded for marker in ("_regular_", "_ref_", ".pkl", "cell_id")):
            continue
        selected.append(" ".join(sentence.split()))
    words = " ".join(selected).split()[:200]
    excerpt = " ".join(words)
    folded_excerpt = excerpt.casefold()
    explicit_exclusion = bool(
        ("181" in folded_excerpt and "186" in folded_excerpt)
        and any(term in folded_excerpt for term in ("exclud", "remov", "omit", "duplicate", "reference"))
    )
    author_values = parser.meta.get("citation_author", [])
    return {
        "html_title": " ".join(parser.title_parts),
        "citation_title": first("citation_title", "dc.title", "og:title"),
        "citation_DOI": first("citation_doi", "dc.identifier"),
        "citation_publication_date": first("citation_publication_date", "dc.date"),
        "citation_journal": first("citation_journal_title", "dc.source"),
        "citation_author_count": len(author_values),
        "aggregate_181_or_186_statement_excerpt": excerpt,
        "aggregate_excerpt_word_count": len(words),
        "mentions_181_cells": bool(re.search(r"\b181\s+(?:battery\s+)?cells?\b", folded_excerpt)),
        "mentions_186_cells": bool(re.search(r"\b186\s+(?:battery\s+)?cells?\b", folded_excerpt)),
        "mentions_181_activities_or_tests": bool(re.search(r"\b181\s+(?:activities|tests?|records?)\b", folded_excerpt)),
        "mentions_186_activities_or_tests": bool(re.search(r"\b186\s+(?:activities|tests?|records?)\b", folded_excerpt)),
        "explicit_non_outcome_186_to_181_exclusion_explanation": explicit_exclusion,
        "individual_cell_names_or_tokens_exported": False,
    }
