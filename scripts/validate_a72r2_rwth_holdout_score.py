"""Read-only semantic validator for the A72R2 RWTH holdout score.

This validator never opens the RWTH archive.  It checks the sealed A71R3
prediction commitment against the later A72R2 endpoint/score payload and
recomputes every reported pairwise metric from the committed probabilities.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any


class A72R2ValidationError(RuntimeError):
    """Raised when the A72R2 evidence chain is internally inconsistent."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise A72R2ValidationError(f"expected JSON object: {path}")
    return value


def _jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            value = json.loads(line)
            if not isinstance(value, dict):
                raise A72R2ValidationError(
                    f"expected JSON object at {path}:{line_number}"
                )
            rows.append(value)
    return rows


def _auc(scores: list[float], labels: list[int]) -> float:
    positives = sum(labels)
    negatives = len(labels) - positives
    if positives == 0 or negatives == 0:
        raise A72R2ValidationError("AUC is not identifiable from one label class")
    ordered = sorted(zip(scores, labels, strict=True), key=lambda pair: pair[0])
    rank_sum = 0.0
    index = 0
    while index < len(ordered):
        end = index + 1
        while end < len(ordered) and ordered[end][0] == ordered[index][0]:
            end += 1
        average_rank = ((index + 1) + end) / 2.0
        rank_sum += average_rank * sum(label for _, label in ordered[index:end])
        index = end
    return (rank_sum - positives * (positives + 1) / 2.0) / (
        positives * negatives
    )


def _label(first: dict[str, Any], second: dict[str, Any]) -> int | None:
    first_status = first.get("status")
    second_status = second.get("status")
    if first_status == "interval_event" and second_status == "interval_event":
        if int(first["R"]) <= int(second["L"]):
            return 0
        if int(second["R"]) <= int(first["L"]):
            return 1
    if first_status == "interval_event" and second_status == "right_censored":
        if int(first["R"]) <= int(second["C"]):
            return 0
    if first_status == "right_censored" and second_status == "interval_event":
        if int(second["R"]) <= int(first["C"]):
            return 1
    return None


