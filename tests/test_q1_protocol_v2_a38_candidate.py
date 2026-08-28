from pathlib import Path

from lifetwin.experiments.q1_protocol_v2_a38_candidate import validate_a38_file


def test_a38_farasis_semantics_pilot_is_candidate_only() -> None:
    validate_a38_file(Path(__file__).resolve().parents[1])
