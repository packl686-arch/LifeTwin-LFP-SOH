# A59R3 结果索引（2026-08-27）

## 证据等级

A59R3 是 post-result、development-only、source-within-family 的探索性诊断。它比较完整前 1–100 个观测位置构成的 5 个轨迹特征、前 10 个位置特征和截距模型，使用同一延迟入组区间删失 log-normal AFT、同一 5×5 cell-wise 嵌套 OOF。它不是 pooled、LODO、内部留出、外部验证或当前 model-ready 结果；当前科学指针仍为 A44R2。

## 输入流量与结果

| 来源 | 前缀总数 | 完整前缀 | outcome-free 不完整排除 | 拟合行 | 区间事件 | 右删失 | 轨迹 NLL | 前10 NLL | 截距 NLL | 轨迹−前10 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MATR_A123_FASTCHARGE | 135 | 134 | 1 | 134 | 83 | 51 | 4.251335601 | 4.370918160 | 4.892252671 | -0.1195825587 |
| UCONN_ISU_ILCC_AGING | 251 | 247 | 4 | 189 | 174 | 15 | 2.246491048 | 2.274555980 | 3.068004319 | -0.0280649316 |
| MICHIGAN_BATTERY_LAB_NMC | 40 | 40 | 0 | 40 | 40 | 0 | 5.679038214 | 5.720774715 | 5.591189054 | -0.0417365008 |

The fraction of paired cells whose trajectory log probability exceeds the early10 log probability is 0.6567, 0.6349 and 0.5750 respectively. This is descriptive, uncorrected and source-within only; it is not an algorithm-level significance claim.

轨迹相对前 10 点特征的配对 OOF NLL 在三个来源内均为负，说明“完整前 1–100 轨迹可能包含额外信息”值得进入下一次预结果锁定实验。与此同时，Michigan 的轨迹相对截距 ΔNLL 为 +0.087849，不能将该信号概括为所有来源都优于简单基线。不同来源的绝对 NLL 不排名，因为检查密度、延迟入组和测量构造不同。

## 排除边界

MATR 1 个、ISU 4 个前缀记录少于 100 个位置；它们被记录为 outcome-free `prefix_incomplete_before_landmark`，未被静默改写成事件或删失。A59R3 的拟合流量只使用完整前缀且保留端点身份守恒。

## 当前科学结论边界

本次结果不增加来源家族、可比来源、model-ready 来源或 interval holdout，不改变当前指针，也未训练当前 V2、未打开 Tongji。下一步若要升级为 Q1 证据，必须在结果前锁定完整特征矩阵、分组嵌套 CV、强基线、公平指标与独立未见来源；A59R3 只能作为该锁定设计的信号来源和补充诊断。

规范机器索引：[A59R3_RESULT_INDEX_20260827.json](A59R3_RESULT_INDEX_20260827.json)。
