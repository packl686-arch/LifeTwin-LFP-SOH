"""Outcome-free Stanford public-list crosswalk under the frozen A17 contract."""

from __future__ import annotations

import ast
import hashlib
import json
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any, Mapping
from zipfile import ZipFile


EXPECTED_SPLIT_NAMES = (
    "Stanford_train_files",
    "Stanford_val_files",
    "Stanford_test_files",
)


class StanfordPublicCrosswalkA17Error(ValueError):
    """Raised when a public or local identity structure violates A17."""


def _digest(values: list[str]) -> str:
    return hashlib.sha256(
        json.dumps(values, ensure_ascii=True, separators=(",", ":")).encode()
    ).hexdigest()


def _identity_token(value: str) -> str:
    if not value or "\x00" in value or "\\" in value or value.startswith("/"):
        raise StanfordPublicCrosswalkA17Error("unsafe identity path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in ("", ".", "..") for part in path.parts):
        raise StanfordPublicCrosswalkA17Error("unsafe identity path")
    if ":" in path.parts[0]:
        raise StanfordPublicCrosswalkA17Error("drive-qualified identity path")
    token = path.stem.casefold()
    if not token:
        raise StanfordPublicCrosswalkA17Error("empty identity token")
    return token


def _category(token: str) -> str:
    if "_ref_" in token:
        return "reference"
    if "_regular_" in token:
        return "regular"
    return "other"


def parse_git_tree_aggregate(payload: bytes) -> dict[str, Any]:
    """Validate the pinned Git tree response and return path-free aggregates."""
    try:
        document = json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise StanfordPublicCrosswalkA17Error("invalid Git tree JSON") from exc
    if not isinstance(document, Mapping) or document.get("truncated") is not False:
        raise StanfordPublicCrosswalkA17Error("Git tree is absent or truncated")
    entries = document.get("tree")
    if not isinstance(entries, list):
        raise StanfordPublicCrosswalkA17Error("Git tree entries are absent")
    normalized: list[str] = []
    candidate_paths: list[str] = []
    for entry in entries:
        if not isinstance(entry, Mapping):
            raise StanfordPublicCrosswalkA17Error("invalid Git tree entry")
        path = entry.get("path")
        kind = entry.get("type")
        sha = entry.get("sha")
        if not isinstance(path, str) or not isinstance(kind, str) or not isinstance(sha, str):
            raise StanfordPublicCrosswalkA17Error("incomplete Git tree entry")
        if len(sha) != 40 or any(character not in "0123456789abcdef" for character in sha):
            raise StanfordPublicCrosswalkA17Error("invalid Git object SHA")
        _identity_token(path)
        normalized.append(f"{path.casefold()}\0{kind}\0{sha}")
        if "stanford" in path.casefold():
            candidate_paths.append(path.casefold())
    if len(normalized) != len(set(normalized)):
        raise StanfordPublicCrosswalkA17Error("duplicate Git tree metadata entry")
    normalized.sort()
    candidate_paths.sort()
    return {
        "entry_count": len(normalized),
        "tree_metadata_sha256": _digest(normalized),
        "stanford_related_candidate_path_count": len(candidate_paths),
        "stanford_related_candidate_path_set_sha256": _digest(candidate_paths),
        "individual_paths_exported": False,
    }


def parse_official_split_tokens(source: bytes) -> tuple[dict[str, Any], set[str]]:
    """Parse only three literal filename-list assignments; never execute source."""
    try:
        text = source.decode("utf-8")
        module = ast.parse(text)
    except (UnicodeDecodeError, SyntaxError) as exc:
        raise StanfordPublicCrosswalkA17Error("invalid aging_conditions.py") from exc
    discovered: dict[str, list[str]] = {}
    for node in module.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name) or target.id not in EXPECTED_SPLIT_NAMES:
            continue
        if target.id in discovered:
            raise StanfordPublicCrosswalkA17Error("duplicate Stanford split assignment")
        try:
            value = ast.literal_eval(node.value)
        except (ValueError, TypeError, SyntaxError) as exc:
            raise StanfordPublicCrosswalkA17Error(
                "Stanford split is not a literal"
            ) from exc
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            raise StanfordPublicCrosswalkA17Error("Stanford split is not a string list")
        discovered[target.id] = value
    if set(discovered) != set(EXPECTED_SPLIT_NAMES):
        raise StanfordPublicCrosswalkA17Error("required Stanford splits are incomplete")
    split_tokens = {
        name: [_identity_token(value) for value in discovered[name]]
        for name in EXPECTED_SPLIT_NAMES
    }
    flattened = [token for name in EXPECTED_SPLIT_NAMES for token in split_tokens[name]]
    unique_tokens = set(flattened)
    sorted_tokens = sorted(unique_tokens)
    return (
        {
            "split_counts": {
                "train": len(split_tokens["Stanford_train_files"]),
                "validation": len(split_tokens["Stanford_val_files"]),
                "test": len(split_tokens["Stanford_test_files"]),
            },
            "listed_token_count": len(flattened),
            "unique_token_count": len(unique_tokens),
            "duplicate_token_count": len(flattened) - len(unique_tokens),
            "token_set_sha256": _digest(sorted_tokens),
            "category_counts": dict(sorted(Counter(map(_category, sorted_tokens)).items())),
            "individual_filenames_or_tokens_exported": False,
            "source_executed": False,
        },
        unique_tokens,
    )


