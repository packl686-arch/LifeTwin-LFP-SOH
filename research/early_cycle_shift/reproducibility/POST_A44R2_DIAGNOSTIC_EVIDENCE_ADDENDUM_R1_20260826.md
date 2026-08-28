# A44R2 之后诊断证据附录 R1（2026-08-26）

本 R1 是在原附录之后追加的解释层，不覆盖原文件。唯一 current state 仍是 A44R2；`current_analysis_eligible_comparable=0`、`model-ready=0`、`interval_holdout=0`。

## A47R13：来源内删失感知诊断

A47R13 是 A47R7–R12 失败链之后的 post-result forward-correction。三来源分别进行 cell-wise 5×5 OOF、fold-local imputation、delayed-entry interval-AFT；不做跨来源 NLL 排名、不做 LODO、外部验证、Tongji 访问或 source-gate 晋升。

| 来源 | 风险集 | 区间事件 | 右删失 | Lognormal ΔNLL | Weibull ΔNLL |
|---|---:|---:|---:|---:|---:|
| MATR | 134 | 83 | 51 | −0.4733 | −0.5461 |
| ISU | 189 | 174 | 15 | −0.7905 | −0.7564 |
| Michigan | 40 | 40 | 0 | +0.1732 | NA（内层 NLL 不可估） |

这些数字只表示同一来源内、同一 endpoint 构造和折分中的探索性配对差异；A49 的检查频率/区间宽度/延迟入组不可交换性仍然阻止跨源解释。R7–R12 的 FAILED 产物全部保留，R13 不能被改写为预注册或确认性结果。

## A50R2：D:\LFPData Stanford 处理口径敏感性

A50R2 完成了 processed-181 的 capacity-only 规则重算：181/181 风险、181 区间事件、0 右删失。它仍不是 physical cycle L80、可比 family 或外部验证；A50R1 严格多通道完整记录敏感性与 A50R2 capacity-only 结果并列保留，规范科学增量均为 0。D:\LFPData 的 Stanford 归档被实际用于该敏感性，但没有进入当前模型训练、LODO 或 Tongji 评分。

## 当前投稿边界

当前仍未达到 JCR Q1。A47R13 不能替代来源级分组泛化、共同估计对象/巡检过程可比性、强删失基线和真正未见留出。JES 仍比 Energy and AI 更现实；下一优先级应是把 A47R13 作为机制性负/局部诊断写入补充材料，而不是把它包装成算法优越性。
