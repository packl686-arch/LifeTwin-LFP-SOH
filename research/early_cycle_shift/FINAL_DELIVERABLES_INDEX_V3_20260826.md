# LifeTwin 研究交付索引 V3（2026-08-26）

本索引是追加式交接记录，不覆盖 V1/V2 索引，也不把工程产物写成科学成功。

## 当前可读入口

| 角色 | 文件 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| 当前审计稿 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md | 当前代证据综合；明确标为未达 Q1 efficacy paper |
| 历史全文 | manuscript/LIFETWIN_FULL_MANUSCRIPT_V3_20260823.md | V1 two-source complete-case；superseded historical exploratory |
| D 盘使用边界 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_20260826.md | NASA/Stanford 已使用，但科学增量 0 |
| A47R13 指标审计 | reproducibility/A47R13_NUMERIC_RESULT_AUDIT_20260826.md/.json | failed_contract；原始诊断不可覆盖 |
| A47R13 规范勘误/索引 | reproducibility/A47R13_RESULT_BOUNDARY_ERRATUM_20260826.json；A47R13_RESULT_INDEX_20260826.json | current metric interpretation only; raw run remains immutable |
| A44R2 后附录 | reproducibility/POST_A44R2_DIAGNOSTIC_EVIDENCE_ADDENDUM_R2_20260826.md/.json | 追加解释层；不改变 current pointer |
| 当前稿件收据 | reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_20260826.json | 绑定当前稿、附录、审计和验证命令哈希 |

## 证据角色

- MATR、ISU、Michigan：当前代支持门已完成，但 measurement/coordinate/inspection
  不可交换；不进入 pooled/LODO/model-ready。
- NASA ordinary-ageing 和 Stanford processed-181：D:\LFPData 诊断/敏感性，均为
  prior-exposed development-only，不能作为独立外部验证。
- Tongji：process-sealed internal holdout with aggregate exposure；个体真值未打开，
  不是 external/blinded validation，interval holdout=0。
- A47R7–A47R13：结果后 source-within 工程/诊断链，失败与指标审计均保留；不能改称
  预注册、确认性或算法优越性。

## 结题与投稿边界

当前交付可以支持“证据优先的失败边界与可执行拒绝门”叙事，但不能支持 Q1 级算法
性能或跨来源泛化主张。投稿前仍需：至少四个 measurement-comparable development
families、真正未见 holdout、有效 interval-censored 强基线、来源级 nested
evaluation、不确定性/拒绝成本和 clean-clone release manifest。
