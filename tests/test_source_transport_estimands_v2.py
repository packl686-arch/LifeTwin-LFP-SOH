from __future__ import annotations

import numpy as np

from scripts.simulate_source_transport_estimands_v2 import (
    DISTRIBUTIONS,
    _draw_standardized,
    simulate_nested_selection,
    simulate_transport,
)


def test_standardized_effect_generators_have_expected_tail_direction() -> None:
    rng = np.random.default_rng(20260823)
    draws = {
        name: _draw_standardized(rng, name, (200_000,))
        for name in DISTRIBUTIONS
    }
    for values in draws.values():
        assert abs(float(np.mean(values))) < 0.02
        assert 0.94 < float(np.std(values)) < 1.06
    assert float(np.quantile(draws["positive_skew"], 0.99)) > float(
        np.quantile(draws["normal"], 0.99)
    )


def test_transport_simulation_reports_all_deployment_estimands() -> None:
    rows = simulate_transport(replicates=300, family_counts=(5,))
    assert len(rows) == 4 * 2 * 2 * 2
    required = {
        "reference_benefit_probability",
        "reference_harm_probability",
        "reference_q90_family_effect",
        "mean_ci_coverage_probability",
        "new_family_pi_coverage_probability",
        "mean_harm_probability_upper_95",
        "mean_worst_observed_family_effect",
        "probability_all_population_success_rules_pass",
    }
    assert required <= set(rows[0])
    for row in rows:
        for key in (
            "reference_benefit_probability",
            "reference_harm_probability",
            "mean_ci_coverage_probability",
            "new_family_pi_coverage_probability",
            "probability_all_population_success_rules_pass",
        ):
            assert 0.0 <= float(row[key]) <= 1.0


def test_nested_selection_uses_fresh_outer_families() -> None:
    rows = simulate_nested_selection(replicates=1_000)
    assert len(rows) == 2 * 4 * 4
    assert all(abs(float(row["mean_outer_estimation_error"])) < 0.03 for row in rows)
    assert any(float(row["mean_inner_selection_optimism"]) < -0.01 for row in rows)
    assert all(
        0.0 <= float(row["probability_select_truly_best_candidate"]) <= 1.0
        for row in rows
    )

