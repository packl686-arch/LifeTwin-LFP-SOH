# LifeTwin 研究交付索引 V9（2026-08-26）

这是当前交付入口。V1--V8 保留为历史快照，不覆盖、不改写。V9 收口了 Liu
2026 的出版元数据和竞品措辞，并继续区分路径/哈希校验与正式发布闭环。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| 当前审计稿 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md | 文献元数据已校正；竞品边界与同仓库只读校验措辞已收紧；非 Q1 efficacy paper |
| 当前稿件收据 | reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R7_20260826.json | 绑定校正后的稿件、V2 竞品矩阵、R4 附录和 R2 发布候选 |
| 当前诊断附录 | reproducibility/POST_A44R2_DIAGNOSTIC_EVIDENCE_ADDENDUM_R4_20260826.md/.json | R3 历史附录已被 R4 取代；同仓库只读自动校验，不是外部独立复核 |
| A47R14 规范结果 | reproducibility/A47R14_RESULT_INDEX_20260826.json、A47R14_NUMERIC_RESULT_AUDIT_20260826.json | source-within exploratory；两个 source×model 为 NA；科学增量 0 |
| D 盘边界 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_20260826.md | NASA/Stanford 已做边界内诊断；没有 D 盘科学增量 |
| 当前竞品矩阵 | manuscript/DIRECT_COMPETITOR_MATRIX_V2_20260826.csv | Zou/Liu 分列；承认 Zou 的 targeted XJTU confirmation；Liu 仅表述为 point observed lifetime、未报告删失感知目标 |
| 发布候选 | reproducibility/CURRENT_RELEASE_CANDIDATE_MANIFEST_R2_20260826.json | 路径/哈希校验通过；release closure open_untracked_or_unarchived；未发布 |
| 历史全文 | manuscript/LIFETWIN_FULL_MANUSCRIPT_V3_20260823.md | V1 two-source complete-case；superseded historical exploratory |

## 科学状态

MATR、ISU、Michigan 仅通过支持门；A44R2 未建立共同测量构念、坐标或巡检过程，
所以 current comparable/model-ready=0。Tongji 仍是带 aggregate exposure 的
process-sealed internal holdout，个体真值未打开。NASA ordinary-ageing 与 Stanford
processed-181 来自 D:\LFPData 的诊断不增加独立 family 或 holdout。

A47R14 是结果后 source-within 诊断，不是预注册、LODO、外部验证或当前模型。有限
的 source-within paired OOF 数字只能在同一来源、同一端点构造内阅读；不能跨来源排名。

## 发布边界

R2 manifest 已逐项核验 workspace-relative 路径与 SHA-256，并明确 `git diff --check`
不等于可从 clean clone 恢复。当前 included files 仍主要处于未跟踪工作树，因此
`release_closure=open_untracked_or_unarchived`；在提交或不可变归档之前，不称为
可复现发布包。私有原始数据、Tongji 个体真值、历史/中间目录和 scratch 均排除。

V8/R6 为历史稿件交付快照；V9/R7 才是校正元数据后的当前稿件链。A47R14 的
“separate read-only automated validator in the same repository”不表示第三方独立复核。

投稿前仍需至少四个 measurement-comparable development families、真正未见 holdout、
有效 interval-censored 强基线、来源级 nested 评价、不确定性/拒绝成本和 clean-clone
release manifest。当前档位仍为“未达到 JCR Q1”。
