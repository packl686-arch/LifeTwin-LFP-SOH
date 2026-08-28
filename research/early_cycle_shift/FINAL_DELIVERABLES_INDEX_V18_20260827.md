# LifeTwin 研究交付索引 V18（2026-08-27）

这是当前交付入口；V17 及更早版本均为历史快照，不覆盖、不改写。V18
补充了 D:\\LFPData 历史 V1 使用勘误、逐对象数值接入路线和下一阶段日期化顺序，
并与 R17/R10 本地归档绑定。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| 当前审计稿 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md | 证据审计/边界稿，非 Q1 efficacy paper |
| 当前发布归档 | reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json | R17 manifest + R10 deterministic ZIP；本地 closure=closed；clean-clone replay=not_run |
| D 盘当前边界 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R2_20260827.md/.json | 已纠正历史 V1 使用；当前 V2 无模型增量 |
| D 盘数值路线图 | reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.md/.json | SNL→Oxford→CALCE 资格队列；不一次性训练 |
| 当前候选协议 | q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A53R4_D_LFPDATA_MATLAB_HEADER_INVENTORY_20260827.json | metadata-only successor；未执行 |

## 当前科学边界

`FastCharge`/MATR 与 `ISU_ILCC_Figshare_v2_raw`/ISU 已随授权 release 进入历史
V1 的 MATR+ISU complete-case 训练/LODO；这不等于当前 V2 已训练。当前 A44R2
仍为 comparable=0、model-ready=0、interval holdout=0。Michigan、SDU、Stanford、
NASA、Farasis 等仅有支持、结构或结果后诊断；Tongji 永远保持 process-sealed
internal holdout，不能转为训练。

约 40 GB D 盘新增对象不是一个独立 cohort：custody/重复归档、wrapper、raw/processed
镜像和不同 source family 必须按身份、化学、测量构念、许可和估计对象去重。路线图
要求资格→端点可构造性→发布→模型锁→训练的顺序；失败候选保留失败并转向下一个，
不为凑数量放宽门槛。

协议工程、哈希、测试数量和 D 盘筛查不构成论文核心创新。当前仍未达到 JCR Q1；
后续效能稿仍需共同 estimand 的 development families、真正未见 holdout、有效区间
删失强基线、来源级 nested 评价和不确定性/拒绝成本。
