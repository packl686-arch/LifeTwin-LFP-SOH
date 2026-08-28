# Farasis A57 结果索引（2026-08-27）

这是 A57 的追加式、只读解释入口，不覆盖 A56/A56R6 或 A57 原始运行产物。

- A57 对 123 个原始 Parquet 成员完成了 outcome-free 坐标与巡检过程审计；123/123 都没有官方 cycle 字段，physical-cycle mapping 未建立。
- 观测过程诊断为：`rpt_raw_order_reversal_cells=1`、`step_raw_order_reversal_cells=123`、4 个 schema variants（13/30/37/43）。这些数来自原始行序诊断，不把排序后的单调性冒充采集顺序证据。
- 坐标结论为 `EFC_time_or_observation_route_only`；planned-vs-realized RPT schedule 和 cross-source measurement comparability 均未建立。不得把 Farasis 的 RPT ordinal、step、throughput 或 timestamp 改写成 p100/physical cycle 100。
- A56R6 的 grouped C/3 RPT 支持结果仍为 `123 total → 117 at risk → 58 interval events + 59 right-censored`；A57 不改变这条结果，也不增加当前支持、可比、model-ready 或 holdout 计数。
- A57 没有导出容量、寿命标签、raw curve 或个体 member path；Tongji 未访问，训练未授权。A44R2 继续是 current scientific state。

机器入口：`FARASIS_A57_RESULT_INDEX_20260827.json`。运行聚合和匿名 QC 的路径、哈希及 `COMPLETE`/payload manifest 绑定均见该 JSON。

科学边界：A57 说明当前 schema 不能支持共同 p100 主路线，但不证明 Farasis 的 EFC/time 或 observation-specific 路线永远不可研究。下一版必须重新冻结估计对象、时间坐标、测量构造和巡检假设，再决定是否做 source-specific exploratory model；不能用 A57 结果事后挑选更有利坐标。
