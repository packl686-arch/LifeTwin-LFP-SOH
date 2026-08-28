# LifeTwin 研究交付索引 V10（2026-08-26）

这是当前交付入口；V9 及更早版本均保留为历史快照，不覆盖、不改写。V10
同步了 A51R5 语义审计链、2026-08-26 robustness 重放失败和 D 盘元数据筛查的
证据边界。它不是 Q1 efficacy submission。

| 角色 | 当前入口 | 状态 |
|---|---|---|
| 当前科学状态 | q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json、CURRENT_STATUS.md | A44R2；current comparable=0；model-ready=0；interval holdout=0 |
| 当前证据地图 | reproducibility/CURRENT_EVIDENCE_MAP_A35R1_THREE_SOURCE_SUPPORT_20260826.json | 唯一家族去重；当前主张入口 |
| 当前审计稿 | manuscript/LIFETWIN_CURRENT_AUDIT_MANUSCRIPT_V0_20260826.md | 竞品边界与同仓库只读校验措辞已收紧；非 Q1 efficacy paper |
| 当前稿件收据 | reproducibility/CURRENT_AUDIT_MANUSCRIPT_RECEIPT_R8_20260826.json | 绑定 V10、当前稿件和竞品材料 |
| 当前诊断附录 | reproducibility/POST_A44R2_DIAGNOSTIC_EVIDENCE_ADDENDUM_R4_20260826.md/.json | 仅同仓库只读自动校验，不是外部独立复核 |
| A47R14 规范结果 | reproducibility/A47R14_RESULT_INDEX_20260826.json、A47R14_NUMERIC_RESULT_AUDIT_20260826.json | source-within exploratory；两个 source×model 为 NA；科学增量 0 |
| A51R5 不确定性诊断 | reproducibility/A51R5_RESULT_INDEX_R3_20260826.json、A51R5_PAYLOAD_SEMANTIC_AUDIT_R2_20260826.json | conditional fixed-OOF-row bootstrap；科学增量 0 |
| D 盘边界 | reproducibility/D_LFPDATA_USAGE_BOUNDARY_20260826.md | 已做元数据/诊断筛查；没有 D 盘科学增量 |
| robustness 重放 | reproducibility/FORMAL_ROBUSTNESS_REPLAY_FAILURE_CURRENT_POINTER.json | 2026-08-26 复核 failed_closed；旧 2026-08-23 正式结果未覆盖 |
| A53 当前候选 | q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A53R3_D_LFPDATA_MATLAB_HEADER_INVENTORY_20260826.json | metadata-only candidate；未执行数值访问 |
| 当前竞品矩阵 | manuscript/DIRECT_COMPETITOR_MATRIX_V2_20260826.csv | Zou/Liu 分列；承认 Zou targeted XJTU confirmation；Liu 为 point observed lifetime |
| 发布候选 | reproducibility/CURRENT_RELEASE_CANDIDATE_POINTER.json | 指向 R7；路径/哈希校验应通过；release closure open_untracked_or_unarchived；未发布 |
| 历史全文 | manuscript/LIFETWIN_FULL_MANUSCRIPT_V3_20260823.md | V1 two-source complete-case；superseded historical exploratory |

## 科学状态

MATR、ISU、Michigan 仅通过支持门；A44R2 未建立共同测量构念、坐标或巡检过程，
所以 current comparable/model-ready=0。Tongji 仍是带 aggregate exposure 的
process-sealed internal holdout，个体真值未打开。NASA ordinary-ageing、Stanford
processed-181 和其他 D:\LFPData 结果均不增加独立 family 或 holdout。

A47R14 与 A51R5 都是结果后 source-within 诊断，不是预注册、LODO、外部验证或
当前模型。A51R5 的不确定性只条件于已暴露来源的固定 OOF 预测，不是算法级性能
置信区间或跨域推断。

## 失败与执行边界

2026-08-26 robustness 命令的唯一当前记录是 append-only failed reproduction；
它没有打开 sealed holdout，也没有形成新稳健性结果。旧 robustness_v1 V7/V8
正式产物保持不变。A53R3 只允许 MATLAB `whos('-file', ...)` 元数据读取，空或
畸形元数据 fail-closed；尚未再次访问候选数值。

## 发布边界

当前发布候选由 `CURRENT_RELEASE_CANDIDATE_POINTER.json` 指向 R7。路径/哈希校验
通过不等于 clean clone 可恢复：工作树仍有未跟踪文件，因此
`release_closure=open_untracked_or_unarchived`、`clean_clone_replay=not_run`。
私有原始数据、Tongji 个体真值、历史/中间目录和 scratch 均排除。

“separate read-only automated validator in the same repository”不表示第三方独立
复核。A51R5 的 canonical index 解析 R2 bundle audit；旧 v1 audit 仅作历史留痕，
不得单独作为当前审计结论。A44R2 仍为当前科学指针，任何工程测试/哈希均不提升
科学证据等级。

投稿前仍需至少四个 measurement-comparable development families、真正未见
holdout、有效 interval-censored 强基线、来源级 nested 评价、不确定性/拒绝成本
和 clean-clone release manifest。当前档位仍为“未达到 JCR Q1”。
