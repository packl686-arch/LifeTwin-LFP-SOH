# Farasis A56–A56R6 规范结果索引（2026-08-27）

这是追加式解释入口，不覆盖任一冻结运行。

- A56、A56R2、A56R4 是实现/表示假设失败，均不是“数据无效”或科学阴性结果。
- A56R1、A56R3、A56R5 分别完成表头、长行布局和 RPT 序号审计，不读取或不解释容量结局。
- A56R6 是当前唯一可引用的数值资格结果：`123 total → 6 已在第 5 个唯一 RPT 前/时穿越 → 117 at risk → 58 interval events + 59 right-censored`。
- 79%/80%/81% 阈值事件数为 `55/58/63`；两次低值确认敏感性为 `48`；组内均值 reducer 为 `55`。
- 该结果只证明 source-specific grouped-RPT 终点具有足够数量支持。它不是 p100、物理 cycle 100、EFC、LODO、模型性能或外部验证。
- 当前 physical-cycle/EFC 映射、planned-vs-realized RPT schedule 和跨来源 measurement comparability 仍未建立，因此 current comparable、model-ready、holdout 增量均为 0，Tongji 未访问，A44R2 仍是科学 current state。

机器入口为 `FARASIS_A56_A56R6_RESULT_INDEX_20260827.json`；A56R6 聚合为
`q1_v2_outputs/farasis_a56r6_grouped_rpt_qualification_a1/aggregate_grouped_rpt_qualification.json`。