def _zip_identity_tokens(path: Path) -> set[str]:
    tokens: set[str] = set()
    with ZipFile(path, "r") as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            if PurePosixPath(info.filename).suffix.casefold() != ".pkl":
                continue
            token = _identity_token(info.filename)
            if token in tokens:
                raise StanfordPublicCrosswalkA17Error(
                    "duplicate case-insensitive ZIP identity token"
                )
            tokens.add(token)
    return tokens


def _category_counts(tokens: set[str]) -> dict[str, int]:
    counts = Counter(map(_category, tokens))
    return {category: counts.get(category, 0) for category in ("regular", "reference", "other")}


def audit_stanford_public_crosswalk_a17(
    *,
    tree_payload: bytes,
    aging_conditions_source: bytes,
    primary_181_archive: str | Path,
    reference_41_archive: str | Path,
) -> dict[str, Any]:
    """Compare public list metadata with local wrapper names without payload access."""
    tree = parse_git_tree_aggregate(tree_payload)
    official, official_tokens = parse_official_split_tokens(aging_conditions_source)
    primary_tokens = _zip_identity_tokens(Path(primary_181_archive))
    reference_tokens = _zip_identity_tokens(Path(reference_41_archive))
    official_overlap = official_tokens & primary_tokens
    old_overlap = reference_tokens & primary_tokens
    old_missing = reference_tokens - primary_tokens
    overlap_by_category: dict[str, dict[str, int]] = {}
    for category in ("regular", "reference", "other"):
        primary_category = {token for token in primary_tokens if _category(token) == category}
        reference_category = {
            token for token in reference_tokens if _category(token) == category
        }
        overlap_by_category[category] = {
            "primary_181_count": len(primary_category),
            "reference_41_count": len(reference_category),
            "overlap_count": len(primary_category & reference_category),
            "reference_not_in_primary_count": len(reference_category - primary_category),
        }
    exact_match = official_tokens == primary_tokens
    three_old_mismatches_all_reference = (
        len(old_missing) == 3 and all(_category(token) == "reference" for token in old_missing)
    )
    if exact_match and three_old_mismatches_all_reference:
        interpretation = (
            "pinned_official_split_list_matches_181_wrapper_and_A16_three_missing_"
            "reference_tokens_are_consistent_with_reference_cell_representation_mismatch"
        )
    elif exact_match:
        interpretation = "pinned_official_split_list_matches_181_wrapper_only"
    else:
        interpretation = "public_list_and_processed_wrapper_identity_mismatch_remains"
    return {
        "computation_status": "completed",
        "git_tree_aggregate": tree,
        "official_split_aggregate": official,
        "primary_181_category_counts": _category_counts(primary_tokens),
        "reference_41_category_counts": _category_counts(reference_tokens),
        "official_to_primary_overlap_count": len(official_overlap),
        "official_list_exactly_matches_181_wrapper": exact_match,
        "official_tokens_not_in_primary_count": len(official_tokens - primary_tokens),
        "primary_tokens_not_in_official_count": len(primary_tokens - official_tokens),
        "reference_41_to_primary_overlap_count": len(old_overlap),
        "reference_41_to_primary_overlap_by_category": overlap_by_category,
        "A16_three_mismatches_all_reference_category": three_old_mismatches_all_reference,
        "mechanism_interpretation": interpretation,
        "A16_representation_metadata_gate_remains": "failed",
        "first_party_activity_cell_count": 186,
        "processed_wrapper_advertised_cell_count": 181,
        "unresolved_first_party_minus_processed_count": 5,
        "individual_public_filenames_local_member_paths_or_tokens_exported": False,
        "member_payloads_or_pickle_opcodes_read": False,
        "numeric_or_outcome_values_seen": False,
        "aggregate_L80_support_seen": False,
        "scientific_support_status": "not_evaluated",
        "measurement_comparability_status": "not_evaluated",
        "development_family_count_increment": 0,
        "training_authorized": False,
    }
