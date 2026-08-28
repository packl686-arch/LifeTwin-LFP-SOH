# SNL 本地 LFP 开发资格结果 V1

执行日期：2026-08-23（中国标准时间）  
结论：**`blocked_as_designed`；不是合格 LODO fold；不授权训练或确认评分。**

## 1. 结果

| 地标 | 物理电芯 | 前缀完整 | 在险 | 地标后观察 L80 | 右删失 | 共同 p50/p100 观察事件 | 冻结门 |
|---|---:|---:|---:|---:|---:|---:|---|
| p50 | 30 | 28 | 28 | 7 | 21 | 7 | Fail |
| p100 | 30 | 28 | 28 | 7 | 21 | 7 | Fail |

两只电芯在两个地标均因“全电压窗口容量存在非正值”按 V1 的预冻结规则退出。资格门仍要求
每个地标至少 25 个在险、25 个地标后观察 L80，且共同事件至少 25。虽然在险数为 28，
观察事件和共同事件都只有 7，因此不能把 21 个右删失样本外推成寿命，也不能降低门槛。

这条结果把 SNL 原始本地表示关闭为“开发期删失主导、当前不可评分”路径；它与
BatteryLife/SNL 处理表示属于同一 `SNL_COMMERCIAL_18650` family，不能重复计数。此前
固定处理快照只有 18 个 LFP 命名条目，仍不能成为最低 25 例的确认包。

## 2. V0 与 V1 的关系

V0 在第一只 p50 `cycle_data` 的结构检查中因 `Cycle_Index` 非全程连续而永久
`failed_closed_pre_aggregate`；当时未到达容量阈值或 L80 计算，也没有导出逐电芯数值。
后续仅解析 `Cycle_Index` 的结构审计发现：30/30 对文件的唯一编号集合一致，30/30 有
前向缺号，14/30 的 cycle summary 有重复编号，只有 10/30 的有序序列完全一致。

V1 因此没有使用行号重编号，也没有采用 BatteryML 的缺号复制：原始循环号保持不变，
缺号不补，只有资格字段完全相同的重复行才合并，冲突时整只电芯退出。Q_ref、全窗口、
L80、p50/p100 和 25 例门槛均未改变。

## 3. 机器证据与保管边界

- 规范汇总：`SNL_LFP_LOCAL_QUALIFICATION_SUMMARY_V1R1.csv`，SHA-256
  `ec449b6e8d6bbe5746763974a4750f9a01632f8de2585b22d7cd9f98d0b5236e`；
- 聚合审计：`SNL_LFP_LOCAL_PREFIX_RELEASE_AUDIT_V1R1.json`，SHA-256
  `29fcc5e2f69f0ee0bc3021027579f3ebddb4ea0b21bd5279f0807edc5648c949`；
- 独立 schema/计数校验：`SNL_LFP_LOCAL_QUALIFICATION_VALIDATION_V1R1.json`，SHA-256
  `b65b2598cd38b830568405d7d1b4a20c0cb0f607e77acd7860d4b837cf579a4a`，
  状态 `blocked_as_designed`、`issues=[]`；
- p50/p100 分别形成 1,400/2,800 行完整直接前缀网格，回执均为 `complete_grid=true`；
  包位于系统临时目录，未写入 Git，也未导出任何逐电芯 L80、随访长度或结局列；
- 两次资格读取各自重新核验完整 60 文件快照；仅读取 30 个 `cycle_data` 的四个冻结字段，
  timeseries 的容量、电压、电流和时间均未读取；没有训练、调参或确认评分。

第一次 V1 实现输出 `SNL_LFP_LOCAL_QUALIFICATION_SUMMARY_V1.csv` 使用了嵌套排除原因，
不符合冻结聚合校验器要求的平面整数映射。它及对应审计文件原样保留为非规范实现记录；
V1R1 只修正机器输出 schema，使用同一冻结规则和同一原始快照重新独立执行，汇总计数
没有变化。后续引用只能使用 V1R1。

## 4. 项目影响

```text
fully_qualified_original_campaigns = 1
conditional_lfp_source_families = 1
locked_confirmation_ready = 0
training_authorized = false
```

SNL 不增加合格 campaign 或条件 family。下一条主路径仍是 UConn 64-cell 原始 snapshot
与过程封存资格；若无法取得精确字节，则按冻结顺序审计其他未经结局访问的独立来源，
不得用 SNL wrapper、插补或外推标签补数。
