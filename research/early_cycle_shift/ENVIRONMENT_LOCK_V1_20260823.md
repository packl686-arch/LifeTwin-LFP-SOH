# 第7–8周 V1 执行环境锁

机器记录：`ENVIRONMENT_LOCK_V1_20260823.json`

V1 固定使用当前 Windows 11 / CPython 3.12.13 / AMD64 的项目 `.venv`，主执行依赖以
`uv.lock`、逐包版本和关键代码文件 SHA-256 三重绑定。当前执行策略是 CPU-only，
Random Forest 固定 `n_jobs=1`，所有模型/分区 seed 只能来自实验设计锁。

该环境明确没有 PyTorch，与 `PROTOCOL_AMENDMENT_V1_20260823` 一致。因此验证通过只表示
“环境与 V1 可执行经典网格一致”，不表示训练获得授权。真实发布、训练、留出输入、
真值和评分仍分别由机器授权文件控制。

仓库在冻结时包含用户尚未提交的工作，所以记录 `working_tree_clean=false`，并对实际
参与发布、特征、模型、LODO、预测承诺和评分的文件逐一哈希；不能用 Git 基础提交号
替代这些工作树文件哈希。
