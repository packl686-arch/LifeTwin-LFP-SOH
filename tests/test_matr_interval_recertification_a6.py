from lifetwin.data.matr_interval_recertification_a6 import derive_matr_a6_record


def test_matr_a6_interval_uses_fixed_nominal_capacity_and_exact_p100() -> None:
    capacities = [1.1] * 130
    capacities[109] = 0.87
    record = derive_matr_a6_record(capacities, physical_cell_id="cell")
    primary = record["variants"]["primary_80"]
    assert record["reference_capacity_Ah"] == 1.1
    assert primary["at_risk"] is True
    assert primary["left_bound_coordinate"] == 109
    assert primary["right_bound_coordinate"] == 110


def test_matr_a6_marks_short_followup_outside_risk_set() -> None:
    record = derive_matr_a6_record([1.1] * 99, physical_cell_id="short")
    primary = record["variants"]["primary_80"]
    assert primary["state"] == "exact_landmark_missing"
    assert primary["at_risk"] is False

