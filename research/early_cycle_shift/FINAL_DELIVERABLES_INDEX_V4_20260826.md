# LifeTwin 研究交付索引 V4（2026-08-26）

本索引为追加式当前入口，不覆盖 V1--V3 历史索引，不把工程产物写成科学成功。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| 当前审计稿 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md | 已加入真实文献引用与直接竞品执行边界；明确非 Q1 efficacy paper |
| 当前稿件收据 | reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R2_20260826.json | 绑定稿件、R14 解释层、R3 附录和引用地图 |
| A44R2 后附录 R3 | reproducibility/POST_A44R2_DIAGNOSTIC_EVIDENCE_ADDENDUM_R3_20260826.md/.json | 追加 A47R14 结果边界；不改变 current pointer |
| A47R14 规范边界 | reproducibility/A47R14_RESULT_BOUNDARY_NOTICE_20260826.json、A47R14_NUMERIC_RESULT_AUDIT_20260826.json | source-within exploratory；MATR/lognormal 与 Michigan/weibull 为 NA；科学增量 0 |
| A47R14 实现锁 | reproducibility/A47R14_IMPLEMENTATION_LOCK_RECEIPT_20260826.json | 协议、runner、测试、环境及传递依赖哈希绑定；工程证据，不是科学证据 |
| A47R13 历史审计 | reproducibility/A47R13_NUMERIC_RESULT_AUDIT_20260826.md/.json | failed_contract；原始结果不可覆盖 |
| D 盘使用边界 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_20260826.md | NASA/Stanford 已使用，但科学增量 0 |
| 历史全文 | manuscript/LIFETWIN_FULL_MANUSCRIPT_V3_20260823.md | V1 two-source complete-case；superseded historical exploratory |

## 证据角色

MATR、ISU、Michigan 仅通过当前支持门，测量/坐标/巡检不可交换；NASA 和 Stanford
来自 D:\\LFPData 的诊断/敏感性不增加独立家族；Tongji 是带 aggregate exposure 的
process-sealed internal holdout，个体真值未打开；A47R7--A47R14 是结果后
source-within 工程/诊断链，不能改称预注册、确认性、LODO 或外部验证。

## 结题与投稿边界

当前交付可支持“证据优先的失败边界与可执行拒绝门”叙事，不能支持 Q1 级算法
性能或跨来源泛化主张。投稿前仍需至少四个 measurement-comparable development
families、真正未见 holdout、有效 interval-censored 强基线、来源级 nested
evaluation、不确定性/拒绝成本和 clean-clone release manifest。