def validate(
    *,
    commitment_dir: Path,
    score_dir: Path,
) -> dict[str, Any]:
    manifest = _json(score_dir / "PAYLOAD_MANIFEST.json")
    complete = _json(score_dir / "COMPLETE.json")
    aggregate = _json(score_dir / "rwth_endpoint_qualification_and_holdout_score.json")

    if complete.get("event") != "COMPLETE":
        raise A72R2ValidationError("A72R2 terminal marker is not COMPLETE")
    if complete.get("payload_manifest_sha256") != _sha256(
        score_dir / "PAYLOAD_MANIFEST.json"
    ):
        raise A72R2ValidationError("COMPLETE does not bind PAYLOAD_MANIFEST")
    entries = manifest.get("payload_entries")
    if not isinstance(entries, list) or not entries:
        raise A72R2ValidationError("payload manifest has no entries")
    for entry in entries:
        path = score_dir / str(entry["relative_path"])
        if not path.is_file():
            raise A72R2ValidationError(f"missing payload: {path}")
        if path.stat().st_size != int(entry["size_bytes"]):
            raise A72R2ValidationError(f"payload size drift: {path}")
        if _sha256(path) != entry["sha256"]:
            raise A72R2ValidationError(f"payload hash drift: {path}")

    commitment_complete = _json(commitment_dir / "COMPLETE.json")
    if commitment_complete.get("event") != "COMPLETE":
        raise A72R2ValidationError("A71R3 commitment is not COMPLETE")
    commitment_time = str(commitment_complete["finalized_at_utc"])
    truth_time = str(complete["reservation"]["run_started"]["started_at_utc"])
    if not commitment_time < truth_time:
        raise A72R2ValidationError("prediction commitment was not sealed before truth access")

    committed_all = _jsonl(
        commitment_dir / "rwth_pairwise_prediction_commitment.jsonl"
    )
    committed = [row for row in committed_all if row["accepted_primary_margin_0p10"]]
    scored = _jsonl(score_dir / "rwth_accepted_pair_truth_and_scores.jsonl")
    endpoints = _jsonl(score_dir / "rwth_endpoint_ledger.jsonl")

    endpoint_by_key: dict[str, dict[str, Any]] = {}
    for row in endpoints:
        key = str(row["anonymous_cell_key"])
        if key in endpoint_by_key:
            raise A72R2ValidationError(f"duplicate endpoint key: {key}")
        endpoint_by_key[key] = row
    if len(endpoint_by_key) != 48:
        raise A72R2ValidationError("RWTH endpoint ledger does not contain 48 unique cells")

    committed_by_pair = {
        (str(row["first_cell"]), str(row["second_cell"])): row for row in committed
    }
    scored_by_pair = {
        (str(row["first_cell"]), str(row["second_cell"])): row for row in scored
    }
    if len(committed_by_pair) != len(committed) or len(scored_by_pair) != len(scored):
        raise A72R2ValidationError("duplicate pair identity")
    if committed_by_pair.keys() != scored_by_pair.keys():
        raise A72R2ValidationError("scored pair identities differ from commitment")

    probability_fields = {
        "primary_logistic_probability_first_later": "primary_probability",
        "random_forest_probability_first_later": "random_forest_probability",
        "direct_pos5_probability_first_later": "direct_pos5_probability",
    }
    for pair, prior in committed_by_pair.items():
        after = scored_by_pair[pair]
        for prior_field, after_field in probability_fields.items():
            if float(prior[prior_field]) != float(after[after_field]):
                raise A72R2ValidationError(
                    f"committed probability changed for {pair}: {after_field}"
                )
        expected_label = _label(endpoint_by_key[pair[0]], endpoint_by_key[pair[1]])
        if after["truth_identifiable"] != (expected_label is not None):
            raise A72R2ValidationError(f"identifiability mismatch for {pair}")
        if after["truth_label_first_cell_later"] != expected_label:
            raise A72R2ValidationError(f"truth label mismatch for {pair}")

    identifiable = [row for row in scored if row["truth_identifiable"]]
    labels = [int(row["truth_label_first_cell_later"]) for row in identifiable]
    metric_fields = {
        "primary": "primary_probability",
        "random_forest": "random_forest_probability",
        "direct_pos5": "direct_pos5_probability",
    }
    recomputed: dict[str, dict[str, float | int]] = {}
    for name, field in metric_fields.items():
        values = [float(row[field]) for row in identifiable]
        if not all(math.isfinite(value) and 0.0 <= value <= 1.0 for value in values):
            raise A72R2ValidationError(f"invalid probability in {name}")
        accuracy = sum(
            int((value >= 0.5) == bool(label))
            for value, label in zip(values, labels, strict=True)
        ) / len(labels)
        recomputed[name] = {"accuracy": accuracy, "auc": _auc(values, labels), "n": len(labels)}
        reported = aggregate["score_summary"]["metrics"][name]
        for metric in ("accuracy", "auc"):
            if not math.isclose(
                float(recomputed[name][metric]),
                float(reported[metric]),
                rel_tol=0.0,
                abs_tol=1e-15,
            ):
                raise A72R2ValidationError(f"reported {name} {metric} mismatch")
        if int(reported["n"]) != len(labels):
            raise A72R2ValidationError(f"reported {name} n mismatch")

    counts = {
        "total_cells": len(endpoints),
        "at_risk": sum(row.get("at_risk") is True for row in endpoints),
        "interval_events": sum(row.get("status") == "interval_event" for row in endpoints),
        "right_censored": sum(row.get("status") == "right_censored" for row in endpoints),
        "accepted_pairs": len(scored),
        "identifiable_pairs": len(identifiable),
        "unidentifiable_pairs": len(scored) - len(identifiable),
    }
    expected_counts = {
        "total_cells": 48,
        "at_risk": int(aggregate["qualification"]["at_risk_count"]),
        "interval_events": int(aggregate["qualification"]["interval_event_count"]),
        "right_censored": int(aggregate["qualification"]["right_censored_count"]),
        "accepted_pairs": int(aggregate["score_summary"]["accepted_pair_count"]),
        "identifiable_pairs": int(aggregate["score_summary"]["identifiable_pair_count"]),
        "unidentifiable_pairs": int(aggregate["score_summary"]["unidentifiable_pair_count"]),
    }
    if counts != expected_counts:
        raise A72R2ValidationError(f"flow mismatch: {counts} != {expected_counts}")

    return {
        "schema_version": "lifetwin.a72r2.semantic_validation.v1",
        "validation_status": "passed",
        "validation_scope": "read_only_payload_and_commitment_semantics_no_archive_access",
        "prediction_commitment_completed_at_utc": commitment_time,
        "truth_access_started_at_utc": truth_time,
        "prediction_commitment_precedes_truth_access": True,
        "counts": counts,
        "recomputed_metrics": recomputed,
        "coordinate": aggregate["endpoint_summary"]["coordinate"],
        "physical_cycle_coordinate_established": False,
        "external_or_blinded_validation": False,
        "interpretation": "prospective process-sealed internal holdout; not external or blinded validation",
        "input_sha256": {
            "a71r3_commitment_complete": _sha256(commitment_dir / "COMPLETE.json"),
            "a71r3_pair_commitment": _sha256(
                commitment_dir / "rwth_pairwise_prediction_commitment.jsonl"
            ),
            "a72r2_complete": _sha256(score_dir / "COMPLETE.json"),
            "a72r2_manifest": _sha256(score_dir / "PAYLOAD_MANIFEST.json"),
            "a72r2_aggregate": _sha256(
                score_dir / "rwth_endpoint_qualification_and_holdout_score.json"
            ),
            "a72r2_endpoints": _sha256(score_dir / "rwth_endpoint_ledger.jsonl"),
            "a72r2_pairs": _sha256(
                score_dir / "rwth_accepted_pair_truth_and_scores.jsonl"
            ),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--commitment-dir", required=True, type=Path)
    parser.add_argument("--score-dir", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = validate(commitment_dir=args.commitment_dir, score_dir=args.score_dir)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output is None:
        print(rendered, end="")
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
