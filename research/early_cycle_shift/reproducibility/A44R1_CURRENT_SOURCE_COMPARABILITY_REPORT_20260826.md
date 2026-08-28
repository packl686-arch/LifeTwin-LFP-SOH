# A44R1 current source-comparability report

这是 A44R1 的当前入口；原始 `q1_v2_outputs/a44r1a1/comparability_report.md` 保留为不可变机器输出。

## 当前语义

- 历史分析可比候选：3（MATR、ISU、Michigan；仅保留历史血缘）。
- 当前 analysis-eligible comparable：0。
- 校正后 model-ready：0；区间内部留出：0。
- A44R1 的 0 增量不是“当前可比仍为 3”，而是将当前可比集合从历史候选语义收紧为 0。

## 审计流量

| source family | at risk | interval events | right-censored | 当前解释 |
|---|---:|---:|---:|---|
| MATR | 134 | 83 | 51 | measurement/coordinate 与巡检过程尚不可与其他来源交换 |
| ISU | 189 | 174 | 15 | 稀疏 RPT、延迟入组与巡检机制仍 source-specific |
| Michigan | 40 | 40 | 0 | dense processed coordinate；测量类未由原始支持产物声明 |

三者 planned inspection schedule 未建立，CAR/非信息性巡检未证明，共同日程敏感性均未执行。因此当前不得进行 pooled model、LODO、留出评分或模型训练。

本文件是 current wrapper，不是新的模型结果；原始 A44 初版已由 A44R1 取代，A44R1 的支持流量也不构成性能证据。
