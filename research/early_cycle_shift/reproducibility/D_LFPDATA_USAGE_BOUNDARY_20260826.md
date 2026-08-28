# D:\LFPData 使用与证据边界（2026-08-26）

## 结论

`D:\LFPData` 已被纳入本项目的只读数据盘点、身份/结构审计和候选筛选；它不是被遗忘的数据源。但截至本记录，D 盘新增内容**没有产生可进入当前 V2 主模型的数值端点或独立验证结果**。当前唯一科学状态仍为：`current comparable=0`、`model-ready=0`、`interval holdout=0`。

“已使用”在本项目中分为三层：

1. **元数据/结构使用**：读取文件名、大小、哈希、目录结构、Parquet footer 或公开字段名，不读取容量/L80/个体结局；只能支持数据血缘和候选筛选。
2. **无泄漏资格诊断**：在冻结协议下读取必要的身份/坐标/测量结构，输出聚合或不含容量值的 QC；失败或通过支持门都不等于可比来源或模型性能。
3. **模型数值使用**：生成前缀特征、区间端点并参加训练/OOF/LODO/留出评分。目前 D:\LFPData 没有任何条目进入这一层。

## 已使用但未进入模型的 D 盘材料

| 材料/来源 | 已做工作 | 当前科学角色 | 是否进入训练/评分 |
|---|---|---|---|
| Farasis commercial archive | A37–A40 结构、语义、原始行序/稳定排序和坐标构造审计；当前 physical-cycle p100 路线排除 | 坐标/测量构念诊断；EFC/time 路线未激活 | 否 |
| NASA Ames archive | A41–A43R2R2R1 的来源选择、campaign crosswalk、observation-sequence 坐标和 persistence QC；随机负载与 ordinary-ageing 分开 | ordinary-ageing observation-sequence 诊断；化学体系未确认为 LFP，科学增量 0 | 否 |
| CALCE Excel files | A48 锁文件失败留痕；A48R1 仅做文件身份覆盖审计，36 个可用文件只对应 2 个物理文件键 | 数据身份覆盖不足，不构成独立 family | 否 |
| 其余 D 盘候选（HUST、SNL、FastCharge 等） | 与既有项目证据做 source-family crosswalk；已有失败/低事件门不被重置 | historical/known candidate；不重复计数 | 否 |

## 不应重复计数的对象

- D 盘原始归档、公开 processed wrapper、研究输出目录和镜像文件不能按路径数量当作多个 source family。
- NASA 随机负载和 ordinary-ageing 只算 `NASA_AMES_18650` 一个 family，且两种 campaign 分开保留。
- CALCE 的 36 个文件名不是 36 个物理电芯；A48R1 只识别到两个物理文件键。
- Farasis 的 123 个 Parquet 文件也没有因此成为 123 个可比电芯或新的 LFP family。

## 当前主分析的实际数值来源

MATR、ISU 和 Michigan 的 A35R1/A2/A2R1 区间端点来自项目冻结的 development-only 输出，不是把 D:\LFPData 的镜像文件直接混入训练。A44R1/A44R2 已证明三者的测量构念、坐标和巡检过程不可直接交换，所以这些支持门结果也未提升为当前 model-ready 来源。

## 可复核入口

- 只读盘点：[D_LFPDATA_OUTCOME_FREE_INVENTORY_V0_20260826.json](D_LFPDATA_OUTCOME_FREE_INVENTORY_V0_20260826.json)
- 候选台账：[D_LFPDATA_SOURCE_CANDIDATE_LEDGER_V0_20260826.json](D_LFPDATA_SOURCE_CANDIDATE_LEDGER_V0_20260826.json)
- CALCE 结果索引：[CALCE_A48_RESULT_INDEX_20260826.json](CALCE_A48_RESULT_INDEX_20260826.json)
- 来源可比性审计：[A49_OBSERVATION_PROCESS_RESULT_INDEX_20260826.json](A49_OBSERVATION_PROCESS_RESULT_INDEX_20260826.json)

本记录是证据边界说明，不是新的科学结果，也不授权访问 Tongji 个体真值。
