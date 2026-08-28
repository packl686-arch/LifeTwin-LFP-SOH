# LifeTwin 研究交付索引 V30（2026-08-27）

这是当前交付索引；V29 及更早版本均为历史快照，不覆盖、不改写。V30 绑定
R29/R22，并要求发布归档中的 D 盘边界、根 MATLAB 血缘勘误、文稿勘误与回归测试
从同一当前 manifest 解析。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| D 盘边界/路线图 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R3_20260827.md/.json、D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.md/.json | 历史已用、当前诊断、候选/留出/排除分层；根 MATLAB 五文件归入 MATR 同家族 |
| 根 MATLAB 血缘勘误 | reproducibility/D_LFPDATA_LINEAGE_ERRATUM_R1_20260827.md/.json | A53R2 仅头信息；payload 未读；MATR_A123_FASTCHARGE；所有科学增量为 0 |
| 当前稿件边界勘误 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_D_LFPDATA_LINEAGE_ERRATUM_R2_20260827.md | 历史 V1 使用与当前 V2 未使用明确分层 |
| 当前发布归档 | reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json | R29 manifest + R22 deterministic ZIP；candidate_not_published；clean-clone replay=not_run |

当前科学增量仍为 0。D 盘没有“40 GB 一次性训练”路径：历史 MATR/ISU 使用与新增对象
按 family、化学、表示、许可和测量构造分层。任何真正新候选必须先完成身份、测量、坐标、
巡检、区间删失及无泄漏资格门，再发布并锁定模型；Tongji 永不进入训练。
