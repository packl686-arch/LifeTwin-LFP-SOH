# Farasis A58/A58R1 结果索引（2026-08-27）

这是追加式探索性结果入口，不覆盖 A58 失败或 A58R1 的冻结输出。

- A58 在首次运行时因极端尾部的数值 log-difference 边界失败；该失败不是科学阴性结果。
- A58R1 在同一 123-workbook 输入上完成了一个 source-within grouped-RPT 诊断：`117 at risk → 58 interval events + 59 right-censored`。
- 五折 OOF 的 row-pooled NLL 为模型 `2.1335209132`、截距基线 `1.8751323030`，配对差 `+0.2583886102`；因此本次九特征 AFT 没有优于基线。该数值只在 Farasis 的 RPT-ordinal 观察对象内解释。
- A58R1 是结果后修订的探索性诊断，且原始 aggregate 内嵌了父协议 A58 的 protocol_id；该谱系不一致已记录，不能升级为预注册、LODO、外部验证或当前模型证据。
- 它没有建立 physical-cycle L80、EFC、跨来源测量可比性或 Tongji 访问；current support/comparable/model-ready/holdout 增量全部为 0，A44R2 仍是 current scientific state。

该结果的用途是帮助主线决定是否值得继续 Farasis source-specific 研发，而不是从多个版本中挑选漂亮结果。最终 Q1 论文仍应以新版本前向锁定的共同估计对象、强基线、来源级嵌套 OOF 和真正未见留出为主体；A58/A58R1 只能作为补充诊断。
