from lifetwin.data.interval_endpoint_variants_a5 import (
    CapacityVisit,
    derive_four_a5_variants,
)


def _visits() -> list[CapacityVisit]:
    values = {cycle: 2.0 for cycle in range(1, 11)}
    values.update({100: 1.9, 110: 1.5, 120: 1.9, 130: 1.5, 140: 1.4})
    return [CapacityVisit(cycle, value) for cycle, value in sorted(values.items())]


def test_four_variants_keep_primary_and_persistence_distinct() -> None:
    variants = derive_four_a5_variants(_visits(), reference_capacity_Ah=2.0)
    assert variants["primary_80"].right_bound_coordinate == 110
    assert variants["primary_80"].first_crossing_recovery_observed
    assert variants["persistence_80"].right_bound_coordinate == 130
    assert variants["threshold_79"].threshold_capacity_Ah == 1.58
    assert variants["threshold_81"].threshold_capacity_Ah == 1.62


def test_missing_exact_landmark_is_not_imputed() -> None:
    visits = [item for item in _visits() if item.coordinate != 100]
    variants = derive_four_a5_variants(visits, reference_capacity_Ah=2.0)
    assert not variants["primary_80"].at_risk
    assert variants["primary_80"].state == "exact_landmark_missing"
