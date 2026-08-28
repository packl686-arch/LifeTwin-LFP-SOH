# A44R2 之后诊断证据附录（2026-08-26）

## 当前地位

本附录汇总 A44R2 当前语义状态之后完成的诊断和工程收口。它不替代唯一 current state，不增加 `current_analysis_eligible_comparable=0`、`model-ready=0` 或 `interval_holdout=0`，也不授权训练、Tongji 个体真值访问或留出评分。

## A47R2：来源内区间 AFT 诊断

A47R2 只在 MATR、ISU、Michigan 各自来源内部做 cell-wise OOF 比较。它不是 LODO、跨来源排名、外部验证或模型就绪证据。结果已封存且明确为 post-result exploratory：

| 来源 | Lognormal 模型 NLL | 截距基线 NLL | Δ NLL（模型−基线） | Weibull Δ NLL |
|---|---:|---:|---:|---:|
| MATR | 4.357863 | 4.912436 | −0.554573 | −0.645154 |
| ISU | 2.284017 | 3.076386 | −0.792369 | −0.797447 |
| Michigan | 5.625950 | 5.528449 | +0.097501 | +0.094460 |

这些绝对 NLL 不可跨来源比较，因为 A49 证明检查频率、区间宽度和观测构念不等价。A47R2 还存在协议/实现收据时序缺陷，所以不能写成预注册或确认性结果。

## A48R1：D:\LFPData 的 CALCE 身份覆盖

A48 初次运行在读取 Excel payload 前因临时锁文件失败，失败原样保留。A48R1 只读取文件身份层：36 个可用文件、3 个临时锁文件被忽略，但文件名只对应 2 个物理键；没有打开容量值、L80 或个体结局，因此没有新 source family、支持、可比、model-ready 或 holdout 增量。

## A49：观测过程不可交换

A49 对当前三来源的结构化观察过程做了只读审计：MATR 与 Michigan 的端点区间宽度为 1；ISU 中位宽度 118、q90 357、最大 741，并有 181 个延迟入组电芯。三者均未建立 planned schedule、CAR/非信息性巡检假设或共同检查日程敏感性。因此任何跨源 NLL 平均或 LODO 排名都必须保持 No-Go。

## A47R4：下一候选只完成工程锁

A47R4 前向取代 A47R3，修复 fold-local median imputation、missing indicators、paired row-level OOF、明确三分位数起点与梯度/边界接受门，并绑定协议、实现、环境和输入哈希。它当前 `execution_authorized=false`，没有读取 JSONL、没有训练、没有预测或评分；7 项工程测试通过不等于科学证据。

## D:\LFPData 总边界

D 盘已经用于只读盘点、Farasis 坐标/测量构念诊断、NASA 身份/观测序列诊断和 CALCE 身份覆盖审计；这些对象均没有进入当前 V2 模型。详细清单见 [D_LFPDATA_USAGE_BOUNDARY_20260826.md](D_LFPDATA_USAGE_BOUNDARY_20260826.md)。

## 投稿判断

当前仍不满足 JCR Q1：没有校正后 model-ready 开发来源、没有有效内部留出、没有当前 V2 的正式 LODO/强基线/删失感知性能和外部评分。JES 仍是比 Energy and AI 更现实的目标；下一科学门应优先解决共同估计对象、巡检过程可比性、来源级分组和真正未见来源，而不是继续累积协议编号。
