"""Aggregate-only parser for the exact Stanford first-party landing page."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse


class StanfordFirstPartyLandingA18Error(ValueError):
    """Raised when the landing page violates the frozen A18 parser contract."""


class _LandingParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.visible_parts: list[str] = []
        self.hrefs: list[str] = []
        self.language: str | None = None
        self._in_title = False
        self._suppressed_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        folded = tag.casefold()
        attributes = dict(attrs)
        if folded == "html" and isinstance(attributes.get("lang"), str):
            self.language = attributes["lang"]
        if folded in {"script", "style"}:
            self._suppressed_depth += 1
        if folded == "title":
            self._in_title = True
        if folded == "a" and isinstance(attributes.get("href"), str):
            self.hrefs.append(attributes["href"])

    def handle_endtag(self, tag: str) -> None:
        folded = tag.casefold()
        if folded in {"script", "style"} and self._suppressed_depth:
            self._suppressed_depth -= 1
        if folded == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._suppressed_depth:
            return
        stripped = " ".join(data.split())
        if not stripped:
            return
        self.visible_parts.append(stripped)
        if self._in_title:
            self.title_parts.append(stripped)


def _digest(values: list[str]) -> str:
    return hashlib.sha256(
        json.dumps(values, ensure_ascii=True, separators=(",", ":")).encode()
    ).hexdigest()


def audit_stanford_first_party_landing_a18(
    payload: bytes, *, base_url: str = "https://data.matr.io/8/"
) -> dict[str, object]:
    """Return page and link aggregates without following or exporting hyperlinks."""
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StanfordFirstPartyLandingA18Error("landing page is not UTF-8") from exc
    parser = _LandingParser()
    try:
        parser.feed(text)
        parser.close()
    except Exception as exc:
        raise StanfordFirstPartyLandingA18Error("invalid landing-page HTML") from exc
    normalized_links: list[str] = []
    scheme_counts: Counter[str] = Counter()
    host_counts: Counter[str] = Counter()
    suffix_counts: Counter[str] = Counter()
    base_host = urlparse(base_url).hostname
    candidate_exists = False
    for href in parser.hrefs:
        if "\x00" in href:
            raise StanfordFirstPartyLandingA18Error("unsafe hyperlink")
        absolute = urljoin(base_url, href)
        parsed = urlparse(absolute)
        scheme = parsed.scheme.casefold() or "relative"
        host = (parsed.hostname or "").casefold()
        path = parsed.path.casefold()
        normalized_links.append(absolute)
        scheme_counts[scheme] += 1
        host_counts["same_host" if host == base_host else "other_host"] += 1
        suffix_match = re.search(r"(\.[a-z0-9]{1,8})$", path)
        suffix_counts[suffix_match.group(1) if suffix_match else "no_suffix"] += 1
        candidate_exists = candidate_exists or any(
            marker in absolute.casefold()
            for marker in ("doi.org", "paper", "article", "publication", "supplement", ".pdf")
        )
    unique_links = sorted(set(normalized_links))
    visible_text = " ".join(parser.visible_parts)
    statements: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+|[\r\n]+", visible_text):
        folded = sentence.casefold()
        if "stanford" not in folded or not ("181" in folded or "186" in folded):
            continue
        if any(marker in folded for marker in ("_regular_", "_ref_", ".pkl", "cell_id")):
            continue
        statements.append(" ".join(sentence.split()))
    words = " ".join(statements).split()
    if len(words) > 100:
        words = words[:100]
    aggregate_excerpt = " ".join(words)
    return {
        "html_title": " ".join(parser.title_parts),
        "page_language": parser.language,
        "hyperlink_count": len(normalized_links),
        "unique_hyperlink_count": len(unique_links),
        "hyperlink_scheme_counts": dict(sorted(scheme_counts.items())),
        "hyperlink_host_counts": dict(sorted(host_counts.items())),
        "hyperlink_suffix_counts": dict(sorted(suffix_counts.items())),
        "sorted_hyperlink_set_sha256": _digest(unique_links),
        "aggregate_181_or_186_statement_excerpt": aggregate_excerpt,
        "aggregate_excerpt_word_count": len(words),
        "first_party_paper_documentation_or_supplement_candidate_exists": candidate_exists,
        "individual_hyperlinks_exported": False,
        "hyperlinks_followed": False,
        "individual_cell_filenames_or_identity_tokens_exported": False,
    }
