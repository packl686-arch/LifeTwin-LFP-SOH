from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import beta, norm, t


MASTER_SEED = 20260823
TRANSPORT_REPLICATES = 4_000
SELECTION_REPLICATES = 10_000
TRUE_MEAN = -0.03
HARM_THRESHOLD = 0.05
FAMILY_COUNTS = (5, 8, 10, 20)
BETWEEN_FAMILY_SD = (0.05, 0.10)
DISTRIBUTIONS = ("normal", "student_t3", "positive_skew", "rare_harm_mixture")
WITHIN_SE_PATTERNS = ("equal_0p02", "heteroscedastic_mean_0p02_cv_0p75")
INFERENCE_MODES = {
    "single_prespecified_primary": 0.05,
    "four_confirmatory_bonferroni": 0.05 / 4.0,
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _draw_standardized(
    rng: np.random.Generator,
    distribution: str,
    shape: tuple[int, ...],
) -> np.ndarray:
    if distribution == "normal":
        return rng.normal(size=shape)
    if distribution == "student_t3":
        return rng.standard_t(df=3, size=shape) / np.sqrt(3.0)
    if distribution == "positive_skew":
        # Exp(1)-1 has mean zero, variance one, and a long harmful tail.
        return rng.exponential(scale=1.0, size=shape) - 1.0
    if distribution == "rare_harm_mixture":
        # Five percent of families receive a +4 SD shift.  Centre and scale the
        # mixture so every named scenario still has mean zero and variance one.
        contaminated = rng.random(size=shape) < 0.05
        raw = rng.normal(size=shape) + 4.0 * contaminated
        return (raw - 0.20) / np.sqrt(1.76)
    raise ValueError(f"unknown distribution: {distribution}")


def _draw_within_se(
    rng: np.random.Generator,
    pattern: str,
    shape: tuple[int, ...],
) -> np.ndarray:
    if pattern == "equal_0p02":
        return np.full(shape, 0.02, dtype=float)
    if pattern == "heteroscedastic_mean_0p02_cv_0p75":
        cv = 0.75
        sigma = np.sqrt(np.log1p(cv * cv))
        mu = np.log(0.02) - 0.5 * sigma * sigma
        return rng.lognormal(mean=mu, sigma=sigma, size=shape)
    raise ValueError(f"unknown within-family SE pattern: {pattern}")


def _latent_reference(
    distribution: str,
    tau: float,
    *,
    draws: int = 500_000,
) -> dict[str, float]:
    # A separate deterministic stream prevents scenario loop order from changing
    # the declared planning reference quantities.
    seed_material = f"{MASTER_SEED}|{distribution}|{tau:.8f}".encode("utf-8")
    seed = int.from_bytes(hashlib.sha256(seed_material).digest()[:8], "little")
    rng = np.random.default_rng(seed)
    effects = TRUE_MEAN + tau * _draw_standardized(rng, distribution, (draws,))
    return {
        "reference_mean_family_effect": float(np.mean(effects)),
        "reference_benefit_probability": float(np.mean(effects < 0.0)),
        "reference_harm_probability": float(np.mean(effects > HARM_THRESHOLD)),
        "reference_q90_family_effect": float(np.quantile(effects, 0.90)),
    }


def simulate_transport(
    *,
    replicates: int = TRANSPORT_REPLICATES,
    family_counts: tuple[int, ...] = FAMILY_COUNTS,
) -> list[dict[str, Any]]:
    rng = np.random.default_rng(MASTER_SEED)
    rows: list[dict[str, Any]] = []
    references = {
        (distribution, tau): _latent_reference(distribution, tau)
        for distribution in DISTRIBUTIONS
        for tau in BETWEEN_FAMILY_SD
    }
    for distribution in DISTRIBUTIONS:
        for tau in BETWEEN_FAMILY_SD:
            reference = references[(distribution, tau)]
            for within_pattern in WITHIN_SE_PATTERNS:
                for inference_mode, alpha in INFERENCE_MODES.items():
                    for family_count in family_counts:
                        shape = (replicates, family_count)
                        latent = TRUE_MEAN + tau * _draw_standardized(
                            rng, distribution, shape
                        )
                        within_se = _draw_within_se(rng, within_pattern, shape)
                        observed = latent + rng.normal(size=shape) * within_se
                        means = observed.mean(axis=1)
                        observed_variance = observed.var(axis=1, ddof=1)
                        mean_within_variance = np.mean(within_se**2, axis=1)
                        tau2_hat = np.maximum(
                            observed_variance - mean_within_variance, 0.0
                        )
                        mean_variance = (
                            tau2_hat / family_count
                            + np.sum(within_se**2, axis=1) / family_count**2
                        )
                        critical = float(
                            t.ppf(1.0 - alpha / 2.0, df=family_count - 1)
                        )
                        half_width = critical * np.sqrt(mean_variance)
                        ci_lower = means - half_width
                        ci_upper = means + half_width
                        prediction_half_width = critical * np.sqrt(
                            tau2_hat + mean_variance
                        )
                        pi_lower = means - prediction_half_width
                        pi_upper = means + prediction_half_width
                        future_latent = TRUE_MEAN + tau * _draw_standardized(
                            rng, distribution, (replicates,)
                        )

                        empirical_benefit = np.mean(observed < 0.0, axis=1)
                        empirical_harm = np.mean(
                            observed > HARM_THRESHOLD, axis=1
                        )
                        harm_count = np.sum(
                            observed > HARM_THRESHOLD, axis=1
                        )
                        harm_upper_95 = beta.ppf(
                            0.95,
                            harm_count + 0.5,
                            family_count - harm_count + 0.5,
                        )
                        q90 = np.quantile(observed, 0.90, axis=1)
                        worst = np.max(observed, axis=1)
                        decision = (
                            (ci_upper < 0.0)
                            & (pi_upper <= HARM_THRESHOLD)
                            & (harm_upper_95 < 0.10)
                            & (worst <= HARM_THRESHOLD)
                        )

                        row: dict[str, Any] = {
                            "distribution": distribution,
                            "between_family_sd": tau,
                            "within_family_se_pattern": within_pattern,
                            "inference_mode": inference_mode,
                            "family_count": family_count,
                            "replicates": replicates,
                            "alpha": alpha,
                            **reference,
                            "mean_estimated_family_effect": float(np.mean(means)),
                            "mean_ci_coverage_probability": float(
                                np.mean(
                                    (ci_lower <= TRUE_MEAN)
                                    & (ci_upper >= TRUE_MEAN)
                                )
                            ),
                            "mean_ci_half_width": float(np.mean(half_width)),
                            "new_family_pi_coverage_probability": float(
                                np.mean(
                                    (pi_lower <= future_latent)
                                    & (pi_upper >= future_latent)
                                )
                            ),
                            "mean_new_family_pi_upper_bound": float(
                                np.mean(pi_upper)
                            ),
                            "mean_empirical_benefit_probability": float(
                                np.mean(empirical_benefit)
                            ),
                            "mean_empirical_harm_probability": float(
                                np.mean(empirical_harm)
                            ),
                            "mean_harm_probability_upper_95": float(
                                np.mean(harm_upper_95)
                            ),
                            "mean_estimated_q90_family_effect": float(np.mean(q90)),
                            "mean_worst_observed_family_effect": float(
                                np.mean(worst)
                            ),
                            "probability_all_population_success_rules_pass": float(
                                np.mean(decision)
                            ),
                        }
                        rows.append(row)
    return rows


def simulate_nested_selection(
    *,
    replicates: int = SELECTION_REPLICATES,
) -> list[dict[str, Any]]:
    rng = np.random.default_rng(MASTER_SEED + 1)
    candidate_means = np.array([-0.03, -0.02, -0.01, 0.00])
    rows: list[dict[str, Any]] = []
    for tau in BETWEEN_FAMILY_SD:
        observed_sd = float(np.hypot(tau, 0.02))
        for development_families in (3, 4, 5, 8):
            inner = rng.normal(
                loc=candidate_means[None, :, None],
                scale=observed_sd,
                size=(replicates, len(candidate_means), development_families),
            )
            inner_means = inner.mean(axis=2)
            selected = np.argmin(inner_means, axis=1)
            selected_true_mean = candidate_means[selected]
            selected_inner_mean = inner_means[np.arange(replicates), selected]
            for outer_families in (2, 3, 5, 8):
                outer = rng.normal(
                    loc=selected_true_mean[:, None],
                    scale=observed_sd,
                    size=(replicates, outer_families),
                )
                outer_mean = outer.mean(axis=1)
                outer_se = outer.std(axis=1, ddof=1) / np.sqrt(outer_families)
                critical = float(t.ppf(0.975, df=outer_families - 1))
                outer_upper = outer_mean + critical * outer_se
                rows.append(
                    {
                        "between_family_sd": tau,
                        "within_family_se": 0.02,
                        "candidate_true_means": ";".join(
                            f"{value:.2f}" for value in candidate_means
                        ),
                        "development_family_count": development_families,
                        "outer_family_count": outer_families,
                        "replicates": replicates,
                        "probability_select_truly_best_candidate": float(
                            np.mean(selected == 0)
                        ),
                        "mean_selected_true_effect": float(
                            np.mean(selected_true_mean)
                        ),
                        "mean_inner_selection_optimism": float(
                            np.mean(selected_inner_mean - selected_true_mean)
                        ),
                        "mean_outer_estimation_error": float(
                            np.mean(outer_mean - selected_true_mean)
                        ),
                        "probability_outer_ci_entirely_below_zero": float(
                            np.mean(outer_upper < 0.0)
                        ),
                    }
                )
    return rows


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_outputs(output_dir: Path) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=False)
    transport_rows = simulate_transport()
    selection_rows = simulate_nested_selection()
    transport_path = output_dir / "transport_estimand_sensitivity.csv"
    selection_path = output_dir / "nested_selection_sensitivity.csv"
    _write_csv(transport_path, transport_rows)
    _write_csv(selection_path, selection_rows)

    representative = [
        row
        for row in transport_rows
        if row["within_family_se_pattern"] == "heteroscedastic_mean_0p02_cv_0p75"
        and row["inference_mode"] == "single_prespecified_primary"
        and row["family_count"] in (5, 8, 20)
        and row["between_family_sd"] == 0.05
    ]
    summary = {
        "schema_version": "lifetwin.source_transport_planning.v2",
        "analysis_role": "prospective_design_planning_not_empirical_battery_evidence",
        "target_population": (
            "finite frozen registry of protocol-eligible public source families; "
            "future-source superpopulation is a sensitivity target only"
        ),
        "effect_direction": "negative candidate-minus-comparator effect favours candidate",
        "estimands": [
            "mean family effect",
            "benefit probability",
            "harmful-family probability above +0.05",
            "90th percentile family effect",
            "worst observed family effect",
            "new-family prediction interval",
        ],
        "transport_design": {
            "master_seed": MASTER_SEED,
            "replicates_per_scenario": TRANSPORT_REPLICATES,
            "family_counts": FAMILY_COUNTS,
            "between_family_sd": BETWEEN_FAMILY_SD,
            "distributions": DISTRIBUTIONS,
            "within_family_se_patterns": WITHIN_SE_PATTERNS,
            "inference_modes": INFERENCE_MODES,
            "true_mean": TRUE_MEAN,
            "harm_threshold": HARM_THRESHOLD,
        },
        "nested_selection_design": {
            "replicates_per_scenario": SELECTION_REPLICATES,
            "candidate_true_means": [-0.03, -0.02, -0.01, 0.0],
            "selection": "minimum inner development-family mean",
            "evaluation": "fresh independent outer source families",
        },
        "representative_scenarios": representative,
        "boundaries": {
            "battery_rows_read": False,
            "new_source_outcomes_read": False,
            "tongji_input_read": False,
            "tongji_truth_read": False,
            "tongji_scored": False,
            "scientific_evidence_grade_changed": False,
        },
    }
    summary_path = output_dir / "source_transport_planning_summary.json"
    summary_path.write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    declared = (transport_path, selection_path, summary_path)
    manifest = {
        "schema_version": "lifetwin.source_transport_planning_manifest.v2",
        "files": [
            {
                "name": path.name,
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
            for path in declared
        ],
        "analysis_role": "planning_only_not_empirical_result",
    }
    manifest_path = output_dir / "source_transport_planning_manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return {
        "transport_scenarios": len(transport_rows),
        "nested_selection_scenarios": len(selection_rows),
        "manifest_sha256": sha256_file(manifest_path),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    result = write_outputs(args.output_dir.resolve())
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

