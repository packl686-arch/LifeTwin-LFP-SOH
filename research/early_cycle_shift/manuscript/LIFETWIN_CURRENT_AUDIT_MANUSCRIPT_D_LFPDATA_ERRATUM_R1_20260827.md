# D:\\LFPData manuscript synchronization note R1 (2026-08-27)

本文件是对 `LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md` 的追加式勘误，
不改写原稿。正文、摘要、结论和数据可用性段落在引用 D 盘时应同时读取本勘误
与当前边界文件。

## 必须采用的历史/当前分层

不能再写“D 盘对象从未进入训练”。准确表述是：

1. `FastCharge`（`MATR_A123_FASTCHARGE`，27,946,112,408 bytes）和
   `ISU_ILCC_Figshare_v2_raw`（`UCONN_ISU_ILCC_AGING`，11,137,495,369 bytes）
   随已授权 development release 进入过历史 V1 的 MATR+ISU complete-case
   训练/LODO；历史 package manifest 分别给出 p100 分析行 134（83 event、51
   right-censored）和 243（203、40）。这些数字只属于 `V1_HISTORICAL_EXPLORATORY`，
   不能充当当前 V2 模型结果。
2. 当前 V2 仍没有 D 盘来源处于可训练状态。A44R2 current comparable=0、
   model-ready=0、interval holdout=0；没有当前 V2 LODO、外部验证或 Tongji
   individual-truth score。
3. A50R1/A50R2 Stanford、A43R2 NASA、A53 MATLAB header 筛查以及 Farasis/CALCE
   等均是受限、结构或结果后诊断。它们的字节、成员、变量头和观察索引不是
   独立 family、物理 cycle-100 L80 或模型特征。

## 方法与计划表述

D 盘约 40 GB 是混合对象，不是一个可直接丢进训练的 cohort：约 20.97 GB
`_lifetwin_custody` 为保管/重复归档，wrapper 与同一 family 的 raw/processed
镜像需去重，Tongji 永远是 process-sealed internal holdout。下一阶段按路线图
执行 `SNL → Oxford → CALCE` 的资格队列；每个来源先锁定 identity/license/
measurement/coordinate/reference/interval-censoring 协议和 `RUN_STARTED`，再读
容量/标签。只有通过测量可比与巡检过程门、形成新 release 和模型锁后，才允许
当前 V2 训练；失败候选只追加失败记录，不换阈值或角色救援。

当前稿件不得把“D 盘已使用”简写成“D 盘已用于当前训练”，也不得把路线图日期
写成已完成实验。完整对象表见：
`reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.{md,json}`；
当前边界见：
`reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R2_20260827.{md,json}`。
