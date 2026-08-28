# LifeTwin 研究交付索引 V14（2026-08-27）

这是当前交付入口；V13 及更早版本均为历史快照，不覆盖、不改写。V14 追加记录
A53R4 的运行级 fail-closed 修正；它仍是未执行候选，不增加科学证据。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| 当前审计稿 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md | R4 本地归档状态已同步；证据审计/边界稿，非 Q1 efficacy paper |
| 当前稿件收据 | reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R12_20260827.json | 绑定当前稿、V14、竞品和引用材料 |
| 当前发布归档 | reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json | R13 manifest + R6 deterministic ZIP；本地 archive closure=closed；clean-clone replay=not_run |
| robustness 重放 | reproducibility/FORMAL_ROBUSTNESS_REPLAY_FAILURE_CURRENT_POINTER.json | 2026-08-26 failed_closed reproduction；旧正式结果未覆盖 |
| D 盘边界 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_A52_A53R2_20260826.md | 仅元数据/结构诊断；未进入训练、LODO 或留出 |
| A53 当前候选 | q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A53R4_D_LFPDATA_MATLAB_HEADER_INVENTORY_20260827.json | metadata-only successor；未执行数值访问 |

## 当前科学边界

MATR、ISU、Michigan 仍未建立共同测量构念、坐标或巡检过程，故 current
comparable/model-ready=0。Tongji 仍是带 aggregate exposure 的 process-sealed
internal holdout，个体真值未打开。NASA、Stanford processed-181 及其他
D:\LFPData 结果均不增加独立 family 或 holdout。A47R14、A51R5 只是结果后
source-within 诊断；不构成 LODO、外部验证或当前模型。

## A53 与归档边界

A53R4 只允许 MATLAB `whos('-file', ...)` 元数据读取；空、畸形、超时或非零
输出按文件记录失败，并在运行级别阻止 `completed` 状态。A53R4 没有执行，
没有读取数值或身份。R13 manifest 与 R6 deterministic ZIP 只包含公开代码、
协议、结果摘要和文稿；私有原始数据、Tongji 个体真值、历史/中间目录和 scratch
均排除。逐文件路径、字节与 ZIP 成员 SHA-256 已由发布验证器复核。
`candidate_not_published` 与本地 `release_closure=closed` 可同时成立；clean-clone
replay 仍为 `not_run`。

本索引不把协议、哈希、测试数量或 D 盘元数据筛查包装成科学创新。当前仍未达到
JCR Q1；后续效能稿仍需 measurement-comparable development families、真正未见
holdout、有效区间删失强基线、来源级 nested 评价和不确定性/拒绝成本。
