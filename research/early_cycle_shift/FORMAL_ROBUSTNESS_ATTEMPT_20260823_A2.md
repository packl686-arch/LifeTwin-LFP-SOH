# 第 13 周正式稳健性尝试 A2：队列索引校验失败

A2 从 A1 已冻结的 152,000 行预测开始，只读取开发结果文件并进入队列完整性校验。程序
在任何指标计算和报告写出之前失败关闭。

根因是校验器把 campaign 大小按
`source_family_id + campaign_id + physical_cell_id` 建立 MultiIndex，却用
`source_family_id + campaign_id + prefix_p` 查询。第三层因此收到数值 50/100，而不是物理
电芯 ID，触发 `KeyError`。

允许的唯一修复是把 campaign 大小的分组键改成
`source_family_id + campaign_id + prefix_p`，并增加能够覆盖全部冻结模型 seed、robustness
seed、场景和两个地标的回归测试。预测文件、模型、队列、扰动、阈值和结果指标均不得改变。

