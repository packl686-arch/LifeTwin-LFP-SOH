# D:\LFPData current usage boundary R5（2026-08-27）

本文件是 R4 的追加式当前边界，不覆盖 R4 或任何历史运行。

- **历史 V1 已使用 D 盘数据：** FastCharge/MATR 与 ISU_ILCC_Figshare_v2_raw/ISU 确实进入过历史 V1 complete-case development/LODO。它们属于历史探索证据，不等于当前 V2 已训练。
- **当前 V2 状态：** A44R2 仍是科学 current state；current comparable=0、model-ready=0、interval holdout=0，尚无当前 V2 训练或 Tongji 真值访问。
- **Farasis：** A56R6 已读取 grouped C/3 RPT 并得到 `123 total → 117 at risk → 58 interval events + 59 right-censored`。A57 进一步读取原始 Parquet 的 outcome-free 坐标元数据：123/123 无 official cycle 字段，physical-cycle mapping、planned-vs-realized schedule 和 measurement comparability 均未建立，故不能进入共同 p100 路线或当前 V2 模型。
- **A57 的诊断含义：** `rpt_raw_order_reversal_cells=1`、`step_raw_order_reversal_cells=123`、4 个 schema variants（13/30/37/43）。这是原始坐标/采集过程审计，不是容量、L80、模型或外部验证结果；Farasis 仍可在新版本中预先冻结 EFC/time 或 observation-specific estimand，不能事后改名为 p100。
- **其他 D 盘对象：** SNL 和 HUST 的失败、NASA/CALCE/Stanford 的诊断或敏感性、根 MATLAB 同源表示、wrappers 与 `_lifetwin_custody` 均按 source-family/representation/role 去重；Tongji 永远不转训练。
- **接入原则：** 不把约 40GB 作为一个整体训练集。任何新来源都必须先完成身份/化学/许可、容量测量、坐标、L80 区间/右删失可构造性、巡检过程和泄漏防火墙，再生成 RUN_STARTED、source-specific release，最后才进入模型锁与训练。

完整逐对象路线见 `D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V3_20260827.{json,md}`；Farasis A56/A57 结果分别见 `FARASIS_A56_A56R6_RESULT_INDEX_20260827.{json,md}` 与 `FARASIS_A57_RESULT_INDEX_20260827.{json,md}`。本边界不提升任何科学证据等级。
