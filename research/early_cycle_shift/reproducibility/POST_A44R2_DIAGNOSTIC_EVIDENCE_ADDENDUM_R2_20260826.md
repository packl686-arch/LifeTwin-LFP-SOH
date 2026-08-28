# A44R2 后诊断附录 R2

本附录只追加解释层，不替换唯一 current state。当前权威状态仍为 A44R2：
current comparable=0、model-ready=0、interval holdout=0，训练、LODO、Tongji
个体真值访问仍为 No-Go。

## A47R13 数值审计

A47R13 是 A47R7–A47R12 工程失败链之后的 post-result、development-only、
source-within-family 诊断。原始输出已完成，但独立只读审计发现
MATR/lognormal 共 6 个 inner-fold 的 model penalty 内层 NLL 为 JSON null，
而其父 source×model 仍为 complete。这些 null 没有 failure stage、metric path 或
nonfinite reason。因此 A47R13 的 NLL 不作为干净性能证据；原始结果和失败链
保持不可变，科学增量仍为 0。

机器证据为
research/early_cycle_shift/reproducibility/A47R13_NUMERIC_RESULT_AUDIT_20260826.json，
规范勘误入口为
research/early_cycle_shift/reproducibility/A47R13_RESULT_BOUNDARY_ERRATUM_20260826.json，
其 aggregate SHA-256 为
6cb2b16f0c350f33b13ca29096a54ae9ddb4a72fec54e12b52824213112604af。

## D:\LFPData 使用边界

D:\LFPData 已实际用于 NASA ordinary-ageing 坐标/持久性诊断和 Stanford
processed-181 capacity-only 敏感性。两者都没有进入当前训练、LODO 或 Tongji
评分，也没有增加 comparable、model-ready 或 holdout 计数。NASA random-walk
与 ordinary-ageing 仍是一个 prior-exposed NASA_AMES_18650 family。

## 解释边界

本附录不是模型结果、来源确认、外部验证或 Q1 通过证明。后续若重新运行，必须
在每个 inner candidate、outer fold、model/baseline aggregate 和 delta 生成处
检查有限性；非有限值只能形成带具体路径与原因的 source×model NA，不得在最终
序列化阶段静默为 null。
