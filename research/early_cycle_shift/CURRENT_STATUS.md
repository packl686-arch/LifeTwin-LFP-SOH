# LifeTwin 当前状态｜S3 复现闭合已完成、归档候选待用户确认发布

当前科学入口仍以 2026-08-28 A72R2/A74R2 事实为准；当前复现与交付入口以 S3 状态事务和复现指针为准。A44R2、V1/V3 和旧路线图仅是历史快照，不得覆盖下列当前事实。

- 最近完成科学执行仍为 `A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_A1_20260828`；最近完成的结果后归因是 `A74_ATTRIBUTION_ABLATION_A1_20260828`；当前无运行中实验。
- A67 已完成四来源 source-specific pairwise development model（Farasis、MATR、Michigan、ISU）；A71R3 在 RWTH 真值访问前提交预测承诺，A72R2 随后完成评分。
- 当前 source-specific pairwise development model families=4；absolute-L80 cross-source comparable=0、corrected absolute-L80 model-ready=0。
- 当前已评分的过程封存内部留出 family=1（RWTH）；external/blinded holdout=0。
- Tongji 已在 A64 打开真值并作为失败留出被消耗，永不转训练、不得再次称为未触碰留出；RWTH 已在 A72R2 评分，也不再是未触碰留出。
- D 盘现有其余对象均保持开发、诊断、重复/保管或失败角色，不得升格为新 holdout。
- 校正三 A74 已完成：RWTH 同一 603 个接受可识别对子上，主模型与 direct_pos5 accuracy 相同，AUC 仅高 0.002292，log loss/Brier 更差；机器结论为 `no_clear_general_holdout_value_add_over_direct_pos5`。8 档 margin 和来源/难度分层均已完整报告。
- 校正四投稿级骨架已获用户审核通过；接管协议 S2 已完成投稿级英文全文、补充材料、4 幅主图、完整 40 条 margin 表、完整 38 条配对难度表和 23 条 claim-to-evidence 映射。S3 复现闭合已完成本地清洁解压重放；归档候选仍待用户确认是否对外发布。
- JCR Q1 仍未达到。


## A72R2 current overlay (2026-08-28)

- A67 在 RWTH 真值访问前锁定四来源 source-specific pairwise development model；A71R3 先提交预测承诺。
- A72R2 已完成 RWTH 过程封存内部留出评分：48 total → 48 at risk → 48 interval events + 0 right-censored；603/818 对可识别。
- A72R2 是 RWTH 前向内部留出：先完成预测承诺，再揭示终点并评分；不称 external/blinded validation。
- A72R2 流量为 48/48 at risk、48/48 interval events、0 right-censored；603/818 对可识别。
- 当前绝对 L80 可比来源 0；0 个外部或盲法验证来源；四来源 source-specific pairwise development model families=4。
- 主模型 accuracy=0.9536、AUC=0.9872；RF accuracy=0.9519、AUC=0.9798；该结果不是 external/blinded validation。
- 当前 absolute-L80 comparable=0、corrected model-ready=0；四来源 pairwise development model families=4；JCR Q1 仍未达到。
- 坐标为 valid CU/CUv2 2-A capacity-check ordinal，不是 physical cycle 100；Tongji 已消耗且不重复使用。

## 历史状态快照｜A44R2（不代表 A72R2 后当前状态）

- A44R2 当时将历史 analysis-eligible comparable 候选记为 3、当前 analysis-eligible comparable 记为 0。
- A44R1 当时证明三来源 measurement/coordinate 与巡检过程不可直接交换，因此 absolute-L80 pooled/LODO/model-ready 为 No-Go。
- A44R2 当时的 `interval holdout=0`、`Tongji 真值未访问` 仅描述 2026-08-26 的历史时点；A64/A72R2 后均已失效。

## Current efficacy-paper route (2026-08-28)

