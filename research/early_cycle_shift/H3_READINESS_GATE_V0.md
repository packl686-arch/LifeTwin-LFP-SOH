# H3 few-shot 就绪门 V0

结论：**Blocked。当前没有可合法执行 H3 的 role-locked 目标。**

MATR 与 ISU 已锁为 development families；Tongji 已锁为过程封存同路径留出，不能再拿
一部分做 adaptation 或 calibration。当前 few-shot target 数为 0，因此样本量网格、物理
分区和区间宽度容忍上限都不能假装已经冻结。

未来只有在一个新目标完成权利、身份、双地标前缀、L80/删失和 prior-exposure 审计，且
在逐电芯标签释放前锁定独立角色后，才可依据其无个体标签聚合计数冻结样本量。若预测器
需要适配，adaptation / conformal calibration / final test 三组必须按物理电芯隔离；
不适配也至少要隔离 calibration / final test。最终测试每个主地标仍须至少 25 个观察事件。

H3 只有在覆盖误差改善且区间宽度没有超过一个**事先冻结**的容忍代价时才可能成立；
当前该容忍值也因没有目标而未定义。因此本门不授权 H3，也不会把零样本 LODO 或 Tongji
过程封存结果改称 few-shot 证据。
