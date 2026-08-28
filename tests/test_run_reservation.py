from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import threading

import pytest

from lifetwin.experiments import run_reservation


IMPLEMENTATION_SHA256 = "a" * 64
PROTOCOL_SHA256 = "b" * 64


def _reserve(
    root: Path,
    basename: str = "future_run_a1",
    *,
    run_id: str | None = None,
    stdout_path: str | os.PathLike[str] | None = None,
    stderr_path: str | os.PathLike[str] | None = None,
):
    return run_reservation.reserve_run(
        root,
        basename=basename,
        run_id=basename if run_id is None else run_id,
        implementation_sha256=IMPLEMENTATION_SHA256,
        protocol_sha256=PROTOCOL_SHA256,
        stdout_path=(
            root / "logs" / f"{basename}.stdout.log"
            if stdout_path is None
            else stdout_path
        ),
        stderr_path=(
            root / "logs" / f"{basename}.stderr.log"
            if stderr_path is None
            else stderr_path
        ),
        argv=["python", "-m", "future_runner", "--run-id", basename],
        cwd=root,
    )


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_reservation_is_durable_before_inprogress_creation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed: dict[str, bool] = {}
    real_state_conflicts = run_reservation._state_conflicts

    def inspect_after_started(root: Path, basename: str) -> list[Path]:
        if not observed:
            reservation = root / f"{basename}.reservation"
            started = reservation / run_reservation.RUN_STARTED_FILENAME
            digest = reservation / run_reservation.RESERVATION_HASH_FILENAME
            observed["started_exists"] = started.is_file()
            observed["hash_exists"] = digest.is_file()
            observed["inprogress_absent"] = not any(
                root.glob(f"{basename}.inprogress-*")
            )
        return real_state_conflicts(root, basename)

    monkeypatch.setattr(run_reservation, "_state_conflicts", inspect_after_started)

    reservation = _reserve(tmp_path)

    assert observed == {
        "started_exists": True,
        "hash_exists": True,
        "inprogress_absent": True,
    }
    assert reservation.inprogress_directory.is_dir()


def test_started_record_contains_required_audit_fields(tmp_path: Path) -> None:
    reservation = _reserve(tmp_path)
    started_bytes = reservation.started_record.read_bytes()
    started = json.loads(started_bytes)

    assert started["event"] == "RUN_STARTED"
    assert started["run_id"] == "future_run_a1"
    assert started["pid"] == os.getpid()
    assert started["argv"] == [
        "python",
        "-m",
        "future_runner",
        "--run-id",
        "future_run_a1",
    ]
    assert started["command"]
    assert started["command_format"] in {
        "windows_list2cmdline",
        "posix_shell_escaped",
    }
    assert started["working_directory"] == str(tmp_path)
    assert started["implementation_sha256"] == IMPLEMENTATION_SHA256
    assert started["protocol_sha256"] == PROTOCOL_SHA256
    assert started["stdout_path"].endswith("future_run_a1.stdout.log")
    assert started["stderr_path"].endswith("future_run_a1.stderr.log")
    assert Path(started["stdout_path"]).is_absolute()
    assert Path(started["stderr_path"]).is_absolute()
    assert started["stdout_path"] != started["stderr_path"]
    assert started["log_target_semantics"] == (
        "immutable_metadata_targets_only_future_runner_or_wrapper_must_create_and_write"
    )
    assert started["log_capture_performed_by_reservation_tool"] is False
    assert started["started_at_utc"].endswith("Z")
    assert started["started_at_local"]
    assert started["local_timezone"]
    assert hashlib.sha256(started_bytes).hexdigest() == (reservation.reservation_sha256)
    assert (
        reservation.reservation_hash_record.read_text(encoding="ascii").strip()
        == reservation.reservation_sha256
    )


@pytest.mark.parametrize("terminal_name", ["FAILED.json", "COMPLETE.json"])
def test_existing_terminal_state_is_rejected_and_claim_remains(
    tmp_path: Path,
    terminal_name: str,
) -> None:
    final = tmp_path / "future_run_a1"
    final.mkdir()
    (final / terminal_name).write_text("{}\n", encoding="utf-8")

    with pytest.raises(run_reservation.RunAlreadyExistsError, match="prior"):
        _reserve(tmp_path)

    reservation = tmp_path / "future_run_a1.reservation"
    assert (reservation / "RUN_STARTED.json").is_file()
    assert (reservation / "RESERVATION_REJECTED.json").is_file()
    assert not any(tmp_path.glob("future_run_a1.inprogress-*"))


def test_unmarked_final_directory_is_also_rejected(tmp_path: Path) -> None:
    (tmp_path / "future_run_a1").mkdir()

    with pytest.raises(run_reservation.RunAlreadyExistsError, match="prior"):
        _reserve(tmp_path)

    assert (tmp_path / "future_run_a1.reservation").is_dir()
    assert not any(tmp_path.glob("future_run_a1.inprogress-*"))


