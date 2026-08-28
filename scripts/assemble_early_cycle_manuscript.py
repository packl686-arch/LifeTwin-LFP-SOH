from __future__ import annotations

import argparse
from pathlib import Path


PREFERRED_TITLE = (
    "When Selective Battery Lifetime Prediction Fails under Complete Dataset "
    "Shift: A Leakage-Controlled and Auditable Development Benchmark"
)


def _between(text: str, start: str, end: str) -> str:
    try:
        left = text.index(start)
        right = text.index(end, left + len(start))
    except ValueError as exc:
        raise ValueError(f"required manuscript marker missing: {exc}") from exc
    return text[left:right].strip()


def _from(text: str, start: str) -> str:
    try:
        left = text.index(start)
    except ValueError as exc:
        raise ValueError(f"required manuscript marker missing: {start}") from exc
    return text[left:].strip()


def assemble(methods_results: str, narrative: str) -> str:
    highlights = _between(narrative, "## Highlights", "## Abstract")
    abstract = _between(narrative, "## Abstract", "## Keywords")
    keywords = _between(narrative, "## Keywords", "## 1. Introduction")
    introduction = _between(narrative, "## 1. Introduction", "## 4. Discussion")
    methods_and_results = _between(
        methods_results,
        "## 2. Methods",
        "## Data and code availability statement (draft)",
    )
    discussion_conclusions = _between(
        narrative,
        "## 4. Discussion",
        "## Plain-language take-away for the project team (not for the submitted article)",
    )
    availability = _from(
        methods_results, "## Data and code availability statement (draft)"
    )
    sections = [
        f"# {PREFERRED_TITLE}",
        "**Full manuscript:** Version 1  ",
        "**Assembly date:** 23 August 2026  ",
        "**Evidence cut-off:** 23 August 2026  ",
        "**Evidence role:** Development-only retrospective benchmark; not external confirmation",
        highlights,
        abstract,
        keywords,
        introduction,
        methods_and_results,
        discussion_conclusions,
        availability,
        (
            "## References\n\n"
            "References are rendered from "
            "`research/early_cycle_shift/literature/references.bib`."
        ),
    ]
    result = "\n\n".join(section.strip() for section in sections) + "\n"
    required_once = (
        "## Abstract",
        "## 1. Introduction",
        "## 2. Methods",
        "## 3. Results",
        "## 4. Discussion",
        "## 5. Conclusions",
        "## References",
    )
    for marker in required_once:
        if result.count(marker) != 1:
            raise ValueError(f"assembled marker count changed: {marker}")
    if "Plain-language take-away" in result or "Candidate titles" in result:
        raise ValueError("internal editorial content leaked into the full manuscript")
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Deterministically assemble the LifeTwin full manuscript."
    )
    parser.add_argument("--methods-results", required=True, type=Path)
    parser.add_argument("--narrative", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    methods_results = args.methods_results.read_text(encoding="utf-8")
    narrative = args.narrative.read_text(encoding="utf-8")
    output = assemble(methods_results, narrative)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(output, encoding="utf-8", newline="\n")
    print(f"assembled={args.output}")
    print(f"characters={len(output)}")


if __name__ == "__main__":
    main()
