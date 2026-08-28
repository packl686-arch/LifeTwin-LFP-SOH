# 协议修订 V7：第 13 周 campaign 队列索引机械修复

A2 在指标计算前发现校验器的 MultiIndex 第三层定义错误：建立索引时用了
`physical_cell_id`，查询时却使用 `prefix_p`。修订只把 campaign 大小分组键改为
`source_family_id + campaign_id + prefix_p`，使其真正检查每个冻结扰动单元是否保留同一
批物理电芯。

该修复不改变任何预测、模型、特征、队列、场景、seed、风险分数、阈值、决策或指标。
修复时尚无稳健性指标和正式报告，Tongji 也未打开。修复和回归测试必须进入新的执行锁，
随后只允许对 A1 冻结的同一个预测 SHA-256 续接评分。

