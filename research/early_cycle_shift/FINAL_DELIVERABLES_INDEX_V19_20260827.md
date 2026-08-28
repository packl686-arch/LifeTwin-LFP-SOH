# LifeTwin 研究交付索引 V19（2026-08-27）

这是当前交付入口；V18 及更早版本均为历史快照，不覆盖、不改写。V19 仅更新
发布闭环版本并保留同一科学边界：R18 manifest + R11 deterministic ZIP，
以及 D:\\LFPData 历史 V1 使用勘误和数值接入路线图。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| 当前审计稿 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md | 证据审计/边界稿，非 Q1 efficacy paper |
| 当前发布归档 | reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json | R18 manifest + R11 deterministic ZIP；本地 closure=closed；clean-clone replay=not_run |
| D 盘当前边界 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R2_20260827.md/.json | FastCharge/MATR 与 ISU raw 已进入历史 V1；当前 V2 无增量 |
| D 盘数值路线图 | reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.md/.json | SNL→Oxford→CALCE 资格队列；不一次性训练 |
| 当前候选协议 | q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A53R4_D_LFPDATA_MATLAB_HEADER_INVENTORY_20260827.json | metadata-only successor；未执行 |

当前 V2 的 `comparable=0/model-ready=0/interval holdout=0` 不因 D 盘路线图而改变。
Tongji 继续作为真正未见内部留出，不进入训练；所有新候选先资格、再发布、再模型锁、
最后才训练。失败版本和历史 V1 结果继续以 append-only 方式保留。
