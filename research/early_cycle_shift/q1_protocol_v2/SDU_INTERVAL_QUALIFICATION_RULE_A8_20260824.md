# SDU A8 区间资格规则

该来源规则实现 V2.1/A8。它只允许
`SDU_INTERVAL_QUALIFICATION_V2_1_A8_A3` 在完整 86-cell primary-use archive 上自然运行一次。

- A1 身份失败和 A6 全局 `Test_Time(s)` 合同失败保持原样，不重试、不覆盖。
- 身份使用哈希锁定的 outcome-free `Battery_ID`/`Protocol_ID` 交叉表。
- 原始 CSV 行顺序不变；正整数 `Cycle_Index` 必须不下降。
- `Test_Time(s)` 回退只计数，并必须重现结构审计的 29 个成员、59 个边界；它不参与排序、
  切段、端点坐标或记录修复。
- 同循环多行容量取最大有限非负值，负电流取算术均值，跨块合并。
- p100 需要精确 routine `Cycle_Index=100`，主端点和三项敏感性、25/25 门均保持冻结。
- 16 个 protocol 永远只计作一个 SDU development family。
- 通过只表示支持数量充分，不表示模型有效、端点稳健或确认成功。

训练、预测承诺和留出评分仍不授权。
