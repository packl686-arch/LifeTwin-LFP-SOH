"""One-time Tongji custody truth construction and aggregate pairwise scoring.

This module is deliberately independent of model fitting.  It consumes the immutable
A63 pair commitment plus the frozen Tongji raw/custody bytes, constructs individual
truth only inside the custody path, and returns aggregate scoring evidence to the
workspace.  Raw identities and individual outcomes must never appear in the returned
aggregate payload.
"""

from __future__ import annotations

import csv
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import stat
from typing import Any, Iterable, Mapping
import unicodedata
import zipfile

import numpy as np
from sklearn.metrics import roc_auc_score

from lifetwin.data.tongji_qualification import evaluate_tongji_csv_member


TONGJI_SOURCE = "TONGJI_COMMERCIAL_18650"
PRIMARY_MARGIN = 0.10
MIN_ACCEPTED_IDENTIFIABLE_PAIRS = 25
MIN_TRUTH_IDENTIFIABLE_COVERAGE = 0.20
MIN_SELECTIVE_ACCURACY = 0.80
MIN_SELECTIVE_AUC = 0.90
MIN_RISK_IMPROVEMENT = 0.05
BOOTSTRAP_REPLICATES = 2000
BOOTSTRAP_SEED = 20260827
PROBABILITY_EPSILON = 1e-12
MAP_COLUMNS = ("opaque_cell_id", "source_composite_identity")


class A64ContractError(ValueError):
    """Raised when sealed scoring cannot proceed under the frozen contract."""


@dataclass(frozen=True)
class TruthRow:
    opaque_cell_id: str
    chemistry_domain: str
    event_observed: bool
    l80_cycle: int | None
    followup_cycle: int


@dataclass(frozen=True)
class CommittedPair:
    first_cell: str
    second_cell: str
    probability_first_later: float
    accepted: bool


@dataclass(frozen=True)
class ScoredPair:
    first_cell: str
    second_cell: str
    label_first_later: int
    probability_first_later: float
    accepted: bool


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _normalize(value: str) -> str:
    return unicodedata.normalize("NFC", value).casefold()


def _strict_bool(value: object, *, name: str) -> bool:
    if type(value) is not bool:
        raise A64ContractError(f"{name} must be a JSON boolean")
    return value


