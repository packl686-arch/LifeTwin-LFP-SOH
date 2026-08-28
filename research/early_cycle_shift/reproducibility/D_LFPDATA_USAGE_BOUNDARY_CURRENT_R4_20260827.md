# D:\LFPData current usage boundary R4（2026-08-27）

- 历史 V1 已使用 D 盘对应的 MATR/FastCharge 与 ISU raw 进行 complete-case 训练/LODO；这不是当前 V2 训练。
- Farasis A56R6 已真正读取 `rpt_data.zip` 的标准化容量值并完成 source-specific grouped-RPT 资格：`123 total → 117 at risk → 58 events + 59 right-censored`。
- Farasis 当前只通过数量支持门。它尚无物理 cycle/EFC 映射，也未建立 planned-vs-realized RPT schedule 与跨来源 measurement comparability，故仍未进入当前 V2 模型。
- SNL（28/7/21）和 HUST（77/0/77）是既有冻结支持失败，不是待重跑候选。
- `_lifetwin_custody`、根 MATLAB 同源表示和 wrappers 不增加 source family；Tongji 永远不转训练。
- 当前正式科学状态仍为 A44R2：comparable=0、model-ready=0、interval holdout=0、JCR Q1 未达到。

当前接入顺序与全部对象角色见 `D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V2_20260827.{json,md}`；A56–A56R6 解释入口见 `FARASIS_A56_A56R6_RESULT_INDEX_20260827.{json,md}`。