- 项目目标已正式重定向为正向 SCI/JCR-Q1 效能论文；旧 V1/V3 审计稿保留为历史/补充材料，不作为主文题型。
- 历史效能草稿为 `manuscript/LIFETWIN_CURRENT_EFFICACY_MANUSCRIPT_A72R2_20260828.md`；S2 当前投稿级全文为 `manuscript/LIFETWIN_JES_FULL_MANUSCRIPT_A74R2_20260828.md`，补充材料为 `manuscript/LIFETWIN_JES_SUPPLEMENT_A74R2_20260828.md`。
- A72R2 是已完成的正向效能结果：四来源开发模型先锁定，RWTH 48-cell 过程封存内部留出在 603 个可识别配对上取得 primary accuracy=0.9536、AUC=0.9872；它不是 external/blinded validation，也不是 physical-cycle L80 结果。
- 校正三已完成并回写 `manuscript/LIFETWIN_CURRENT_EFFICACY_MANUSCRIPT_A72R2_20260828.md`：primary 与 pooled logistic 是同一打分；MATR 显著受益、Farasis 明显不受益、ISU 差异小、Michigan 被拒绝，RWTH 没有清晰通用增值。
- 校正四骨架为 `manuscript/LIFETWIN_JES_SUBMISSION_SKELETON_A74R1_20260828.md`；JES 为首选，按储能测试与评估工程问题组织，Energy and AI 仅为条件备选。A74 来源翻转是核心经验结果；RWTH 的 log loss/Brier 劣势、Farasis 全量结果和 direct_pos5 公平比较均不得删除或降格。
- 校正四骨架验证 `reproducibility/CORRECTION4_MANUSCRIPT_SKELETON_VALIDATION_A74R1_20260828.json` 已通过；用户随后确认进入 S2。S2 验证记录为 `reproducibility/S2_MANUSCRIPT_AND_SUPPLEMENT_VALIDATION_A74R2_20260828.json`，状态为 `passed`：23/23 主张标记、46 次证据文件哈希、40 条 margin、38 条难度记录、4 幅主图和 12 个引用键均闭合。该验证只证明文本/证据一致性，不增加科学证据。
- S2 已完成：`full_manuscript_writing=completed`、`supplement_writing=completed`。S3 已完成 G4 本地复现闭合；`publication_authorized=false`、`repository_push_authorized=false`、`doi_registration_authorized=false`。旧的“等待进入 S3”文字仅作为历史快照，不再代表当前状态。
- 不再从现有 D 盘对象中寻找第二个 holdout。投稿前仍需完成前向模型消融、同端点强基线解释、统计边界和 clean-clone release closure；当前不能写成“已达到 JCR Q1”。
- 最新交付索引：`FINAL_DELIVERABLES_INDEX_V34_20260828.md`；最新 D 盘路线图：`reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828.md`。

## S3 reproduction closure (2026-08-28)

- 当前机器入口：`reproducibility/S3_CURRENT_REPLAY_AND_RELEASE_POINTER_20260828.json`，指向 `S3_PUBLIC_RELEASE_CANDIDATE_MANIFEST_A74R2_R1_20260828.json`。
- 本地候选归档：`reproducibility/LIFETWIN_S3_PUBLIC_RELEASE_CANDIDATE_A74R2_20260828.zip`，SHA-256 `e6a21ce4cb61f5337d2f3034f12d9ad3d0fc96ab120f3bc31f070d2ebc3ccef2`，3,609,587 bytes，86 个 ZIP 成员。该候选未发布、未推送、未注册 DOI。
- G4 清洁解压重放：`S3_CLEAN_EXTRACT_REPLAY_A1_20260828` 已成功；A74 精确重算、S2 23/23 主张与 46 次证据校验、10 个失败标记、6 个数据/许可记录均通过。首次正式重放没有失败；更早两次仅限测试前置检查的失败现场已保留。
- G5 工程状态：S3 针对性测试 6/6 通过；全量 Ruff 通过，但对 33 个字节绑定的历史 A-number 文件使用逐文件、显式例外；全量 pytest 为 2,803 passed / 65 failed / 7 skipped / 1 warning，失败收据为 `reproducibility/S3_FULL_PYTEST_A1_FAILED_20260828.json`，主要是历史状态/环境冻结套件，不被解释为新的科学结果。Linux 重放未运行。
- 科学边界：S3 没有新增模型、预测、评分或来源资格；当前科学主张仍是 A74 来源翻转归因与 A72R2/A64 的既有内部过程封存留出时间线。当前 absolute-L80 comparable=0、corrected model-ready=0、external/blinded holdout=0。
- 发布边界：候选已达到“可供用户决定发布机制”的本地状态，但不是已发布成果。任何对外发布、仓库推送和 DOI 注册均需用户明确确认。

## S4 final audit (2026-08-28)

- G1/G3 终局审计已通过：`reproducibility/S4_G1_G3_FINAL_AUDIT_A74R2_20260828.json`。23 条主张、46 条证据哈希、A74 语义结论、40 条 margin 记录、38 条难度记录及 Tongji/RWTH 角色措辞均通过机器核对；审计文件本身的 SHA-256 以 V36 索引和投稿清单为准。
- 投稿清单：`FINAL_SUBMISSION_CHECKLIST_A74R2_20260828.md`；最新交付索引：`FINAL_DELIVERABLES_INDEX_V36_S4_20260828.md`。
- G4 已达到本地候选交付状态；G5 仍需如实标记为部分通过：针对性测试和 Ruff 通过，全量 pytest 保留 65 个历史失败，Linux 重放未运行。故本项目尚不能声称“全量测试绿色”或跨平台复现完成。
- S4 没有新增科学证据，未改变 A74/A72R2 事实或当前 comparable/model-ready/holdout 计数。投稿定位仍以 Journal of Energy Storage 为首选、Energy and AI 为条件备选，分区须在投稿当日由学校 WoS/JCR 入口核验。
