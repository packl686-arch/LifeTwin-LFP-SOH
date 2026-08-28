# LifeTwin 研究交付索引 V24（2026-08-27）

这是当前交付索引；V23 及更早版本均为历史快照，不覆盖、不改写。V24 只修正
发布清单中的 D:\\LFPData 边界措辞：历史 V1 的 FastCharge/MATR 与 ISU raw
确实进入过 MATR+ISU complete-case 训练/LODO；当前 V2 仍未晋升任何 D 盘来源。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| 当前审计稿 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md | 已区分历史 V1 D 盘训练与当前 V2；非 Q1 efficacy paper |
| D 盘边界与路线图 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R2_20260827.md/.json、D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.md/.json | 历史已用、当前诊断、候选/留出/排除分层 |
| 当前发布归档 | reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json | R23 manifest + R16 deterministic ZIP；candidate_not_published；clean-clone replay=not_run |

当前 V2 的 `comparable=0/model-ready=0/interval holdout=0` 不因历史 V1 使用勘误、
D 盘路线图或诊断结果而改变。Tongji 继续作为真正未见内部留出，不进入训练；
任何新候选都必须先完成 source-specific 资格、发布和模型锁。
