# HUST Mendeley v2 官方原始快照资格结果 V0

日期：2026-08-23  
结论：**冻结计数门失败；HUST 不计入合格 LODO 来源，训练继续 No-Go。**

## 聚合结果

| 地标 | 物理电芯 | 前缀完整 | 地标在险 | 地标后观测 L80 | 右删失 | 资格 |
|---:|---:|---:|---:|---:|---:|---|
| p=50 | 77 | 77 | 77 | 0 | 77 | Fail |
| p=100 | 77 | 77 | 77 | 0 | 77 | Fail |

p50/p100 共同观测 L80 为 0。两行都满足计数守恒，独立聚合验证器返回
`blocked_as_designed`、`issues=[]`。失败原因不是缺少前缀，而是所有 77 个电芯在冻结的
无外推定义下都没有实际观测到 L80。

结果与先前 Zenodo 处理快照一致。官方原始快照与处理快照是同一 77-cell HUST 活动的
两种表示，不能计成两个独立来源；两者都失败后，当前不再把“换 HUST 原始快照”计为
条件合格路径。HUST 只保留为未来经授权的无标签/删失开发来源。

不得为通过门槛而降低 25 例门、改变 80% 阈值、插值/外推，或读取作者 `rul`、导入
BatteryLife 的外推寿命标签。原始对象已经物化过 `rul` 字段，因此也不具备过程封存
确认资格。

## 机器证据

- 聚合汇总：[`HUST_MENDELEY_ORIGINAL_QUALIFICATION_SUMMARY_V0.csv`](HUST_MENDELEY_ORIGINAL_QUALIFICATION_SUMMARY_V0.csv)，
  SHA-256 `85e4281f3cd1955ffd032d301d7b9747282c742a9171429573be8a3b9764faec`；
- 前缀/资格审计：[`HUST_MENDELEY_ORIGINAL_PREFIX_RELEASE_AUDIT_V0.json`](HUST_MENDELEY_ORIGINAL_PREFIX_RELEASE_AUDIT_V0.json)，
  SHA-256 `c78b928d36793c1f341fcfb4b0ac364fafe6431b3953f73ae7c68fd7c862e30f`；
- 独立汇总验证：[`HUST_MENDELEY_ORIGINAL_QUALIFICATION_VALIDATION_V0.json`](HUST_MENDELEY_ORIGINAL_QUALIFICATION_VALIDATION_V0.json)，
  SHA-256 `14c4d0f98abf530bbc6e9180b912490b7ad426cd0393f9022f2d5ffd10134afb`。

两个 outcome-free 前缀包保存在 Git 外的隔离临时目录；p50 为 3,850 行，p100 为
7,700 行。两包均通过精确网格回读，未导出逐电芯结局。当前项目状态仍是：

```text
fully_qualified_original_campaigns = 1
conditional_lfp_source_families = 1
locked_confirmation_ready = 0
training_authorized = false
```
