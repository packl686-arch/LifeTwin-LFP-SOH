from lifetwin.experiments.farasis_a37r1_structure_runner import _CELL_FILE_R1, _member_match


def test_a37r1_allows_nested_protocol_directories_but_keeps_cell_key() -> None:
    assert _CELL_FILE_R1.fullmatch("raw_data/PB-b1/1_CCCV/020_single_parquet_with_soc_and_corrections.parquet")
    assert _CELL_FILE_R1.fullmatch("raw_data/PA-b1/001_single_parquet_with_soc_and_corrections.parquet")
    assert not _CELL_FILE_R1.fullmatch("raw_data/PA-b1/020_bad.csv")
    assert not _member_match("raw_data/PA-b1/../020_single_parquet_with_soc_and_corrections.parquet")
