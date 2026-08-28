from lifetwin.experiments.farasis_a38_pilot_runner import _member_match


def test_a38_member_selection_is_path_only() -> None:
    assert _member_match(
        "raw_data/PA-b1/001_single_parquet_with_soc_and_corrections.parquet"
    )
    assert _member_match(
        "raw_data/PB-b1/1_CCCV/020_single_parquet_with_soc_and_corrections.parquet"
    )
    assert _member_match(
        "raw_data/PB-b1/2_MP/029_single_parquet_with_soc_and_corrections_updated.parquet"
    )
