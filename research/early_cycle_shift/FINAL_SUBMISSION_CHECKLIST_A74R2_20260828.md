# LifeTwin 投稿清单｜A74R2（2026-08-28）

本清单用于投稿前最后人工确认。它不代表已经投稿，也不授权仓库推送、对外发布或 DOI 注册。

## 当前稿件与证据入口

- 主文：`manuscript/LIFETWIN_JES_FULL_MANUSCRIPT_A74R2_20260828.md`
- 补充材料：`manuscript/LIFETWIN_JES_SUPPLEMENT_A74R2_20260828.md`
- 主张—证据图：`manuscript/LIFETWIN_JES_CLAIM_EVIDENCE_MAP_A74R2_20260828.json`
- G1/G3 终局审计：`reproducibility/S4_G1_G3_FINAL_AUDIT_A74R2_20260828.json`（SHA-256 `8844f97545705834a7524121666466248285ec88cdeb058da9f5d9d8da5a675d`）
- S3 归档与重放指针：`reproducibility/S3_CURRENT_REPLAY_AND_RELEASE_POINTER_20260828.json`

## 论文事实边界（投稿前逐项核对）

- 中心经验结果是来源翻转：同一排序预测器不能假定跨来源迁移。
- 主模型不得被写成普遍优越、SOTA 或跨域最佳模型。
- Farasis 的 direct_pos5 优势、Michigan 的整源拒绝、RWTH 的 log loss/Brier 劣势必须保留。
- Tongji 只能写作已消耗的失败内部留出；RWTH 只能写作过程封存内部留出。
- RWTH 不是 external、blinded 或 independent-institutional validation。
- margin 0.10 明确为结果后选择；8 档 margin 和全部 38 条难度分层必须保留。
- 不把 ordinal/session coordinate 改写成 physical cycle 100 或绝对 L80。

## 复现与发布边界

- 本地候选 ZIP、manifest、清洁解压重放收据的哈希已闭合。
- S3 targeted preflight 通过；全量 pytest 仍有 65 个历史套件失败，已保留失败收据。因此严格意义上的“全量测试绿色”尚未满足，不能在投稿信中宣称全部测试通过。
- Linux 重放尚未运行；若投稿前需要跨平台声明，应先完成 Linux 复现或明确限定为 Windows 本地复现。
- 归档候选未对外发布、未推送、未注册 DOI；这些动作必须获得用户明确确认。

## 投稿日分区核验（由用户在实际投稿日完成）

1. 通过学校图书馆或学校授权的 Clarivate Web of Science/JCR 入口查询目标期刊。
2. 保存查询日期、入口名称、期刊 ISSN、学科类别、JCR 分区和页面截图/PDF；不要使用搜索引擎摘要或旧年度截图代替。
3. 分别核验 *Journal of Energy Storage*（首选）与 *Energy and AI*（备选）的当年度类别和分区；若学校入口显示与预期不同，以学校入口为准。
4. 在投稿信和稿件中只写已核验日期对应的期刊定位，不把“目标 Q1”写成已保证的分区或录用结果。

## 用户最终确认项

- [ ] 是否允许把本地归档候选对外发布？
- [ ] 是否允许推送到指定仓库？
- [ ] 是否允许注册 DOI？
- [ ] 是否接受当前 G5 的历史测试失败与 Linux 未重放边界，还是要求先追加工程修复？