def _finite_probability(value: object, *, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise A64ContractError(f"{name} must be numeric")
    result = float(value)
    if not math.isfinite(result) or not 0.0 < result < 1.0:
        raise A64ContractError(f"{name} must be finite and strictly between zero and one")
    return result


def load_committed_pairs(
    path: Path,
    *,
    expected_pair_count: int,
    expected_accepted_count: int,
) -> tuple[list[CommittedPair], set[str]]:
    pairs: list[CommittedPair] = []
    unordered: set[tuple[str, str]] = set()
    cells: set[str] = set()
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                raise A64ContractError(
                    f"commitment JSONL is malformed at line {line_number}"
                ) from error
            if row.get("source_family_id") != TONGJI_SOURCE:
                raise A64ContractError("commitment source family changed")
            first = row.get("first_cell")
            second = row.get("second_cell")
            if (
                not isinstance(first, str)
                or not first.startswith("tj_")
                or not isinstance(second, str)
                or not second.startswith("tj_")
                or first == second
            ):
                raise A64ContractError("commitment pair identity is invalid")
            key = tuple(sorted((first, second)))
            if key in unordered:
                raise A64ContractError("commitment contains a duplicate unordered pair")
            unordered.add(key)
            probability = _finite_probability(
                row.get("ensemble_probability_first_later"),
                name="ensemble_probability_first_later",
            )
            accepted = _strict_bool(
                row.get("accepted_at_margin_0p10"),
                name="accepted_at_margin_0p10",
            )
            if row.get("truth_label_accessed") is not False:
                raise A64ContractError("A63 commitment truth firewall changed")
            pairs.append(CommittedPair(first, second, probability, accepted))
            cells.update((first, second))
    if len(pairs) != expected_pair_count:
        raise A64ContractError("commitment pair count changed")
    if sum(pair.accepted for pair in pairs) != expected_accepted_count:
        raise A64ContractError("commitment accepted-pair count changed")
    expected_cells = int((1 + math.sqrt(1 + 8 * expected_pair_count)) / 2)
    if expected_cells * (expected_cells - 1) // 2 != expected_pair_count:
        raise A64ContractError("expected commitment count is not a complete pair graph")
    if len(cells) != expected_cells or len(unordered) != expected_pair_count:
        raise A64ContractError("commitment does not cover one complete cell-pair graph")
    return pairs, cells


def load_custody_map(path: Path, *, expected_sha256: str) -> dict[str, str]:
    if sha256_file(path) != expected_sha256:
        raise A64ContractError("custody opaque map hash changed")
    result: dict[str, str] = {}
    identities: set[str] = set()
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != MAP_COLUMNS:
            raise A64ContractError("custody opaque map columns changed")
        for row in reader:
            opaque = row.get("opaque_cell_id", "")
            identity = row.get("source_composite_identity", "")
            if not opaque.startswith("tj_") or not identity:
                raise A64ContractError("custody map contains an invalid identity")
            if opaque in result or identity in identities:
                raise A64ContractError("custody map contains duplicate identities")
            result[opaque] = identity
            identities.add(identity)
    return result


def _csv_members(archive: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    members: dict[str, zipfile.ZipInfo] = {}
    for info in archive.infolist():
        if info.is_dir() or Path(info.filename).suffix.casefold() != ".csv":
            continue
        key = _normalize(Path(info.filename).stem)
        if key in members:
            raise A64ContractError("archive contains duplicate normalized CSV basenames")
        members[key] = info
    return members


def derive_truth_rows(
    *,
    archive_paths: Mapping[str, Path],
    archive_rules: Mapping[str, Mapping[str, object]],
    expected_member_counts: Mapping[str, int],
    custody_map: Mapping[str, str],
    committed_cells: set[str],
) -> tuple[list[TruthRow], dict[str, Any]]:
    if not committed_cells:
        raise A64ContractError("committed cell set is empty")
    missing = committed_cells - set(custody_map)
    if missing:
        raise A64ContractError("one or more committed cells are absent from custody map")
    stratum_to_archive: dict[str, str] = {}
    for archive_name, rule in archive_rules.items():
        stratum = rule.get("stratum_id")
        if not isinstance(stratum, str) or not stratum:
            raise A64ContractError("archive stratum_id is invalid")
        if stratum in stratum_to_archive:
            raise A64ContractError("archive stratum_id is duplicated")
        stratum_to_archive[stratum] = archive_name

    requested: dict[str, list[tuple[str, str]]] = {}
    for opaque in sorted(committed_cells):
        identity = custody_map[opaque]
        stratum, separator, basename = identity.partition(":")
        if not separator or not basename or stratum not in stratum_to_archive:
            raise A64ContractError("custody source identity does not match frozen strata")
        requested.setdefault(stratum_to_archive[stratum], []).append((opaque, basename))

    truth_rows: list[TruthRow] = []
    status_counts: Counter[str] = Counter()
    chemistry_counts: Counter[str] = Counter()
    invalid_capacity_rows = 0
    cycle_gap_count = 0
    for archive_name in sorted(archive_paths):
        path = archive_paths[archive_name]
        rule = archive_rules.get(archive_name)
        if rule is None:
            raise A64ContractError("archive rule is missing")
        q_ref = float(rule["q_ref_mah"])
        threshold = float(rule["l80_threshold_mah"])
        chemistry = str(rule["chemistry_domain"])
        with zipfile.ZipFile(path, mode="r") as archive:
            members = _csv_members(archive)
            if len(members) != int(expected_member_counts[archive_name]):
                raise A64ContractError("archive member count changed")
            for opaque, basename in requested.get(archive_name, []):
                member = members.get(_normalize(basename))
                if member is None:
                    raise A64ContractError("custody member is absent from frozen archive")
                with archive.open(member, mode="r") as stream:
                    evaluation = evaluate_tongji_csv_member(
                        stream,
                        physical_cell_id=opaque,
                        landmark_cycle=100,
                        q_ref_mah=q_ref,
                        l80_threshold_mah=threshold,
                    )
                if not evaluation.prefix_complete or not evaluation.at_risk_at_landmark:
                    raise A64ContractError("committed cell no longer satisfies p100 risk set")
                if evaluation.outcome_status not in {
                    "observed_l80_after_landmark",
                    "right_censored",
                }:
                    raise A64ContractError("committed cell has no scoreable follow-up status")
                event = evaluation.outcome_status == "observed_l80_after_landmark"
                if evaluation.followup_cycle is None:
                    raise A64ContractError("scoreable truth lacks follow-up cycle")
                if event and evaluation.l80_cycle is None:
                    raise A64ContractError("observed truth lacks L80 cycle")
                if not event and evaluation.l80_cycle is not None:
                    raise A64ContractError("censored truth unexpectedly has L80 cycle")
                truth_rows.append(
                    TruthRow(
                        opaque_cell_id=opaque,
                        chemistry_domain=chemistry,
                        event_observed=event,
                        l80_cycle=evaluation.l80_cycle,
                        followup_cycle=evaluation.followup_cycle,
                    )
                )
                status_counts[evaluation.outcome_status] += 1
                chemistry_counts[chemistry] += 1
                invalid_capacity_rows += evaluation.invalid_capacity_row_count
                cycle_gap_count += evaluation.observed_positive_cycle_gap_count
    truth_rows.sort(key=lambda row: row.opaque_cell_id)
    if len(truth_rows) != len(committed_cells):
        raise A64ContractError("truth construction did not conserve committed cells")
    return truth_rows, {
        "committed_cell_count": len(committed_cells),
        "truth_row_count": len(truth_rows),
        "event_count": int(status_counts["observed_l80_after_landmark"]),
        "right_censored_count": int(status_counts["right_censored"]),
        "chemistry_cell_counts": dict(sorted(chemistry_counts.items())),
        "invalid_capacity_rows_ignored_under_frozen_rule": invalid_capacity_rows,
        "observed_positive_cycle_gap_count": cycle_gap_count,
        "raw_identity_exported_to_workspace": False,
        "individual_truth_exported_to_workspace": False,
    }


def write_restricted_truth_package(
    directory: Path,
    *,
    truth_rows: list[TruthRow],
    provenance: Mapping[str, object],
) -> dict[str, Any]:
    if directory.exists():
        raise FileExistsError(f"refusing to overwrite custody truth directory: {directory}")
    directory.mkdir(parents=True, exist_ok=False)
    truth_path = directory / "eligible_truth.jsonl"
    with truth_path.open("x", encoding="utf-8", newline="\n") as stream:
        for row in truth_rows:
            stream.write(
                json.dumps(
                    {
                        "opaque_cell_id": row.opaque_cell_id,
                        "prefix_p": 100,
                        "event_observed": row.event_observed,
                        "is_right_censored": not row.event_observed,
                        "l80_cycle": row.l80_cycle,
                        "followup_cycle": row.followup_cycle,
                        "chemistry_domain": row.chemistry_domain,
                    },
                    ensure_ascii=False,
                    sort_keys=True,
                    allow_nan=False,
                )
                + "\n"
            )
    truth_sha = sha256_file(truth_path)
    manifest = {
        "schema_version": 1,
        "package_role": "restricted_process_custody_truth_not_modeling_input",
        "truth_row_count": len(truth_rows),
        "event_count": sum(row.event_observed for row in truth_rows),
        "right_censored_count": sum(not row.event_observed for row in truth_rows),
        "truth_file": "eligible_truth.jsonl",
        "truth_file_sha256": truth_sha,
        "individual_truth_exported_to_workspace": False,
        "raw_identity_present": False,
        "provenance": dict(provenance),
    }
    manifest_path = directory / "truth_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
        + "\n",
        encoding="utf-8",
    )
    for path in (truth_path, manifest_path):
        os.chmod(path, stat.S_IREAD)
    return {
        "restricted_truth_directory": directory.as_posix(),
        "truth_file_sha256": truth_sha,
        "truth_manifest_sha256": sha256_file(manifest_path),
        "truth_row_count": len(truth_rows),
        "event_count": manifest["event_count"],
        "right_censored_count": manifest["right_censored_count"],
    }


def pair_truth_label(first: TruthRow, second: TruthRow) -> int | None:
    """Return 1 when the first cell is provably later, 0 when earlier."""

    if first.event_observed and second.event_observed:
        assert first.l80_cycle is not None and second.l80_cycle is not None
        if first.l80_cycle == second.l80_cycle:
            return None
        return int(first.l80_cycle > second.l80_cycle)
    if first.event_observed and not second.event_observed:
        assert first.l80_cycle is not None
        return 0 if first.l80_cycle <= second.followup_cycle else None
    if not first.event_observed and second.event_observed:
        assert second.l80_cycle is not None
        return 1 if second.l80_cycle <= first.followup_cycle else None
    return None


def identify_scored_pairs(
    committed_pairs: Iterable[CommittedPair], truth_rows: Iterable[TruthRow]
) -> list[ScoredPair]:
    truth = {row.opaque_cell_id: row for row in truth_rows}
    scored: list[ScoredPair] = []
    for pair in committed_pairs:
        if pair.first_cell not in truth or pair.second_cell not in truth:
            raise A64ContractError("commitment and truth identities do not match")
        label = pair_truth_label(truth[pair.first_cell], truth[pair.second_cell])
        if label is None:
            continue
        scored.append(
            ScoredPair(
                pair.first_cell,
                pair.second_cell,
                label,
                pair.probability_first_later,
                pair.accepted,
            )
        )
    return scored


def _metrics(rows: list[ScoredPair], weights: np.ndarray | None = None) -> dict[str, Any]:
    if not rows:
        raise A64ContractError("metric population is empty")
    labels = np.asarray([row.label_first_later for row in rows], dtype=int)
    probabilities = np.asarray([row.probability_first_later for row in rows], dtype=float)
    if not np.isfinite(probabilities).all() or np.any(probabilities <= 0.0) or np.any(probabilities >= 1.0):
        raise A64ContractError("metric probabilities are invalid")
    sample_weight = np.ones(len(rows), dtype=float) if weights is None else weights
    if sample_weight.shape != (len(rows),) or not np.isfinite(sample_weight).all() or np.any(sample_weight < 0.0) or sample_weight.sum() <= 0.0:
        raise A64ContractError("metric weights are invalid")
    predictions = (probabilities >= 0.5).astype(int)
    accuracy = float(np.average(predictions == labels, weights=sample_weight))
    losses = -(labels * np.log(probabilities) + (1 - labels) * np.log1p(-probabilities))
    log_loss = float(np.average(losses, weights=sample_weight))
    if len(np.unique(labels[sample_weight > 0])) != 2:
        auc = None
    else:
        auc = float(roc_auc_score(labels, probabilities, sample_weight=sample_weight))
    return {
        "pair_count": len(rows),
        "effective_weight": float(sample_weight.sum()),
        "positive_label_count": int(labels.sum()),
        "accuracy": accuracy,
        "auc": auc,
        "log_loss": log_loss,
        "risk": 1.0 - accuracy,
    }


def _percentile_interval(values: list[float]) -> dict[str, float | int | None]:
    if not values:
        return {"valid_replicates": 0, "lower_0p025": None, "upper_0p975": None}
    array = np.asarray(values, dtype=float)
    return {
        "valid_replicates": len(values),
        "lower_0p025": float(np.quantile(array, 0.025)),
        "upper_0p975": float(np.quantile(array, 0.975)),
    }


def cell_cluster_bootstrap(
    rows: list[ScoredPair], *, cells: list[str]
) -> dict[str, Any]:
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    tracked: dict[str, list[float]] = {
        "selective_accuracy": [],
        "selective_auc": [],
        "selective_log_loss": [],
        "risk_improvement": [],
    }
    for _ in range(BOOTSTRAP_REPLICATES):
        multiplicity = Counter(rng.choice(cells, size=len(cells), replace=True).tolist())
        weights = np.asarray(
            [multiplicity[row.first_cell] * multiplicity[row.second_cell] for row in rows],
            dtype=float,
        )
        if weights.sum() <= 0.0:
            continue
        unselective = _metrics(rows, weights)
        selected_indices = [index for index, row in enumerate(rows) if row.accepted]
        if not selected_indices:
            continue
        selected_rows = [rows[index] for index in selected_indices]
        selected_weights = weights[selected_indices]
        if selected_weights.sum() <= 0.0:
            continue
        selective = _metrics(selected_rows, selected_weights)
        tracked["selective_accuracy"].append(float(selective["accuracy"]))
        if selective["auc"] is not None:
            tracked["selective_auc"].append(float(selective["auc"]))
        tracked["selective_log_loss"].append(float(selective["log_loss"]))
        tracked["risk_improvement"].append(
            float(unselective["risk"] - selective["risk"])
        )
    return {
        "interpretation": "conditional physical-cell cluster bootstrap on the immutable A63 pair commitment; no refitting or model-selection uncertainty",
        "replicates_requested": BOOTSTRAP_REPLICATES,
        "seed": BOOTSTRAP_SEED,
        "intervals": {name: _percentile_interval(values) for name, values in tracked.items()},
    }


def score_commitment(
    committed_pairs: list[CommittedPair], truth_rows: list[TruthRow]
) -> dict[str, Any]:
    scored = identify_scored_pairs(committed_pairs, truth_rows)
    selected = [row for row in scored if row.accepted]
    if not scored:
        raise A64ContractError("no truth-identifiable committed pairs")
    unselective = _metrics(scored)
    selective = _metrics(selected) if selected else None
    truth_coverage = len(selected) / len(scored)
    risk_improvement = None
    if selective is not None:
        risk_improvement = float(unselective["risk"] - selective["risk"])
    conditions = {
        "prefix_only_family_decision_was_issue": True,
        "accepted_truth_identifiable_pairs_at_least_25": len(selected) >= MIN_ACCEPTED_IDENTIFIABLE_PAIRS,
        "truth_identifiable_pair_coverage_at_least_0p20": truth_coverage >= MIN_TRUTH_IDENTIFIABLE_COVERAGE,
        "selective_accuracy_at_least_0p80": selective is not None and selective["accuracy"] >= MIN_SELECTIVE_ACCURACY,
        "selective_auc_at_least_0p90": selective is not None and selective["auc"] is not None and selective["auc"] >= MIN_SELECTIVE_AUC,
        "selective_risk_improvement_at_least_0p05": risk_improvement is not None and risk_improvement >= MIN_RISK_IMPROVEMENT,
        "truth_and_numeric_contract_passed": True,
    }
    cells = sorted({row.opaque_cell_id for row in truth_rows})
    return {
        "target_source_family_id": TONGJI_SOURCE,
        "committed_pair_count": len(committed_pairs),
        "truth_identifiable_pair_count": len(scored),
        "accepted_truth_identifiable_pair_count": len(selected),
        "truth_identifiable_pair_coverage": truth_coverage,
        "unselective_metrics": unselective,
        "selective_metrics": selective,
        "selective_risk_improvement_vs_unselective": risk_improvement,
        "advance_gate_conditions": conditions,
        "advance_gate_passed": all(conditions.values()),
        "uncertainty": cell_cluster_bootstrap(scored, cells=cells),
        "individual_pair_truth_exported_to_workspace": False,
        "individual_cell_truth_exported_to_workspace": False,
    }


def truth_rows_to_restricted_json(rows: Iterable[TruthRow]) -> str:
    """Serialize restricted truth for tests/custody; never use as workspace output."""

    return "\n".join(
        json.dumps(
            {
                "opaque_cell_id": row.opaque_cell_id,
                "event_observed": row.event_observed,
                "l80_cycle": row.l80_cycle,
                "followup_cycle": row.followup_cycle,
            },
            sort_keys=True,
            allow_nan=False,
        )
        for row in rows
    )


__all__ = [
    "A64ContractError",
    "BOOTSTRAP_REPLICATES",
    "BOOTSTRAP_SEED",
    "CommittedPair",
    "ScoredPair",
    "TruthRow",
    "derive_truth_rows",
    "identify_scored_pairs",
    "load_committed_pairs",
    "load_custody_map",
    "pair_truth_label",
    "score_commitment",
    "sha256_file",
    "write_restricted_truth_package",
]
