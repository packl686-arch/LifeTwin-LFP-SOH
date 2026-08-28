# LifeTwin 工作树恢复检查点 R3（只读快照）

生成时间：2026-08-26 01:49:07（Asia/Shanghai）。

机器清单：`WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_R3_20260826.json`。

本检查点同时记录工作树、当前协议/状态指针、A35R1 三来源终态、当前证据地图和 `D:/LFPData` 外部目录的元数据边界。它不复制、删除或公开原始电池数据；外部数据只记录路径、文件统计和哈希/许可边界（若已有冻结记录）。

当前科学边界：MATR A2、Michigan、ISU A2R1 均只完成支持门计算；校正后 model-ready development families=0，interval holdout=0，V2 模型/强基线/LODO 结果不存在。V1 complete-case/H1-H2 仍为 historical/superseded。`D:/LFPData` 盘点和 Farasis 选择也都是 outcome-free 治理产物，不是科学结果。

复现者应从当前指针和本 R3 JSON 恢复；不要把旧 R0/R1/R2 快照或工作树未跟踪总量当作当前科学状态，也不要删除历史/临时目录来“清理”证据。