def test_stale_pid_inprogress_is_never_reclaimed(tmp_path: Path) -> None:
    stale = tmp_path / f"future_run_a1.inprogress-{os.getpid()}"
    stale.mkdir()

    with pytest.raises(run_reservation.RunAlreadyExistsError, match="prior"):
        _reserve(tmp_path)

    assert stale.is_dir()
    assert (tmp_path / "future_run_a1.reservation").is_dir()


def test_existing_reservation_is_never_reused(tmp_path: Path) -> None:
    existing = tmp_path / "future_run_a1.reservation"
    existing.mkdir()

    with pytest.raises(
        run_reservation.RunAlreadyExistsError,
        match="irrevocable reservation",
    ):
        _reserve(tmp_path)

    assert list(existing.iterdir()) == []
    assert not any(tmp_path.glob("future_run_a1.inprogress-*"))


def test_concurrent_double_start_has_exactly_one_winner(tmp_path: Path) -> None:
    barrier = threading.Barrier(2)

    def compete() -> str:
        barrier.wait(timeout=5)
        try:
            _reserve(tmp_path)
        except run_reservation.RunAlreadyExistsError:
            return "rejected"
        return "reserved"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: compete(), range(2)))

    assert sorted(results) == ["rejected", "reserved"]
    assert len(list(tmp_path.glob("future_run_a1.reservation"))) == 1
    assert len(list(tmp_path.glob("future_run_a1.inprogress-*"))) == 1


@pytest.mark.parametrize("status", ["COMPLETE", "FAILED"])
def test_finalize_verifies_and_preserves_reservation_in_terminal_metadata(
    tmp_path: Path,
    status: str,
) -> None:
    reservation = _reserve(tmp_path)
    synthetic_path = reservation.inprogress_directory / "synthetic.txt"
    synthetic_path.write_text(
        "synthetic-only\n",
        encoding="utf-8",
    )
    synthetic_bytes = synthetic_path.read_bytes()

    marker = run_reservation.finalize_run(
        reservation,
        status=status,
        details={"synthetic_test": True},
    )

    terminal = _json(marker)
    assert marker == reservation.final_directory / f"{status}.json"
    assert terminal["event"] == status
    assert terminal["reservation_integrity_verified"] is True
    assert terminal["terminal_status_scope"] == (
        "engineering_run_lifecycle_only_not_scientific_success"
    )
    assert terminal["reservation"]["sha256"] == (reservation.reservation_sha256)
    assert terminal["reservation"]["run_started"] == _json(reservation.started_record)
    assert terminal["details"] == {"synthetic_test": True}
    assert terminal["payload_manifest"] == "PAYLOAD_MANIFEST.json"
    assert terminal["payload_file_count"] == 1
    manifest_path = reservation.final_directory / "PAYLOAD_MANIFEST.json"
    manifest = _json(manifest_path)
    assert (
        terminal["payload_manifest_sha256"]
        == hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    )
    assert manifest["payload_entries"] == [
        {
            "relative_path": "synthetic.txt",
            "sha256": hashlib.sha256(synthetic_bytes).hexdigest(),
            "size_bytes": len(synthetic_bytes),
        }
    ]
    assert reservation.reservation_directory.is_dir()
    assert not reservation.inprogress_directory.exists()
    assert (reservation.final_directory / "synthetic.txt").is_file()
    assert run_reservation.verify_finalized_run(reservation.final_directory) == terminal


def test_finalize_rejects_tampered_started_record(tmp_path: Path) -> None:
    reservation = _reserve(tmp_path)
    reservation.started_record.write_text("{}\n", encoding="utf-8")

    with pytest.raises(
        run_reservation.ReservationIntegrityError,
        match="hash mismatch",
    ):
        run_reservation.finalize_run(reservation, status="FAILED")

    assert reservation.inprogress_directory.is_dir()
    assert not reservation.final_directory.exists()
    assert not (reservation.inprogress_directory / "FAILED.json").exists()


def test_concurrent_finalize_has_one_terminal_winner(tmp_path: Path) -> None:
    reservation = _reserve(tmp_path)
    barrier = threading.Barrier(2)

    def compete(status: str) -> str:
        barrier.wait(timeout=5)
        try:
            run_reservation.finalize_run(reservation, status=status)
        except run_reservation.RunReservationError:
            return "rejected"
        return status

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(compete, ["COMPLETE", "FAILED"]))

    assert results.count("rejected") == 1
    winners = [result for result in results if result != "rejected"]
    assert len(winners) == 1
    assert (reservation.final_directory / f"{winners[0]}.json").is_file()
    losing_status = "FAILED" if winners[0] == "COMPLETE" else "COMPLETE"
    assert not (reservation.final_directory / f"{losing_status}.json").exists()


