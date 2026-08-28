# D:\\LFPData current usage boundary R3 (2026-08-27)

这是 R2 的追加式当前入口。R2、A53R2、历史训练 release 与所有失败/中间产物均保留。

- 历史 V1 中，`FastCharge`/MATR（27,946,112,408 bytes）和
  `ISU_ILCC_Figshare_v2_raw`（11,137,495,369 bytes）确实进入过授权的
  MATR+ISU complete-case 训练/LODO；这不等于当前 V2 已有训练。
- D 盘根目录五个 MATLAB 文件已由 lineage erratum 纠正为
  `MATR_A123_FASTCHARGE` 同家族表示，不新增 independent family。A53R2 只读取
  `whos -file` 头信息，未打开 payload 数值或标签。
- 当前 V2 指针仍为 A44R2：current comparable=0、model-ready=0、interval holdout=0，
  training/LODO/holdout scoring 均 No-Go。Tongji 仍为 process-sealed internal holdout，
  绝不转为训练。
- 新增约 40 GB 是混合对象，必须按 source family、化学体系、原始/processed 表示、权利
  和重复血缘去重；不能一次性整体投入训练。

完整对象路线见 `D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.{md,json}`，根 MATLAB
勘误见 `D_LFPDATA_LINEAGE_ERRATUM_R1_20260827.{md,json}`。下一次数值访问必须先追加协议、
绑定输入/代码/环境哈希并写 `RUN_STARTED`，再读取值；资格、发布和模型锁先于训练。
