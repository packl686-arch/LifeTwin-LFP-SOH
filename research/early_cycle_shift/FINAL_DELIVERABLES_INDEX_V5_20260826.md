# LifeTwin 研究交付索引 V5（2026-08-26）

这是追加式当前交付入口；V1--V4 仅作历史快照，不覆盖、不改写。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| 当前审计稿 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md | 有真实文献引用、竞品矩阵和 R14 边界；明确非 Q1 efficacy paper |
| 当前稿件收据 | reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R3_20260826.json | 绑定稿件、R14 解释层、R3 附录、引用地图 |
| A47R14 规范结果 | reproducibility/A47R14_RESULT_INDEX_20260826.json、A47R14_NUMERIC_RESULT_AUDIT_20260826.json | source-within exploratory；两个 source×model 为 NA；科学增量 0 |
| A47R14 实现锁 | reproducibility/A47R14_IMPLEMENTATION_LOCK_RECEIPT_20260826.json | 协议、runner、测试、环境、传递依赖和输入哈希绑定 |
| D 盘边界 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_20260826.md | NASA/Stanford 已做边界内诊断；没有 D 盘科学增量 |
| 最小发布候选 | reproducibility/CURRENT_RELEASE_CANDIDATE_MANIFEST_R1_20260826.json | candidate_not_published；明确纳入与排除 |
| 历史全文 | manuscript/LIFETWIN_FULL_MANUSCRIPT_V3_20260823.md | V1 two-source complete-case；superseded historical exploratory |

## 科学状态

MATR、ISU、Michigan 仅通过支持门；A44R2 未建立共同测量构念、坐标或巡检过程，
所以 current comparable/model-ready=0。Tongji 仍是带 aggregate exposure 的
process-sealed internal holdout，个体真值未打开。NASA ordinary-ageing 与 Stanford
processed-181 来自 D:\\LFPData 的诊断不增加独立 family 或 holdout。

## R14 边界

A47R14 是结果后 source-within 诊断，不是预注册、LODO、外部验证或当前模型。MATR
lognormal 与 Michigan Weibull 因有限值/inner-NLL合同问题为结构化 NA；其余有限 ΔNLL
只允许在同一来源、同一端点构造内阅读，禁止跨来源排名。A44R2 当前指针保持不变。

## 投稿边界

当前材料可支持“证据优先的失败边界与可执行拒绝门”叙事，不能支持 JCR Q1 级算法
性能或跨来源泛化。投稿前必须完成至少四个 measurement-comparable development
families、真正未见 holdout、有效 interval-censored 强基线、来源级 nested 评价、
不确定性/拒绝成本和 clean-clone release manifest。
