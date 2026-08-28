"""Execute the one-shot formal S3 clean-extract replay with terminal evidence."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any
from zipfile import ZipFile


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write(path: Path, value: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )


def _safe_extract(archive: Path, destination: Path) -> None:
    with ZipFile(archive) as handle:
        for member in handle.infolist():
            pure = PurePosixPath(member.filename)
            if pure.is_absolute() or ".." in pure.parts:
                raise RuntimeError(f"unsafe archive member: {member.filename}")
        handle.extractall(destination)


def execute(archive: Path, run_dir: Path) -> int:
    archive = archive.resolve()
    run_dir = run_dir.resolve()
    if run_dir.exists():
        raise FileExistsError(f"formal S3 replay run already exists: {run_dir}")
    run_dir.mkdir(parents=True)
    extract_root = run_dir / "clean_extract"
    receipt = run_dir / "replay_receipt.json"
    archive_hash = sha256_file(archive)
    command = [
        sys.executable,
        str(extract_root / "scripts/replay_lifetwin_s3_release.py"),
        "--root",
        str(extract_root),
        "--receipt",
        str(receipt),
    ]
    started = {
        "schema_version": "lifetwin.s3.clean_extract_run_started.v1",
        "run_id": "S3_CLEAN_EXTRACT_REPLAY_A1_20260828",
        "status": "running",
        "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "archive_path": str(archive),
        "archive_sha256": archive_hash,
        "python_executable": sys.executable,
        "command": command,
        "silent_retry_authorized": False,
        "publication_authorized": False,
    }
    _write(run_dir / "RUN_STARTED.json", started)
    try:
        extract_root.mkdir()
        _safe_extract(archive, extract_root)
        environment = dict(os.environ)
        environment["PYTHONPATH"] = str(extract_root / "src")
        completed = subprocess.run(
            command,
            cwd=extract_root,
            env=environment,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        (run_dir / "stdout.txt").write_text(completed.stdout, encoding="utf-8")
        (run_dir / "stderr.txt").write_text(completed.stderr, encoding="utf-8")
        if completed.returncode != 0:
            _write(
                run_dir / "FAILED.json",
                {
                    "schema_version": "lifetwin.s3.clean_extract_failed.v1",
                    "run_id": started["run_id"],
                    "status": "failed_closed_replay_not_retried",
                    "ended_at_utc": datetime.now(timezone.utc).isoformat(),
                    "archive_sha256": archive_hash,
                    "exit_code": completed.returncode,
                    "stdout_sha256": sha256_file(run_dir / "stdout.txt"),
                    "stderr_sha256": sha256_file(run_dir / "stderr.txt"),
                    "silent_retry_authorized": False,
                },
            )
            return completed.returncode
        if not receipt.is_file():
            raise RuntimeError("replay exited zero without writing its receipt")
        _write(
            run_dir / "COMPLETE.json",
            {
                "schema_version": "lifetwin.s3.clean_extract_complete.v1",
                "run_id": started["run_id"],
                "status": "completed_clean_extract_replay",
                "ended_at_utc": datetime.now(timezone.utc).isoformat(),
                "archive_sha256": archive_hash,
                "exit_code": completed.returncode,
                "replay_receipt_sha256": sha256_file(receipt),
                "stdout_sha256": sha256_file(run_dir / "stdout.txt"),
                "stderr_sha256": sha256_file(run_dir / "stderr.txt"),
                "publication_authorized": False,
            },
        )
        return 0
    except Exception as exc:
        if not (run_dir / "FAILED.json").exists():
            _write(
                run_dir / "FAILED.json",
                {
                    "schema_version": "lifetwin.s3.clean_extract_failed.v1",
                    "run_id": started["run_id"],
                    "status": "failed_closed_replay_not_retried",
                    "ended_at_utc": datetime.now(timezone.utc).isoformat(),
                    "archive_sha256": archive_hash,
                    "exception_type": type(exc).__name__,
                    "exception_message": str(exc),
                    "silent_retry_authorized": False,
                },
            )
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    args = parser.parse_args()
    return execute(args.archive, args.run_dir)


if __name__ == "__main__":
    raise SystemExit(main())
