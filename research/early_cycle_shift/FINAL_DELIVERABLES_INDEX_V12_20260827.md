# LifeTwin 研究交付索引 V12（2026-08-27）

这是当前交付入口；V11 及更早版本均为历史快照，不覆盖、不改写。V12 只收口
当前审计稿、失败复核、D:\LFPData 使用边界和本地可验证归档，不增加科学证据。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| 当前审计稿 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md | 证据审计/边界稿；不是 Q1 efficacy paper |
| 当前稿件收据 | reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R10_20260827.json | 绑定当前稿、V12、竞品和引用材料 |
| 当前发布归档 | reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json | R11 manifest + R4 deterministic ZIP；本地 archive closure=closed；clean-clone replay=not_run |
| 当前诊断附录 | reproducibility/POST_A44R2_DIAGNOSTIC_EVIDENCE_ADDENDUM_R4_20260826.md/.json | 同仓库只读自动校验，不是外部独立复核 |
| A47R14 / A51R5 | reproducibility/A47R14_RESULT_INDEX_20260826.json；A51R5_RESULT_INDEX_R3_20260826.json | source-within exploratory；科学增量 0 |
| D 盘边界 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_A52_A53R2_20260826.md | 仅元数据/结构诊断；未进入训练、LODO 或留出 |
| robustness 重放 | reproducibility/FORMAL_ROBUSTNESS_REPLAY_FAILURE_CURRENT_POINTER.json | 2026-08-26 failed_closed reproduction；旧正式结果未覆盖 |
| A53 候选 | q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A53R3_D_LFPDATA_MATLAB_HEADER_INVENTORY_20260826.json | metadata-only candidate；未执行数值访问 |

## 科学边界

MATR、ISU、Michigan 仅有支持门/诊断产物；A44R2 尚未建立共同测量构念、坐标或
巡检过程，故 current comparable/model-ready=0。Tongji 仍是带 aggregate exposure
的 process-sealed internal holdout，个体真值未打开。NASA、Stanford processed-181
及其他 D:\LFPData 结果均不增加独立 family 或 holdout。

A47R14、A51R5 是结果后 source-within 诊断，不是预注册、LODO、外部验证或当前模型。
A51R5 只表示固定 OOF 预测行上的条件 bootstrap 不确定性。

## 执行与复现边界

2026-08-26 robustness 调用有独立 failed reproduction 收据，未打开 sealed holdout，
也未形成新稳健性结果；2026-08-23 的历史 robustness_v1 保持不变。A53R3 只允许
MATLAB `whos('-file', ...)` 元数据读取，空或畸形输出 fail-closed。

R11 manifest 与 R4 deterministic ZIP 仅包含公开代码、协议、结果摘要和文稿；私有
原始数据、Tongji 个体真值、历史/中间目录和 scratch 均排除。逐文件路径、工作树
字节及 ZIP 成员 SHA-256 已由发布验证器复核。`candidate_not_published` 与本地
`release_closure=closed` 可同时成立；clean-clone replay 仍为 `not_run`。

本索引不把协议、哈希、测试数量或 D 盘元数据筛查包装成科学创新。当前仍未达到
JCR Q1；若要形成效能稿，仍需至少四个 measurement-comparable development families、
真正未见 holdout、有效 interval-censored 强基线、来源级 nested 评价和不确定性/拒绝成本。
