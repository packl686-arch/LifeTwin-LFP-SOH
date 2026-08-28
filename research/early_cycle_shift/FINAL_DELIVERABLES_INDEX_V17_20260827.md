# LifeTwin 研究交付索引 V17（2026-08-27）

这是当前交付入口；V16 及更早版本均为历史快照，不覆盖、不改写。V17
新增机器可读的 D:\\LFPData 使用边界索引，并与 R16/R9 本地归档绑定。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| 当前审计稿 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md | 证据审计/边界稿，非 Q1 efficacy paper |
| 当前发布归档 | reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json | R16 manifest + R9 deterministic ZIP；本地 closure=closed；clean-clone replay=not_run |
| robustness 重放 | reproducibility/FORMAL_ROBUSTNESS_REPLAY_FAILURE_CURRENT_POINTER.json | 2026-08-26 failed_closed reproduction；旧正式结果未覆盖 |
| D 盘使用边界（人读） | reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_20260827.md | MAT 头筛查 + Stanford 容量敏感性；无当前模型增量 |
| D 盘使用边界（机器） | reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_20260827.json | 访问事实、哈希、流量和科学边界可复算 |
| A53 当前候选 | q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A53R4_D_LFPDATA_MATLAB_HEADER_INVENTORY_20260827.json | metadata-only successor；未执行数值访问 |

## 当前科学边界

MATR、ISU、Michigan 仍未建立共同测量构念、坐标或巡检过程，故 current
comparable/model-ready=0。Tongji 仍是带 aggregate exposure 的 process-sealed
internal holdout，个体真值未打开。NASA、Stanford processed-181 及其他
D:\\LFPData 结果均不增加独立 family 或 holdout。A47R14、A51R5 只是结果后
source-within 诊断；不构成 LODO、外部验证或当前模型。

## D:\\LFPData 的准确表述

MAT 文件访问被限制在文件身份和 `whos('-file')` 头元数据；Stanford_2.zip
的 A50R1/A50R2 是受限、结果后、development-only 的容量规则敏感性。A50R2
报告的 181 at-risk、181 observation-defined interval events、0 right-censored
不等于物理 cycle-100 L80，也不解决 186→181 选择边界。匿名 prefix/endpoint
输出、受限反序列化和文件哈希是访问事实，不是训练或预测证据。

协议、哈希、测试数量和 D 盘筛查不构成论文核心创新。当前仍未达到 JCR Q1；
后续效能稿仍需 measurement-comparable development families、真正未见
holdout、有效区间删失强基线、来源级 nested 评价和不确定性/拒绝成本。
