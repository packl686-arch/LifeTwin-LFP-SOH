# Tongji 过程封存前缀包 V0 首次尝试

结论：**fail closed；未创建包或封存映射，训练与评分仍 No-Go。**

V0 计划要求源 CSV 的正循环号在停止哨兵前单调不降，以便在第一次看见 `cycle>p` 时立即
停止。真实 p50 运行先完成三个 ZIP 的完整 SHA-256 重验，前 14 个确定性成员通过；第 15
个成员触发顺序断言，执行器只输出序号而未输出身份。随后用未修改的冻结读取器仅对该序号
做受限诊断，确认原因为：

```text
positive raw cycles are not nondecreasing before the direct cap
```

本次没有启动 p100，没有创建 package、custody、audit 或 validation 文件；随机 opaque
key 只在内存中产生且未保存。没有导出原始身份、逐电芯前缀、L80、随访或结果，也没有
训练或预测。

同一 package ID 不重试。下一步只能先冻结 V1 角色锁和新的结果无关读取规则：对每个
row-order-unsorted CSV 扫描完整字节流以取得控制列 `cycle number`，但只在
`cycle<=p` 时解析 `Q discharge`；p 后容量和其他字段仍不得数值化、聚合或导出。V1 仍需
p50/p100 两次独立源读取与完整 snapshot 重验。

机器记录：
[`TONGJI_PREFIX_PACKAGE_ATTEMPT_V0.json`](TONGJI_PREFIX_PACKAGE_ATTEMPT_V0.json)
