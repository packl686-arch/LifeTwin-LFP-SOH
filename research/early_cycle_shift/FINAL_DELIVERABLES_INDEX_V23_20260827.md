# LifeTwin 研究交付索引 V23（2026-08-27）

这是当前交付入口；V22 及更早版本均为历史快照，不覆盖、不改写。V23 将当前
审计稿中的 D:\\LFPData 历史 V1 使用勘误纳入 R22/R15 本地归档。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| 当前审计稿 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md | 已在正文区分历史 V1 D 盘训练与当前 V2；非 Q1 efficacy paper |
| D 盘稿件勘误 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_D_LFPDATA_ERRATUM_R1_20260827.md | 追加式同步说明 |
| 当前发布归档 | reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json | R22 manifest + R15 deterministic ZIP；本地 closure=closed；clean-clone replay=not_run |
| D 盘当前边界 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R2_20260827.md/.json | 历史 V1 使用、当前诊断和未来角色分层 |
| D 盘数值路线图 | reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.md/.json | SNL→Oxford→CALCE 资格队列；不一次性训练 |

当前 V2 的 `comparable=0/model-ready=0/interval holdout=0` 不因稿件修订或路线图而改变。
Tongji 继续作为真正未见内部留出，不进入训练；新候选必须经过资格、发布和模型锁。
