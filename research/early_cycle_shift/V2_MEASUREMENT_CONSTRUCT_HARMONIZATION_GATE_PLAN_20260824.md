# LifeTwin V2｜开发来源测量构念协调门（规划稿）

日期：2026-08-24 23:16 CST  
属性：结果前设计规划；不是有效协议、来源通过、训练授权或性能证据  
当前事实：A34 仍在运行；校正后 model-ready development family = 0；holdout family = 0

## 1. 为什么“样本数够”仍不能直接训练

四个来源即使都能构造 25 个以上风险样本和事件，也不代表它们在测同一个东西。Michigan
使用 BatteryLife 处理后的逐圈标准化放电容量，MATR 使用 BEEP summary 的逐圈放电容量，
ISU 使用稀疏 C/5 RPT 容量，Stanford 是经过第三方处理筛选的逐圈容量。参考容量、坐标、
巡检频率、化学体系和工况也不同。

因此，来源门必须分成三层：

1. **support-qualified**：端点可计算且样本数达到冻结下限；
2. **measurement-construct documented/comparable**：明确测量对象和观测过程，能够在同一
   observation-defined estimand 下比较，或已建立来源特异的观测模型；
3. **model-ready**：完成 p100 风险集重认证、延迟入组修正、无后缀泄漏前缀和全部机器守恒。

任何一层都不能由上一层自动推导。尤其 `support pass != comparability != model performance`。

## 2. 每个来源必须冻结并报告的字段

| 维度 | 最低字段 | 未满足时的动作 |
|---|---|---|
| 身份与来源 | physical-cell 键、source family、campaign/lab、同一电芯去重 | 不进入模型 |
| 容量测量 | routine/RPT/processed、测试电流、温度、DoD、单位、生成放电段 | 降为 measurement-specific 描述 |
| 坐标 | 原始 cycle/EFC/processed position、是否含 `already_spent_cycles`、是否可比 | 禁止简写为 physical cycle 100 |
| 参考容量 | 额定值或 positions 1–10、完整性、来源依据 | 不得结果后更换参考 |
| p100 风险状态 | exact、two-sided、ambiguous、pre-p100 crossing | ambiguous 不作普通 at-risk |
| 延迟入组 | `entry_absolute`、`entry_remaining`、左右确认锚、`entry_mode` | 不得丢弃 `S(E)` 条件项 |
| 端点 | observation-defined `(L,R]` 或右删失、79/80/81、persistence | 不称潜在 physical L80 |
| 巡检过程 | planned/realized schedule、缺访/提前终止、检查间隔 | 无法支持时作 schedule-specific 结论 |
| 前缀防火墙 | 资格与特征只用 p100 及以前；后缀攻击哈希不变 | fail closed |
| 工况与化学 | chemistry、temperature、rate、DoD、throughput、protocol | 作为来源混杂显式报告 |

## 3. 统一估计对象与延迟入组

主估计对象只能写成：在各来源冻结的观测规则下，已经在 p100（或稀疏来源的确认入组点
`E`）被观测为仍高于阈值的电芯，其 observation-defined 容量阈值穿越区间的条件预测。
这不是潜在单调物理 L80，也不是任意新电池总体的无条件寿命。

对于 dense exact-p100，剩余时间坐标的 `E=0`。对于 sparse two-sided confirmation，若
右锚在 `E>0`，事件与右删失分别贡献：

```text
log[S(L)-S(R)] - log S(E)
log S(C)       - log S(E)
```

并要求 `0 <= E <= L < R` 或 `0 <= E <= C`。风险集校正（排除 p100 前 crossing）与延迟
入组（p100 后才确认 survived to E）必须分别计数和命名。

## 4. 巡检过程可忽略性与攻击测试

区间似然隐含巡检时点相对潜在 crossing 可忽略。每源应先报告：

- 预定与实际检查坐标；
- 缺失检查、提前终止和故障的原因；
- 下一次检查时点与既往容量、工况、异常标志的关联；
- interval width 的 median/q90/max，但不能只看宽度。

结果前固定三项敏感性：

1. 将密集来源按共同稀疏日程下采样；
2. 在合成相同潜在寿命下只改变首个 post-p100 检查 `E` 和检查间隔；
3. leave-one-measurement-class。

若候选相对比较器的 family-level NLL 方向翻转、出现 `delta NLL > 0.05` 的新增有害来源，
或风险—覆盖净收益只在更宽区间来源出现，则不得作一般跨来源改进主张。

## 5. 计划中的来源角色（不代表通过）

| 来源 | 当前测量/坐标 | 风险状态方式 | 本规划允许的当前角色 |
|---|---|---|---|
| Michigan | BatteryLife v11 processed standardized capacity / processed coordinate | exact p100 | 待重认证的 development |
| MATR | BEEP per-recorded-cycle discharge capacity / chronological summary position | exact p100 | 待原始开发数据重读与重认证 |
| ISU-ILCC | sparse C/5 RPT capacity / mapped cycling coordinate | exact or two-sided | 待 delayed-entry 与 schedule 审计 |
| Stanford-181 | processed selected cohort / sequence position | exact p100 | A34 终态前科学门未评价；可比增量固定为 0 |
| SDU | protocol-conditioned routine capacity | mixed operational | support-only，当前 analysis contribution = 0 |

上述所有来源仍各自只算一个 family；同一来源内 protocol、seed 或电芯不能冒充独立来源。

## 6. 机械判定规则

一个来源只有同时满足下列条件才可由后续前向协议把 `model_ready_increment` 设为 1：

1. ITT 流量、四端点变体与风险守恒全部通过；
2. 前缀资格及特征对全部 post-p100 结构/数值/结局扰动不变；
3. exact entry 或 delayed entry 字段完整，训练和评分都使用同一条件似然；
4. 测量、坐标、参考、化学与工况表完整；
5. 巡检机制假设和预声明敏感性可执行；
6. 未使用 imported lifetime、第三方 train/val/test split 或后缀结局代理；
7. 独立 validator 返回通过。

该规划不改变当前来源计数，不授权训练、预测承诺或留出评分。后续真实判定必须由新的
有效协议、不可重试运行和原子 payload manifest 产生。
