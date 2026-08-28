from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any


AUTHORIZATION_ID = "USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z"
RUN_ROOT = Path(
    "research/early_cycle_shift/authorized_runs"
    f"/{AUTHORIZATION_ID}/formal_development_v0"
)


class ManuscriptAuditError(ValueError):
    """Raised when an evidence file is absent or structurally invalid."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def read_json(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ManuscriptAuditError(f"expected JSON object: {path}")
    return payload


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def close(actual: float, expected: float, tolerance: float = 1e-10) -> bool:
    return math.isclose(actual, expected, rel_tol=tolerance, abs_tol=tolerance)


def make_check(
    check_id: str,
    passed: bool,
    expected: object,
    observed: object,
    evidence: list[str],
) -> dict[str, object]:
    return {
        "check_id": check_id,
        "passed": bool(passed),
        "expected": expected,
        "observed": observed,
        "evidence": evidence,
    }


def section_body(text: str, heading: str) -> str:
    match = re.search(
        rf"(?ms)^## {re.escape(heading)}\s*$\n(.*?)(?=^## |\Z)", text
    )
    if match is None:
        return ""
    return match.group(1).strip()


def words(text: str) -> list[str]:
    return re.findall(r"\b[\w%-]+(?:['’][\w-]+)?\b", text, flags=re.UNICODE)


def relative(workspace: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(workspace.resolve()).as_posix()
    except ValueError as exc:
        raise ManuscriptAuditError(f"path escapes workspace: {path}") from exc


def figure_integration_observation(manuscript: str) -> dict[str, object]:
    callouts = re.findall(
        r"(?m)^!\[Figure ([1-6]):[^\]]+\]\(([^)]+)\)\s*$", manuscript
    )
    captions = re.findall(r"(?m)^\*\*Figure ([1-6])\. ([^*]+)\*\*", manuscript)
    callout_numbers = [int(number) for number, _ in callouts]
    caption_numbers = [int(number) for number, _ in captions]
    expected_paths = [
        f"../week16_outputs/core_figures_v4_a1/fig{number}_{suffix}.png"
        for number, suffix in (
            (1, "evidence_roles"),
            (2, "model_baselines"),
            (3, "risk_coverage"),
            (4, "interval_coverage_width"),
            (5, "robustness_and_stability"),
            (6, "failure_chain"),
        )
    ]
    caption_paragraphs = {
        int(number): match.group(0)
        for number in range(1, 7)
        if (
            match := re.search(
                rf"(?ms)^\*\*Figure {number}\.[^\n]+\*\*.*?(?=\n\n(?:###|##|!\[Figure)|\Z)",
                manuscript,
            )
        )
    }
    required_caption_tokens = {
        1: ("two development source families", "complete cases", "untouched"),
        2: ("campaign-macro", "five frozen seeds", "complete cases"),
        3: ("non-identifiable", "hash tie-break", "complete cases"),
        4: ("nominal 90%", "complete cases", "campaign-macro"),
        5: ("post-result", "deltas", "constant"),
        6: ("non-causal", "two-family", "Tongji"),
    }
    missing_caption_tokens = {
        number: [
            token
            for token in tokens
            if token.lower() not in caption_paragraphs.get(number, "").lower()
        ]
        for number, tokens in required_caption_tokens.items()
    }
    return {
        "callout_numbers": callout_numbers,
        "caption_numbers": caption_numbers,
        "paths": [path for _, path in callouts],
        "expected_paths": expected_paths,
        "missing_caption_tokens": missing_caption_tokens,
        "passed": (
            callout_numbers == list(range(1, 7))
            and caption_numbers == list(range(1, 7))
            and [path for _, path in callouts] == expected_paths
            and all(not missing for missing in missing_caption_tokens.values())
        ),
    }


def audit(workspace: Path, manuscript_path: Path, bibliography_path: Path) -> dict[str, object]:
    manuscript = manuscript_path.read_text(encoding="utf-8")
    bibliography = bibliography_path.read_text(encoding="utf-8")

    matr_manifest_path = workspace / (
        "research/early_cycle_shift/authorized_runs/"
        f"{AUTHORIZATION_ID}/development_release_matr_severson_fastcharge_2019_v0/"
        "package_manifest.json"
    )
    isu_manifest_path = workspace / (
        "research/early_cycle_shift/authorized_runs/"
        f"{AUTHORIZATION_ID}/development_release_isu_ilcc_2024_v0/package_manifest.json"
    )
    selection_path = workspace / RUN_ROOT / "lodo_v1/selection_record.json"
    h1_path = workspace / RUN_ROOT / "analysis_v3/h1_report.json"
    h2_path = workspace / RUN_ROOT / "analysis_v3/h2_development_report.json"
    robustness_path = workspace / RUN_ROOT / "robustness_v1/robustness_report.json"
    stability_path = workspace / (
        "research/early_cycle_shift/week16_outputs/decision_stability_v1_a2/"
        "decision_stability_report.json"
    )
    figure_dir = workspace / "research/early_cycle_shift/week16_outputs/core_figures_v4_a1"
    figure_manifest_path = figure_dir / "figure_manifest.json"
    interval_path = figure_dir / "data/fig4_interval_coverage_width.csv"

    evidence_paths = [
        matr_manifest_path,
        isu_manifest_path,
        selection_path,
        h1_path,
        h2_path,
        robustness_path,
        stability_path,
        figure_manifest_path,
        interval_path,
        manuscript_path,
        bibliography_path,
    ]
    missing = [relative(workspace, path) for path in evidence_paths if not path.is_file()]
    if missing:
        raise ManuscriptAuditError(f"missing audit evidence: {missing}")

    matr = read_json(matr_manifest_path)
    isu = read_json(isu_manifest_path)
    selection = read_json(selection_path)
    h1 = read_json(h1_path)
    h2 = read_json(h2_path)
    robustness = read_json(robustness_path)
    stability = read_json(stability_path)
    figure_manifest = read_json(figure_manifest_path)
    interval_rows = read_csv(interval_path)

    checks: list[dict[str, object]] = []

    def rel(path: Path) -> str:
        return relative(workspace, path)

    observed_counts = {
        "matr_p50": matr["landmark_counts"]["50"],
        "matr_p100": matr["landmark_counts"]["100"],
        "isu_p50": isu["landmark_counts"]["50"],
        "isu_p100": isu["landmark_counts"]["100"],
    }
    expected_counts = {
        "matr_p50": (134, 83, 51),
        "matr_p100": (134, 83, 51),
        "isu_p50": (249, 203, 46),
        "isu_p100": (243, 203, 40),
    }
    compact_counts = {
        key: (
            int(value["physical_cell_count"]),
            int(value["observed_event_count"]),
            int(value["right_censored_count"]),
        )
        for key, value in observed_counts.items()
    }
    checks.append(
        make_check(
            "development_release_counts",
            compact_counts == expected_counts,
            expected_counts,
            compact_counts,
            [rel(matr_manifest_path), rel(isu_manifest_path)],
        )
    )

    selected = {
        prefix: selection["model_selection_by_prefix"][prefix]["selected_model_id"]
        for prefix in ("50", "100")
    }
    expected_selected = {
        "50": "hist_gradient_boosting_early_features",
        "100": "random_forest_early_features",
    }
    checks.append(
        make_check(
            "selected_models",
            selected == expected_selected,
            expected_selected,
            selected,
            [rel(selection_path)],
        )
    )

    h1_units = sum(
        int(h1["prefix_reports"][prefix]["primary_unit_count"])
        for prefix in ("50", "100")
    )
    h1_unique = {
        int(row["unique_joint_risk_score_count"])
        for prefix in ("50", "100")
        for row in h1["prefix_reports"][prefix]["primary_unit_reports"]
    }
    h1_observed = {
        "unit_count": h1_units,
        "unique_score_counts": sorted(h1_unique),
        "status": h1["result_status"],
        "supported": h1["h1_supported_for_at_least_one_primary_landmark"],
    }
    h1_expected = {
        "unit_count": 20,
        "unique_score_counts": [1],
        "status": "not_estimable_constant_joint_risk_in_all_primary_units",
        "supported": False,
    }
    checks.append(
        make_check("h1_constant_score_result", h1_observed == h1_expected, h1_expected, h1_observed, [rel(h1_path)])
    )

    p100 = h2["prefix_reports"]["100"]
    comparisons = p100["aggregate_reports"]["joint_vs_single_point_comparisons"]
    uncertainty = comparisons["uncertainty_only"]
    bootstrap = p100["paired_bootstrap"]["joint_minus_single_method_intervals"]["uncertainty_only"]
    h2_observed = {
        "aurc_delta": float(uncertainty["joint_minus_baseline_median_seed_campaign_macro_aurc"]),
        "risk80_delta": float(uncertainty["joint_minus_baseline_median_seed_campaign_macro_80_percent_risk"]),
        "risk80_ci_lower": float(bootstrap["campaign_macro_80_percent_risk_delta"]["lower"]),
        "risk80_ci_upper": float(bootstrap["campaign_macro_80_percent_risk_delta"]["upper"]),
        "confirmatory_support_evaluated": h2["h2_confirmatory_support_evaluated"],
        "scientific_support_allowed": h2["h2_scientific_support_claim_allowed"],
    }
    h2_expected = {
        "aurc_delta": 0.028272647091809988,
        "risk80_delta": 0.04580110771539414,
        "risk80_ci_lower": 0.010680002317968706,
        "risk80_ci_upper": 0.08502539830472623,
        "confirmatory_support_evaluated": False,
        "scientific_support_allowed": False,
    }
    h2_passed = all(
        close(h2_observed[key], h2_expected[key])
        for key in ("aurc_delta", "risk80_delta", "risk80_ci_lower", "risk80_ci_upper")
    ) and all(
        h2_observed[key] == h2_expected[key]
        for key in ("confirmatory_support_evaluated", "scientific_support_allowed")
    )
    checks.append(make_check("h2_p100_negative_result", h2_passed, h2_expected, h2_observed, [rel(h2_path)]))

    p50_methods = h2["prefix_reports"]["50"]["aggregate_reports"]["method_reports"]
    p50_values = {
        method: float(report["median_seed_campaign_macro_aurc"])
        for method, report in p50_methods.items()
    }
    checks.append(
        make_check(
            "p50_four_nonrandom_rankings_tied",
            len({round(value, 12) for value in p50_values.values()}) == 1,
            "one shared median campaign-macro AURC across four methods",
            p50_values,
            [rel(h2_path)],
        )
    )

    interval_by_prefix: dict[int, dict[str, float]] = {}
    for prefix in (50, 100):
        rows = [
            row
            for row in interval_rows
            if int(row["prefix_p"]) == prefix
            and row["source_family_id"] == "campaign_macro"
        ]
        interval_by_prefix[prefix] = {
            "coverage": sum(float(row["empirical_interval_coverage"]) for row in rows) / len(rows),
            "width": sum(float(row["mean_log_interval_width"]) for row in rows) / len(rows),
            "unit_count": len(rows),
        }
    interval_expected = {
        50: {"coverage": 0.627514986053, "width": 1.47052893423, "unit_count": 5},
        100: {"coverage": 0.5255029972104, "width": 1.17592784213, "unit_count": 5},
    }
    interval_passed = all(
        interval_by_prefix[prefix]["unit_count"] == interval_expected[prefix]["unit_count"]
        and close(interval_by_prefix[prefix]["coverage"], interval_expected[prefix]["coverage"], 1e-9)
        and close(interval_by_prefix[prefix]["width"], interval_expected[prefix]["width"], 1e-9)
        for prefix in (50, 100)
    )
    checks.append(
        make_check(
            "nominal_90_interval_summary",
            interval_passed,
            interval_expected,
            interval_by_prefix,
            [rel(interval_path), rel(robustness_path)],
        )
    )

    stability_observed = {
        "comparison_units": int(stability["comparison_unit_count"]),
        "rank_estimable": int(stability["risk_rank_estimable_unit_count"]),
        "rank_not_estimable": int(stability["risk_rank_not_estimable_unit_count"]),
        "minimum_jaccard": min(float(row["worst_min_accepted_set_jaccard"]) for row in stability["worst_by_prefix_scenario"]),
        "maximum_flip_rate": max(float(row["worst_max_decision_flip_rate"]) for row in stability["worst_by_prefix_scenario"]),
    }
    stability_expected = {
        "comparison_units": 700,
        "rank_estimable": 0,
        "rank_not_estimable": 700,
        "minimum_jaccard": 1.0,
        "maximum_flip_rate": 0.0,
    }
    checks.append(
        make_check(
            "post_result_pseudo_stability",
            stability_observed == stability_expected,
            stability_expected,
            stability_observed,
            [rel(stability_path)],
        )
    )

    boundary_assertions = {
        "h1_right_censored_point_scored": h1["assertions"]["right_censored_rows_point_scored"],
        "robustness_right_censored_point_scored": robustness["assertions"]["right_censored_rows_point_scored"],
        "figure_right_censored_point_scored": figure_manifest["assertions"]["right_censored_rows_point_scored"],
        "tongji_input_read": figure_manifest["assertions"]["tongji_input_read"],
        "tongji_truth_read": figure_manifest["assertions"]["tongji_truth_read"],
        "tongji_scored": figure_manifest["assertions"]["tongji_scored"],
    }
    checks.append(
        make_check(
            "evidence_boundary_assertions",
            not any(boundary_assertions.values()),
            "all false",
            boundary_assertions,
            [rel(h1_path), rel(robustness_path), rel(figure_manifest_path)],
        )
    )

    output_mismatches: list[str] = []
    for record in figure_manifest["outputs"]:
        output_path = figure_dir / str(record["path"])
        if not output_path.is_file() or sha256_file(output_path) != str(record["sha256"]).upper():
            output_mismatches.append(str(record["path"]))
    checks.append(
        make_check(
            "figure_output_hashes",
            not output_mismatches,
            "all 26 declared outputs present and hash-matched",
            {"declared": len(figure_manifest["outputs"]), "mismatches": output_mismatches},
            [rel(figure_manifest_path)],
        )
    )

    citation_keys = sorted(set(re.findall(r"@([A-Za-z][A-Za-z0-9_:-]+)", manuscript)))
    bibliography_keys = set(re.findall(r"(?m)^@[A-Za-z]+\{([^,]+),", bibliography))
    missing_citations = sorted(set(citation_keys) - bibliography_keys)
    checks.append(
        make_check(
            "citation_resolution",
            not missing_citations,
            "every manuscript citation key exists in references.bib",
            {"citation_key_count": len(citation_keys), "missing": missing_citations},
            [rel(manuscript_path), rel(bibliography_path)],
        )
    )

    abstract = section_body(manuscript, "Abstract")
    abstract_word_count = len(words(abstract))
    checks.append(
        make_check(
            "abstract_word_limit",
            1 <= abstract_word_count <= 250,
            "1-250 words",
            abstract_word_count,
            [rel(manuscript_path)],
        )
    )

    highlights_body = section_body(manuscript, "Highlights")
    highlights = [line[2:].strip() for line in highlights_body.splitlines() if line.startswith("- ")]
    highlight_lengths = [len(item) for item in highlights]
    checks.append(
        make_check(
            "highlights_format",
            3 <= len(highlights) <= 5 and all(length <= 85 for length in highlight_lengths),
            "3-5 highlights, each <=85 characters",
            {"count": len(highlights), "character_lengths": highlight_lengths},
            [rel(manuscript_path)],
        )
    )

    figure_integration = figure_integration_observation(manuscript)
    checks.append(
        make_check(
            "figure_callouts_captions_order_and_boundaries",
            bool(figure_integration["passed"]),
            "Figures 1-6 called out and captioned once, in order, with V4 paths and boundary tokens",
            figure_integration,
            [rel(manuscript_path), rel(figure_manifest_path)],
        )
    )
    negative_control = re.sub(
        r"(?ms)^\*\*Figure 1\.[^\n]+\*\*.*?(?=\n\n(?:###|##|!\[Figure)|\Z)",
        "",
        manuscript,
        count=1,
    )
    negative_control_observation = figure_integration_observation(negative_control)
    checks.append(
        make_check(
            "figure_caption_deletion_negative_control",
            not bool(negative_control_observation["passed"]),
            "deleting Figure 1 caption must make integration validation fail",
            {
                "caption_numbers_after_deletion": negative_control_observation[
                    "caption_numbers"
                ],
                "validator_passed_after_deletion": negative_control_observation["passed"],
            },
            [rel(manuscript_path)],
        )
    )

    required_sections = [
        "## Highlights",
        "## Abstract",
        "## Keywords",
        "## 1. Introduction",
        "## 2. Methods",
        "## 3. Results",
        "## 4. Discussion",
        "## 5. Conclusions",
        "## Data and code availability statement (draft)",
        "## Reporting boundary",
        "## References",
    ]
    section_counts = {heading: manuscript.count(heading) for heading in required_sections}
    checks.append(
        make_check(
            "required_sections_unique",
            all(count == 1 for count in section_counts.values()),
            "each required section appears once",
            section_counts,
            [rel(manuscript_path)],
        )
    )

    required_tokens = [
        "two-family development",
        "not as evidence of chemistry-invariant generalization",
        "post-result amendment",
        "mechanical pre-metric fixes",
        "right-censored",
        "not scored by an independent external custodian",
        "does not validate a superior lifetime predictor",
    ]
    missing_tokens = [token for token in required_tokens if token.lower() not in manuscript.lower()]
    checks.append(
        make_check(
            "claim_boundary_language",
            not missing_tokens,
            required_tokens,
            {"missing": missing_tokens},
            [rel(manuscript_path)],
        )
    )

    all_passed = all(bool(check["passed"]) for check in checks)
    evidence_receipts = [
        {
            "path": rel(path),
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
        for path in evidence_paths
    ]
    return {
        "schema_version": "lifetwin.manuscript_evidence_audit.v1",
        "audit_role": "deterministic_consistency_check_not_scientific_validation",
        "manuscript": rel(manuscript_path),
        "bibliography": rel(bibliography_path),
        "all_passed": all_passed,
        "passed_check_count": sum(bool(check["passed"]) for check in checks),
        "total_check_count": len(checks),
        "checks": checks,
        "evidence_receipts": evidence_receipts,
        "assertions": {
            "scientific_evidence_grade_changed": False,
            "holdout_opened_or_scored": False,
            "model_retrained_or_reselected": False,
            "files_modified_outside_audit_output": False,
        },
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate the LifeTwin manuscript against frozen machine evidence."
    )
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--manuscript", required=True, type=Path)
    parser.add_argument("--bibliography", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    workspace = args.workspace.resolve()
    manuscript_path = args.manuscript.resolve()
    bibliography_path = args.bibliography.resolve()
    output_path = args.output.resolve()
    payload = audit(workspace, manuscript_path, bibliography_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"checks={payload['passed_check_count']}/{payload['total_check_count']}")
    print(f"all_passed={str(payload['all_passed']).lower()}")
    print(f"output={relative(workspace, output_path)}")
    if not payload["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
