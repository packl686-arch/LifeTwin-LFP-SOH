from __future__ import annotations

import ast
import csv
import hashlib
import io
import json
from pathlib import Path
import re
from typing import Any, Mapping


ISU_ILCC_DOC_PROBE_SCHEMA_VERSION = "lifetwin.isu_ilcc_docs_probe.v0.1"
ISU_ILCC_IDENTITY_COMMITMENT_SCHEMA_VERSION = (
    "lifetwin.isu_ilcc_identity_commitment.v0.1"
)

_IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{1,128}$")
_HEADER_TOKENS = frozenset(
    {"cell", "cell_id", "cellid", "valid_cell", "valid_cells", "cell_name"}
)
_OUTCOME_TOKENS = (
    "capacity",
    "life",
    "lifetime",
    "eol",
    "l80",
    "rul",
    "soh",
    "target",
    "label",
)
_INTEREST_MARKERS = (
    "valid_cells",
    "capacity_fade",
    "q_interpolated",
    "rpt_json",
    "cycling_json",
    "cycle",
    "capacity",
    "json",
    "csv",
    "zip",
)


class ISUILLCDocumentProbeError(ValueError):
    """Raised when guarded documentation access cannot remain identity-only."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_document_snapshot(
    root: str | Path, manifest: Mapping[str, Any]
) -> None:
    source_root = Path(root)
    files = manifest.get("files")
    if not isinstance(files, list) or len(files) != 3:
        raise ISUILLCDocumentProbeError("document snapshot must contain three files")
    for item in files:
        if not isinstance(item, Mapping):
            raise ISUILLCDocumentProbeError("invalid document snapshot entry")
        path = source_root / str(item.get("name", ""))
        if not path.is_file() or path.is_symlink():
            raise ISUILLCDocumentProbeError(f"missing regular file: {path.name}")
        if path.stat().st_size != item.get("size_bytes"):
            raise ISUILLCDocumentProbeError(f"size changed: {path.name}")
        if _sha256_file(path) != item.get("sha256"):
            raise ISUILLCDocumentProbeError(f"SHA-256 changed: {path.name}")


def parse_valid_cell_identity_text(text: str) -> dict[str, Any]:
    """Validate a one-field identity list and export no identifiers."""

    rows = list(csv.reader(io.StringIO(text)))
    if not rows:
        raise ISUILLCDocumentProbeError("Valid_cells.csv is empty")
    if any(len(row) != 1 for row in rows):
        raise ISUILLCDocumentProbeError(
            "Valid_cells.csv must contain exactly one field per row"
        )
    values = [row[0].strip() for row in rows]
    if any(not value for value in values):
        raise ISUILLCDocumentProbeError("Valid_cells.csv contains a blank identity")
    first_normalized = values[0].lower()
    header_present = first_normalized in _HEADER_TOKENS
    identities = values[1:] if header_present else values
    if not identities:
        raise ISUILLCDocumentProbeError("Valid_cells.csv contains no identities")
    if not header_present and any(token in first_normalized for token in _OUTCOME_TOKENS):
        raise ISUILLCDocumentProbeError("outcome-like first field is not an identity")
    if any(not _IDENTIFIER_PATTERN.fullmatch(value) for value in identities):
        raise ISUILLCDocumentProbeError("invalid opaque cell identifier format")
    normalized = [value.casefold() for value in identities]
    duplicate_count = len(normalized) - len(set(normalized))
    if duplicate_count:
        raise ISUILLCDocumentProbeError("Valid_cells.csv contains duplicate identities")
    return {
        "representation": "single_field_opaque_identity_list",
        "header_present": header_present,
        "identity_count": len(identities),
        "duplicate_identity_count": 0,
        "minimum_identifier_length": min(map(len, identities)),
        "maximum_identifier_length": max(map(len, identities)),
        "normalized_identity_set_sha256": hashlib.sha256(
            json.dumps(
                sorted(normalized),
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8")
        ).hexdigest(),
        "individual_identifiers_exported": False,
        "outcome_columns_present": False,
    }


def build_identity_commitment(
    root: str | Path,
    manifest: Mapping[str, Any],
    *,
    generated_at_utc: str,
) -> dict[str, Any]:
    """Commit to the official normalized ID set without exporting identifiers."""

    source_root = Path(root)
    verify_document_snapshot(source_root, manifest)
    identity_report = parse_valid_cell_identity_text(
        (source_root / "Valid_cells.csv").read_text(encoding="utf-8-sig")
    )
    return {
        "schema_version": ISU_ILCC_IDENTITY_COMMITMENT_SCHEMA_VERSION,
        "generated_at_utc": generated_at_utc,
        "campaign_id": manifest["campaign_id"],
        "source_family_id": manifest["source_family_id"],
        "upstream_document_snapshot_id": manifest["snapshot_id"],
        "normalization_rule": (
            "strip field whitespace, Unicode casefold, sort unique identities, "
            "then SHA-256 compact UTF-8 JSON array"
        ),
        "identity_count": identity_report["identity_count"],
        "normalized_identity_set_sha256": identity_report[
            "normalized_identity_set_sha256"
        ],
        "individual_identifiers_exported": False,
        "raw_archive_member_open_count_at_freeze": 0,
        "individual_capacity_or_l80_accessed": False,
        "model_training_performed": False,
        "training_authorized": False,
    }


def analyze_python_source_static(source: str) -> dict[str, Any]:
    """Parse untrusted preprocessing source without importing or executing it."""

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise ISUILLCDocumentProbeError("process_data.py is not valid Python") from exc
    imports: set[str] = set()
    functions: set[str] = set()
    call_names: set[str] = set()
    interesting_strings: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.add(node.module or "")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.add(node.name)
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                call_names.add(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                call_names.add(node.func.attr)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            value = node.value.strip()
            normalized = value.casefold()
            if (
                value
                and len(value) <= 160
                and any(marker in normalized for marker in _INTEREST_MARKERS)
            ):
                interesting_strings.add(value)
    permitted_top_level = (
        ast.Import,
        ast.ImportFrom,
        ast.FunctionDef,
        ast.AsyncFunctionDef,
        ast.ClassDef,
        ast.Assign,
        ast.AnnAssign,
        ast.Expr,
        ast.If,
    )
    unexpected_top_level_count = sum(
        not isinstance(node, permitted_top_level) for node in tree.body
    )
    return {
        "syntax_valid": True,
        "imports": sorted(item for item in imports if item),
        "function_names": sorted(functions),
        "call_names": sorted(call_names),
        "schema_or_path_strings": sorted(interesting_strings),
        "top_level_statement_count": len(tree.body),
        "unexpected_top_level_statement_count": unexpected_top_level_count,
        "source_imported": False,
        "source_executed": False,
    }


def probe_isu_ilcc_small_documents(
    root: str | Path, manifest: Mapping[str, Any]
) -> dict[str, Any]:
    source_root = Path(root)
    verify_document_snapshot(source_root, manifest)
    identity_text = (source_root / "Valid_cells.csv").read_text(
        encoding="utf-8-sig"
    )
    source_text = (source_root / "process_data.py").read_text(encoding="utf-8-sig")
    return {
        "schema_version": ISU_ILCC_DOC_PROBE_SCHEMA_VERSION,
        "campaign_id": manifest["campaign_id"],
        "source_family_id": manifest["source_family_id"],
        "snapshot_id": manifest["snapshot_id"],
        "valid_cells": parse_valid_cell_identity_text(identity_text),
        "process_data_static": analyze_python_source_static(source_text),
        "assertions": {
            "document_snapshot_verified_before_semantic_read": True,
            "valid_cells_only_identity_field_parsed": True,
            "individual_identifiers_exported": False,
            "process_data_imported": False,
            "process_data_executed": False,
            "readme_pdf_text_parsed_by_this_probe": False,
            "capacity_fade_opened": False,
            "q_interpolated_opened": False,
            "rpt_or_cycling_opened": False,
            "individual_capacity_or_l80_accessed": False,
            "model_training_performed": False,
            "training_authorized": False,
        },
    }


def load_document_snapshot(path: str | Path) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema_version") != "lifetwin.figshare_document_snapshot.v0.1":
        raise ISUILLCDocumentProbeError("unsupported document snapshot schema")
    return payload
