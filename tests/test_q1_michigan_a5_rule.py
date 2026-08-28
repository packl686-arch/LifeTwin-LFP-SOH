from pathlib import Path

from lifetwin.experiments.q1_michigan_a5_rule import validate_michigan_a5_rule


ROOT = Path(__file__).resolve().parents[1]


def test_michigan_a5_rule_is_post_result_development_only() -> None:
    result = validate_michigan_a5_rule(ROOT)
    assert result["assertions"]["post_result_recertification_disclosed"]
    assert result["assertions"]["40_cells_one_family"]
    assert result["assertions"]["four_A5_endpoint_variants"]
    assert result["assertions"]["training_authorized"] is False
