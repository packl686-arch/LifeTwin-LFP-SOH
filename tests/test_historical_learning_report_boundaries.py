from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / (
    "research/early_cycle_shift/"
    "LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md"
)


def _table_starts(lines: list[str]) -> list[int]:
    return [
        index
        for index, line in enumerate(lines)
        if line.startswith("|") and (index == 0 or not lines[index - 1].startswith("|"))
    ]


def test_report_first_screen_exposes_current_zero_zero_boundary() -> None:
    first_screen = "\n".join(REPORT.read_text(encoding="utf-8").splitlines()[:55])
    assert "V1_HISTORICAL_EXPLORATORY" in first_screen
    assert "模型就绪开发来源 = 0" in first_screen
    assert "有效区间内部留出 = 0" in first_screen
    assert "V2 区间删失模型与强基线真实结果 = 0" in first_screen
    assert "Tongji 是历史聚合资格已暴露的同路径过程封存候选" in first_screen


def test_every_empirical_numeric_table_has_local_historical_label() -> None:
    lines = REPORT.read_text(encoding="utf-8").splitlines()
    empirical_tokens = (
        "p50",
        "p100",
        "AURC",
        "80%风险",
        "当前真实状态",
        "LifeTwin 当前状态",
    )
    for index in _table_starts(lines):
        header = lines[index]
        if not any(token in header for token in empirical_tokens):
            continue
        local_context = "\n".join(lines[max(0, index - 8) : index])
        assert (
            "V1_HISTORICAL_EXPLORATORY" in local_context
            or "CURRENT CORRECTION" in local_context
        ), f"numeric table at line {index + 1} lacks a local evidence label"


def test_planning_simulation_table_cannot_be_read_as_empirical() -> None:
    text = REPORT.read_text(encoding="utf-8")
    heading = "### 56.3 新手应记住的结果"
    section = text.split(heading, 1)[1].split("### 56.4", 1)[0]
    assert "PLANNING_ONLY_NOT_EMPIRICAL" in section


def test_tongji_current_wording_does_not_claim_external_or_untouched() -> None:
    lines = REPORT.read_text(encoding="utf-8").splitlines()
    tongji_lines = [line for line in lines if "Tongji" in line]
    assert all("Tongji 未触碰" not in line for line in tongji_lines)
    assert all("Tongji 仍未打开" not in line for line in tongji_lines)
    first_screen = "\n".join(lines[:55])
    assert "不是外部验证" in first_screen
