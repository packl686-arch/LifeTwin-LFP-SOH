# LifeTwin 研究交付索引 V32（2026-08-27）

这是当前交付索引；V31 及更早版本均为历史快照，不覆盖、不改写。V32 绑定
R31/R24，并要求当前候选指针的 manifest 哈希与真实文件一致；归档 ZIP 哈希由
manifest 单独记录。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| D 盘边界/路线图 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R3_20260827.md/.json、D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.md/.json | 历史已用、当前诊断、候选/留出/排除分层；根 MATLAB 五文件归入 MATR 同家族 |
| 根 MATLAB 血缘勘误 | reproducibility/D_LFPDATA_LINEAGE_ERRATUM_R1_20260827.md/.json | A53R2 仅头信息；payload 未读；所有科学增量为 0 |
| 当前稿件 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md + D 盘勘误 R2 | 历史 V1 使用与当前 V2 未使用分层；根 MATLAB 去重口径已同步 |
| 当前发布归档 | reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json | R31 manifest + R24 deterministic ZIP；candidate_not_published；clean-clone replay=not_run |

当前科学增量仍为 0。D 盘数据按 source family、化学、表示、许可、坐标和删失构造分层；
不存在把约 40 GB 一次性投入训练的科学路径。下一候选必须先通过资格门，再发布、锁模和训练；
Tongji 永不进入训练。
