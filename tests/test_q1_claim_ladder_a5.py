from pathlib import Path

from lifetwin.experiments.q1_claim_ladder_a5 import validate_claim_ladder_a5


ROOT = Path(__file__).resolve().parents[1]


def test_claim_ladder_matches_both_planning_outputs() -> None:
    result = validate_claim_ladder_a5(ROOT)
    assert result["original_transport_scenarios"] == 128
    assert result["extension_transport_scenarios"] == 64
    assert result["combined_transport_scenarios"] == 192
    assert result["nested_selection_scenarios"] == 32
    assert result["family_counts"] == [5, 8, 10, 20, 30, 40]
