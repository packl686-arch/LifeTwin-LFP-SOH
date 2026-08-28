# SDU A8 关闭后测量构念审计规则

冻结时间：2026-08-24 02:54:45 CST。A8 的 66/66/0 与 43/66 恢复已经看到，因此本审计是
**post-result descriptive audit**，不能回写、重算或替代 A8。

审计读取哈希锁定的 A8 86 行开发端点和同一 SDU primary-use archive，仅选择
`Cycle_Index`、`Step_Index`、`Current(A)`、`Discharge_Capacity(Ah)`、`Battery_ID`、
`Protocol_ID`。输出限制为 16 个 protocol 的聚合行与全局汇总，不导出逐电芯或逐循环记录。

每个 Cycle_Index 保留原始行序。A8 分类键仍是所有负电流行的算术均值；对照分类键定义为：
先找到最后一个达到该循环最大有限放电容量的原始行，再在该行所属 `Step_Index` 内计算负电流
均值。若该 Step 没有负电流则记为 unresolved。RPT 带仍固定为 -0.51 至 -0.45 A。
“混合负电流循环”机械定义为负电流范围大于 0.10 A 且按 0.01 A 舍入后至少两个平台。

逐 protocol 报告成员、routine/RPT 循环、容量关联分类、混合循环、参考/p100 容量摘要，以及
四端点的 at-risk/event/right-censor/recovery/state 流量；所有 protocol 总和必须守恒回 86 和
A8 全局结果。小 strata 只作描述，不把 16 个 protocol 当成 16 个独立来源或做 16 次独立检验。

本审计只决定 measurement-comparability 是否需要前向新版本；来源计数增量为 0，训练与留出
评分保持 No-Go。
