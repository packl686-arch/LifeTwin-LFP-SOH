# SDU A4 一次性资格尝试关闭记录

关闭时间：2026-08-24 00:12:18（Asia/Shanghai）  
运行：`SDU_PRIMARY_INTERVAL_QUALIFICATION_V2_1_A4_A1`

## 结论

- 执行状态：`failed`
- 科学门禁状态：`not_evaluable_due_execution_failure`
- 对合格来源家族计数的贡献：0
- 是否允许同一运行标识重试：否
- 是否授权训练：否

这不是模型失败，也不是“SDU 的事件数不足”。程序在第一个成员完成端点聚合前，就因冻结的数据身份合同不满足而停止，因此没有可解释的 `at-risk`、区间事件或右删失计数。

## 失败证据

冻结实现要求 CSV 内的 `Battery_ID` 等于文件名导出的电芯编号。首个成员 `1.csv` 的首行只读身份诊断显示：

- `Battery_ID = 9`
- `Protocol_ID = 2`
- 文件名导出的预期编号为 `1`

因此触发 `SDUIntervalQualificationError: Battery_ID does not match member`。失败文件 `failed_attempt.json` 的 SHA-256 为 `1d158aa7a8463adce9b67599250e60495efa8dcd6e320172bfc2f73e8ec566cf`。

## 证据边界

运行器在第一成员内读到允许的数值字段后，于身份断言处终止；没有生成任何个体 L80 端点或聚合支持计数。关闭诊断仅额外读取第一行的 `Battery_ID` 和 `Protocol_ID`，没有继续探查其他成员或结局。

按照预先冻结的失败动作，本次尝试永久保留、不得改规则后重跑；SDU 暂不进入 A4 来源队列，下一候选为 XJTU。训练与任何留出评分仍为 No-Go。
