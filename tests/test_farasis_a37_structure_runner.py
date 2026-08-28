from lifetwin.experiments.farasis_a37_source_lock import RUN_ID
from lifetwin.experiments.farasis_a37_structure_runner import _CELL_FILE


def test_farasis_member_contract_requires_cell_path_and_numeric_suffix() -> None:
    assert _CELL_FILE.fullmatch("raw_data/PA-b1/001_single_parquet_with_soc_and_corrections.parquet")
    assert not _CELL_FILE.fullmatch("raw_data/PA-b1/001.parquet")
    assert not _CELL_FILE.fullmatch("../outside/001_single_parquet_with_soc_and_corrections.parquet")


def test_farasis_runner_is_bound_to_single_run() -> None:
    assert RUN_ID == "FARASIS_A37_STRUCTURE_AUDIT_V2_1_A1"
