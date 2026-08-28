# A60 强生存基线结果索引（2026-08-27）

A60 已完成并通过 payload 终态复核。它在 MATR、ISU、Michigan 各来源内部，用同一完整前 1–100 前缀、同一 5×5 cell-wise nested OOF、同一延迟入组区间似然比较 log-normal AFT 和 Weibull AFT 的轨迹、前 10 点及截距模型。

## 结果要点

- log-normal AFT：轨迹相对前 10 点的 ΔNLL 在 MATR、ISU、Michigan 分别为 -0.1196、-0.0281、-0.0417，三个来源内方向一致。
- Weibull AFT：相应 ΔNLL 为 +0.3864、+0.00285、-0.0699，方向不一致。
- 相对截距模型，轨迹在 MATR、ISU 的两种分布下均更好；Michigan 在两种分布下均更差。

因此可采信的结论是：完整前缀存在额外预测信号，但绝对区间 NLL 的优势对来源和分布敏感。下一前向主实验应采用删失感知、区间明确可排序的 cell-pair 相对排序任务，检验未见来源 LODO，而不是把本次 source-within NLL 包装成跨来源效能。

## 证据边界

A60 是 post-result development diagnostic，不增加 family、comparable、model-ready 或 holdout，不是 pooled、LODO 或外部验证，未打开 Tongji，当前科学指针仍为 A44R2。机器入口为 [A60_RESULT_INDEX_20260827.json](A60_RESULT_INDEX_20260827.json)。
