# LifeTwin 交付索引 V36｜S4 终局审计与投稿清单（2026-08-28）

## 当前状态

S4 的 G1/G3 终局审计已通过：23 条主张、46 条证据哈希、A74 结论、5 个来源的 8 档 margin、38 条难度分层和 Tongji/RWTH 表述边界均已机器核对。S3 的本地复现候选仍是未发布状态。

## 核心入口

- [S4 G1/G3 终局审计](reproducibility/S4_G1_G3_FINAL_AUDIT_A74R2_20260828.json)：SHA-256 `8844f97545705834a7524121666466248285ec88cdeb058da9f5d9d8da5a675d`
- [投稿前清单](FINAL_SUBMISSION_CHECKLIST_A74R2_20260828.md)
- [S3 当前复现/归档指针](reproducibility/S3_CURRENT_REPLAY_AND_RELEASE_POINTER_20260828.json)
- [S3 当前状态事务](reproducibility/S3_CURRENT_STATE_TRANSACTION_A74R2_20260828.json)
- [S3 归档候选 manifest R1](reproducibility/S3_PUBLIC_RELEASE_CANDIDATE_MANIFEST_A74R2_R1_20260828.json)

## 门状态

- G1：passed（claim/evidence traceability 100%）。
- G2：passed（A74 全部结论，包括不利结果，已进入主文/补充材料）。
- G3：passed（Tongji=consumed failed internal holdout；RWTH=process-sealed internal holdout；8 档 margin、38 条难度记录完整）。
- G4：local candidate ready；clean-extract replay passed；publication/push/DOI 均 false。
- G5：targeted tests 与 Ruff passed；全量 pytest 为 2,803 passed / 65 failed / 7 skipped / 1 warning，Linux replay 未运行，故严格“全量绿色”仍未满足。
- G6：当前审计未发现冻结结果改写、门槛放宽、角色倒换或失败血缘丢失。

## 科学边界

S4 不产生新科学结果。当前 scientific evidence increment=0；主科学证据仍为 A74 来源翻转归因与 A72R2/A64 既有过程封存留出时间线。当前 absolute-L80 comparable=0、corrected model-ready=0、external/blinded holdout=0。

## 授权边界

本索引只证明本地投稿包和复现证据的准备状态。任何对外发布、仓库推送、投稿提交或 DOI 注册，均等待用户明确确认。
