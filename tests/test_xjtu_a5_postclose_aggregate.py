from lifetwin.data.xjtu_a5_postclose_aggregate import aggregate_xjtu_postclose


def _record(index: int, state: str, *, at_risk: bool) -> dict[str, object]:
    endpoint = {
        "qualification_state": state,
        "at_risk_p100": at_risk,
        "censor_type": "right" if at_risk else None,
        "left_bound_coordinate": 120 if at_risk else None,
        "right_bound_coordinate": None,
    }
    return {
        "opaque_cell_id": f"opaque-{index}",
        "proxy_exposure_flag": "flag" if index == 0 else None,
        "primary_80": dict(endpoint),
        "persistence_80": dict(endpoint),
        "threshold_79": dict(endpoint),
        "threshold_81": dict(endpoint),
    }


def test_postclose_aggregate_conserves_states_and_exposes_no_ids() -> None:
    records = [
        _record(index, "exact_p100_test_capacity_missing", at_risk=False)
        for index in range(55)
    ]
    result = aggregate_xjtu_postclose(records, custody_evidence={"hash": "x"})
    primary = result["primary_55"]["primary_80"]
    assert primary["qualification_state_count_sum"] == 55
    assert primary["structural_or_measurement_ineligible_count"] == 55
    assert result["exclusion_sensitivity_54"]["primary_80"][
        "qualification_state_count_sum"
    ] == 54
    assert result["individual_rows_or_ids_exported"] is False
    assert result["holdout_family_count_increment"] == 0
