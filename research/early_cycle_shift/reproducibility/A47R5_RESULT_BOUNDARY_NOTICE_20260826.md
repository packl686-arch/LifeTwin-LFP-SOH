# A47R5 边界说明

A47R5 是 A47R4 之后的追加式前向修订，仍为非当前、未授权候选，不覆盖 A47R2、A47R3 或 A47R4。

它新增的科学方法合同是：

- 不再复用 A46 complete-case loader；前十位置的部分缺失先转为空值派生特征，再进入 fold-local 插补；
- `feature_0` 使用 position 10，`feature_1` 要求 position 1/10，`feature_2` 至少两个有效点，`feature_3` 允许部分有效点，`feature_4` 为有效点计数；
- inner tuning 按全部 validation log-probability 的总和除以总行数，不能把不等大小 fold 等权平均；
- 每个 source×distribution 独立记录 `estimand_NA` 和 `failure_reason`；有失败时写 `PARTIAL.json` 而不是伪造全局 COMPLETE；
- 运行前验证外部 protocol/runner/test/environment/input 收据，且 execution remains false。

A47R5 尚未读取三来源 JSONL，未训练、未预测、未评分，不增加 comparable、model-ready 或 holdout 计数。
