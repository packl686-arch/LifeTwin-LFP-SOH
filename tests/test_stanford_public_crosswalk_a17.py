import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from lifetwin.data.stanford_public_crosswalk_a17 import (
    StanfordPublicCrosswalkA17Error,
    audit_stanford_public_crosswalk_a17,
    parse_git_tree_aggregate,
    parse_official_split_tokens,
)


def _tree() -> bytes:
    return json.dumps(
        {
            "truncated": False,
            "tree": [
                {"path": "aging_conditions.py", "type": "blob", "sha": "a" * 40},
                {"path": "data/Stanford.md", "type": "blob", "sha": "b" * 40},
            ],
        }
    ).encode()


def _source(train: list[str], validation: list[str], test: list[str]) -> bytes:
    return (
        f"Stanford_train_files = {train!r}\n"
        f"Stanford_val_files = {validation!r}\n"
        f"Stanford_test_files = {test!r}\n"
        "raise RuntimeError('must never execute')\n"
    ).encode()


def _archive(path: Path, tokens: list[str]) -> None:
    with ZipFile(path, "w") as archive:
        for token in tokens:
            archive.writestr(f"wrapper/{token}.pkl", b"opaque")


def test_a17_exact_public_list_and_reference_mismatch_without_name_export(
    tmp_path: Path,
) -> None:
    primary_tokens = ["Stanford_regular_1", "Stanford_regular_2", "Stanford_regular_3"]
    reference_tokens = ["Stanford_regular_1", "Stanford_ref_a", "Stanford_ref_b", "Stanford_ref_c"]
    primary = tmp_path / "primary.zip"
    reference = tmp_path / "reference.zip"
    _archive(primary, primary_tokens)
    _archive(reference, reference_tokens)
    result = audit_stanford_public_crosswalk_a17(
        tree_payload=_tree(),
        aging_conditions_source=_source(primary_tokens[:1], primary_tokens[1:2], primary_tokens[2:]),
        primary_181_archive=primary,
        reference_41_archive=reference,
    )
    assert result["official_list_exactly_matches_181_wrapper"] is True
    assert result["A16_three_mismatches_all_reference_category"] is True
    assert result["A16_representation_metadata_gate_remains"] == "failed"
    assert result["development_family_count_increment"] == 0
    assert all(token not in repr(result) for token in primary_tokens + reference_tokens)


def test_a17_ast_is_parsed_but_never_executed() -> None:
    aggregate, tokens = parse_official_split_tokens(
        _source(["Stanford_regular_1.pkl"], [], [])
    )
    assert aggregate["unique_token_count"] == 1
    assert aggregate["source_executed"] is False
    assert tokens == {"stanford_regular_1"}


def test_a17_requires_all_three_literal_splits() -> None:
    with pytest.raises(StanfordPublicCrosswalkA17Error, match="incomplete"):
        parse_official_split_tokens(b"Stanford_train_files = []\n")
    with pytest.raises(StanfordPublicCrosswalkA17Error, match="literal"):
        parse_official_split_tokens(
            b"Stanford_train_files = make()\nStanford_val_files = []\nStanford_test_files = []\n"
        )


def test_a17_rejects_truncated_or_invalid_git_tree() -> None:
    with pytest.raises(StanfordPublicCrosswalkA17Error, match="truncated"):
        parse_git_tree_aggregate(json.dumps({"truncated": True, "tree": []}).encode())
    with pytest.raises(StanfordPublicCrosswalkA17Error, match="object SHA"):
        parse_git_tree_aggregate(
            json.dumps(
                {"truncated": False, "tree": [{"path": "x", "type": "blob", "sha": "bad"}]}
            ).encode()
        )


def test_a17_rejects_unsafe_or_duplicate_local_identity(tmp_path: Path) -> None:
    primary = tmp_path / "primary.zip"
    reference = tmp_path / "reference.zip"
    with ZipFile(primary, "w") as archive:
        archive.writestr("../escape.pkl", b"opaque")
    _archive(reference, ["safe"])
    with pytest.raises(StanfordPublicCrosswalkA17Error, match="unsafe"):
        audit_stanford_public_crosswalk_a17(
            tree_payload=_tree(),
            aging_conditions_source=_source([], [], []),
            primary_181_archive=primary,
            reference_41_archive=reference,
        )
