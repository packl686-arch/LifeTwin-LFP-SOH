from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

import pytest

from lifetwin.experiments.reproducibility_checkpoint import (
    MICHIGAN_PUBLIC_CANDIDATE_PATHS,
    MICHIGAN_PUBLIC_FORBIDDEN_PATHS,
    build_inventory,
    classify_untracked_path,
    minimum_a35r1_checkpoint_paths,
    write_inventory_exclusive,
)


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_path_classification_is_fail_closed_for_machine_results() -> None:
    assert classify_untracked_path(".tmp_pytest_example/a.txt") == "scratch"
    assert (
        classify_untracked_path("src/lifetwin/new_module.py")
        == "canonical_source_or_test_candidate"
    )
    assert (
        classify_untracked_path(
            "research/early_cycle_shift/q1_protocol_v2/protocol.json"
        )
        == "protocol_candidate"
    )
    assert (
        classify_untracked_path(
            "research/early_cycle_shift/q1_v2_outputs/individual_rows.csv"
        )
        == "machine_result_or_state_candidate_requires_exact_allowlist"
    )


def test_pointer_parent_segments_are_lexically_normalised(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    pointer = root / (
        "research/early_cycle_shift/q1_v2_outputs/"
        "CURRENT_RESEARCH_STATE_POINTER.json"
    )
    _write(
        pointer,
        json.dumps(
            {"protocol_pointer": "../q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"}
        ),
    )

    paths = minimum_a35r1_checkpoint_paths(root)

    assert (
        "research/early_cycle_shift/q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json"
        in paths
    )
    assert all("/../" not in path for path in paths)


def test_individual_michigan_rows_are_never_checkpoint_candidates(tmp_path: Path) -> None:
    paths = set(minimum_a35r1_checkpoint_paths(tmp_path))

    assert MICHIGAN_PUBLIC_CANDIDATE_PATHS <= paths
    assert MICHIGAN_PUBLIC_FORBIDDEN_PATHS.isdisjoint(paths)


def test_inventory_is_read_only_and_external_root_is_not_enumerated(
    tmp_path: Path,
) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init")
    _git(root, "config", "user.email", "test@example.invalid")
    _git(root, "config", "user.name", "Test")
    _write(root / ".gitignore", ".tmp_pytest_*/\n.pytest_*/\n.review_tmp_*/\n.tmp_submission_builder_*/\n.tmp_v*_supervisor_review/\n.tmp_uv_cache_*/\n")
    _write(root / "tracked.txt", "tracked\n")
    _git(root, "add", ".gitignore", "tracked.txt")
    _git(root, "commit", "-m", "fixture")
    _write(root / "src/lifetwin/new.py", "VALUE = 1\n")
    external = tmp_path / "external"
    _write(external / "private" / "secret.txt", "do not enumerate\n")

    before = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*"))
    report = build_inventory(
        root,
        external_data_root=external,
        snapshot_time="2026-08-25T03:00:00+08:00",
    )
    after = sorted(path.relative_to(tmp_path).as_posix() for path in tmp_path.rglob("*"))

    assert before == after
    assert (
        report["external_data_boundary"][
            "recursive_enumeration_performed_by_inventory_script"
        ]
        is False
    )
    assert report["external_data_boundary"]["eligible_for_git_or_public_release"] is False
    assert report["actions_performed_by_inventory_script"] == {
        "files_deleted": False,
        "files_moved": False,
        "git_staged": False,
        "git_committed": False,
        "git_pushed": False,
        "external_data_recursively_enumerated": False,
    }


def test_release_manifest_drift_detects_changed_member(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init")
    _git(root, "config", "user.email", "test@example.invalid")
    _git(root, "config", "user.name", "Test")
    _write(root / ".gitignore", ".tmp_pytest_*/\n.pytest_*/\n.review_tmp_*/\n.tmp_submission_builder_*/\n.tmp_v*_supervisor_review/\n.tmp_uv_cache_*/\n")
    _write(root / "member.txt", "before\n")
    policy = root / (
        "research/early_cycle_shift/reproducibility/"
        "PAPER_RELEASE_POLICY_V2_20260823.json"
    )
    _write(policy, json.dumps({"policy_id": "fixture"}) + "\n")
    manifest_dir = root / (
        "research/early_cycle_shift/week20_outputs/"
        "reproducibility_manifest_v2_a6"
    )
    inventory = manifest_dir / "paper_release_candidate_inventory.csv"
    _write(
        inventory,
        "path,sha256\nmember.txt," + "0" * 64 + "\n",
    )
    import hashlib

    manifest = {
        "schema_version": "fixture",
        "policy_sha256": hashlib.sha256(policy.read_bytes()).hexdigest(),
        "inventory_file": inventory.name,
        "inventory_sha256": hashlib.sha256(inventory.read_bytes()).hexdigest(),
        "file_count": 1,
        "action_performed": "hash_only",
        "source_revision_binding": {"untracked_file_count": 1},
    }
    _write(
        manifest_dir / "paper_release_candidate_manifest.json",
        json.dumps(manifest) + "\n",
    )
    _git(root, "add", ".")
    _git(root, "commit", "-m", "fixture")

    report = build_inventory(root, snapshot_time="2026-08-25T03:00:00+08:00")
    mismatches = report["release_manifest_drift"]["inventory_member_mismatches"]

    assert mismatches == [{"kind": "hash_mismatch", "path": "member.txt"}]


def test_exclusive_writer_uses_program_clock_and_never_overwrites(
    tmp_path: Path,
) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init")
    _git(root, "config", "user.email", "test@example.invalid")
    _git(root, "config", "user.name", "Test")
    _write(
        root / ".gitignore",
        ".tmp_pytest_*/\n.pytest_*/\n.review_tmp_*/\n"
        ".tmp_submission_builder_*/\n.tmp_v*_supervisor_review/\n"
        ".tmp_uv_cache_*/\n",
    )
    _write(root / "tracked.txt", "tracked\n")
    _git(root, "add", ".")
    _git(root, "commit", "-m", "fixture")
    output = root / "snapshot.json"
    before = datetime.now(timezone.utc)

    payload = write_inventory_exclusive(output, root)
    after = datetime.now(timezone.utc)

    written = json.loads(output.read_text(encoding="utf-8"))
    observed = datetime.fromisoformat(written["snapshot_time"])
    assert before <= observed.astimezone(timezone.utc) <= after
    assert payload == written
    assert written["snapshot_time_source"] == (
        "program_clock_after_read_only_inventory_before_exclusive_write"
    )
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        write_inventory_exclusive(output, root)
