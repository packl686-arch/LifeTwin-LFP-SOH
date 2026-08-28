from lifetwin.experiments.farasis_a37r2_structure_runner import _member_match


def test_a37r2_allows_updated_filename_suffix_and_nested_paths() -> None:
    assert _member_match("raw_data/PB-b1/2_MP/029_single_parquet_with_soc_and_corrections_updated.parquet")
    assert _member_match("raw_data/PA-b1/001_single_parquet_with_soc_and_corrections.parquet")
    assert not _member_match("raw_data/PA-b1/../001_single_parquet_with_soc_and_corrections.parquet")
    assert not _member_match("raw_data/PA-b1/001_single_parquet_with_soc_and_corrections.csv")