def test_terminal_marker_is_last_write_and_is_rehashed_after_publish(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reservation = _reserve(tmp_path)
    writes: list[str] = []
    real_write_exclusive = run_reservation._write_exclusive

    def record_write(path: Path, payload: bytes) -> None:
        writes.append(path.name)
        real_write_exclusive(path, payload)

    monkeypatch.setattr(run_reservation, "_write_exclusive", record_write)

    marker = run_reservation.finalize_run(reservation, status="COMPLETE")

    assert writes == [
        "FINALIZE_STARTED.json",
        "PAYLOAD_MANIFEST.json",
        "COMPLETE.json",
    ]
    assert hashlib.sha256(marker.read_bytes()).hexdigest()


def test_post_publish_terminal_hash_mismatch_is_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reservation = _reserve(tmp_path)
    real_publish = run_reservation.publish_directory

    def corrupt_after_publish(source: Path, destination: Path) -> int:
        attempts = real_publish(source, destination)
        (destination / "COMPLETE.json").write_text("tampered\n", encoding="utf-8")
        return attempts

    monkeypatch.setattr(run_reservation, "publish_directory", corrupt_after_publish)

    with pytest.raises(
        run_reservation.ReservationIntegrityError,
        match="terminal marker hash mismatch",
    ):
        run_reservation.finalize_run(reservation, status="COMPLETE")


@pytest.mark.parametrize("mutation", ["add", "delete", "modify"])
def test_published_payload_mutation_is_detected(
    tmp_path: Path,
    mutation: str,
) -> None:
    reservation = _reserve(tmp_path)
    payload = reservation.inprogress_directory / "payload.txt"
    payload.write_text("sealed\n", encoding="utf-8")
    run_reservation.finalize_run(reservation, status="COMPLETE")

    if mutation == "add":
        (reservation.final_directory / "late.txt").write_text(
            "late\n", encoding="utf-8"
        )
    elif mutation == "delete":
        (reservation.final_directory / "payload.txt").unlink()
    else:
        (reservation.final_directory / "payload.txt").write_text(
            "changed\n", encoding="utf-8"
        )

    with pytest.raises(
        run_reservation.ReservationIntegrityError,
        match="payload differs",
    ):
        run_reservation.verify_finalized_run(reservation.final_directory)


def test_payload_change_during_manifest_seal_fails_before_terminal(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reservation = _reserve(tmp_path)
    payload = reservation.inprogress_directory / "payload.txt"
    payload.write_text("before\n", encoding="utf-8")
    real_write = run_reservation._write_exclusive

    def mutate_after_manifest(path: Path, content: bytes) -> None:
        real_write(path, content)
        if path.name == run_reservation.PAYLOAD_MANIFEST_FILENAME:
            payload.write_text("after\n", encoding="utf-8")

    monkeypatch.setattr(run_reservation, "_write_exclusive", mutate_after_manifest)

    with pytest.raises(
        run_reservation.ReservationIntegrityError,
        match="changed while finalization",
    ):
        run_reservation.finalize_run(reservation, status="FAILED")

    assert not (reservation.inprogress_directory / "FAILED.json").exists()
    assert not reservation.final_directory.exists()


def test_preexisting_lifecycle_file_prevents_finalize(tmp_path: Path) -> None:
    reservation = _reserve(tmp_path)
    (reservation.inprogress_directory / "PAYLOAD_MANIFEST.json").write_text(
        "{}\n", encoding="utf-8"
    )

    with pytest.raises(
        run_reservation.RunAlreadyExistsError,
        match="reserved lifecycle",
    ):
        run_reservation.finalize_run(reservation, status="FAILED")

    assert reservation.inprogress_directory.is_dir()
    assert not reservation.final_directory.exists()


@pytest.mark.parametrize(
    "basename",
    [
        "",
        ".",
        "..",
        " nested",
        "nested ",
        "nested\nrun",
        "nested/run",
        "nested\\run",
        "unsafe:name",
        "unsafe*name",
        "CON",
        "NUL.txt",
        "trailing.",
        "run.reservation",
    ],
)
def test_unsafe_basename_is_rejected_without_creating_state(
    tmp_path: Path,
    basename: str,
) -> None:
    with pytest.raises(ValueError, match="basename"):
        _reserve(tmp_path, basename=basename)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "run_id",
    ["", " ", " leading", "trailing ", "line\nbreak", "tab\tinside", "nul\0inside"],
)
def test_abnormal_run_id_is_rejected_without_creating_state(
    tmp_path: Path,
    run_id: str,
) -> None:
    with pytest.raises(ValueError, match="run_id"):
        _reserve(tmp_path, run_id=run_id)

    assert list(tmp_path.iterdir()) == []


def test_stdout_and_stderr_must_resolve_to_different_paths(tmp_path: Path) -> None:
    shared_log = tmp_path / "logs" / "shared.log"

    with pytest.raises(ValueError, match="different paths"):
        _reserve(
            tmp_path,
            stdout_path=shared_log,
            stderr_path=shared_log,
        )

    assert list(tmp_path.iterdir()) == []


def test_hashes_are_caller_supplied_sha256_values(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="implementation_sha256"):
        run_reservation.reserve_run(
            tmp_path,
            basename="future_run_a1",
            run_id="future_run_a1",
            implementation_sha256="not-a-hash",
            protocol_sha256=PROTOCOL_SHA256,
            stdout_path="stdout.log",
            stderr_path="stderr.log",
        )

    assert list(tmp_path.iterdir()) == []
