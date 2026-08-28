# D:\LFPData current usage boundary R6（2026-08-27）

本文件追加 A57/A58R1 的结果边界，不覆盖 R5 或任何冻结结果。

- FastCharge/MATR 与 ISU raw 确实进入过历史 V1 complete-case 训练/LODO；这不是“D 盘从未训练”，也不是当前 V2 训练。
- 当前科学指针仍为 A44R2：comparable=0、model-ready=0、interval holdout=0；Tongji 真值未访问。
- Farasis A56R6 读取 grouped C/3 RPT，得到 `123 total → 117 at risk → 58 interval events + 59 right-censored`。A57 读取 raw Parquet 坐标元数据，发现 123/123 无 official cycle；A58R1 仅作第 5 个 grouped-RPT 后的 source-within AFT 探索，五折 OOF 模型 NLL `2.1335209132`，截距基线 `1.8751323030`，差值为 `+0.2583886102`，不能称模型成功或失败的普遍结论。
- A57/A58R1 均未建立 physical-cycle/EFC 与跨来源 measurement comparability，未进入 current V2 模型或来源计数。A58R1 的 protocol_id 嵌入谱系不一致已在结果索引中披露，公共入口只读 canonical index。
- 约 40GB 新对象不是一个可直接训练的独立数据集：custody/wrapper 去重，SNL/HUST 等失败保留，Stanford/NASA/CALCE 仅诊断，Tongji 永远是未见留出。下一次数值访问必须先写 RUN_STARTED、锁定输入/代码/环境与结果角色，再读取容量/标签。

完整路线见 `D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V4_20260827.{json,md}`；Farasis 结果见 `FARASIS_A56_A56R6_RESULT_INDEX_20260827.{json,md}`、`FARASIS_A57_RESULT_INDEX_20260827.{json,md}` 和 `FARASIS_A58_A58R1_RESULT_INDEX_20260827.{json,md}`。这些审计和探索性输出服务于最终效能论文的前置决策，不替代强基线、来源级 OOF 或真正未见验证。
