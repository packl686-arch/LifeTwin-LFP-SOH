# LifeTwin 当前交付索引 V34｜A72R2 后路线校正一

本索引是 2026-08-28 的事实勘误与状态对账，取代 V33 作为当前人读入口。V33 及更早索引原样保留，但只代表生成时的历史快照。

## 当前科学事实

- 最近完成执行：`A72R2_RWTH_ENDPOINT_QUALIFICATION_AND_HOLDOUT_SCORE_A1_20260828`；当前无运行中实验。
- A67 在 RWTH 真值访问前锁定四来源 source-specific pairwise development model，共 25,943 个训练配对；训练 family 为 Farasis、MATR、Michigan、ISU。
- A71R3 先封存 48-cell、818-pair 预测承诺；A72R2 后读真值并评分。
- RWTH：48 total → 48 at risk → 48 interval events + 0 right-censored；818 个接受配对中 603 个可识别。
- 主模型 accuracy=0.9535655、AUC=0.987162；`direct_pos5` accuracy=0.9535655、AUC=0.984870；random forest accuracy=0.951907、AUC=0.979768。
- 结果角色：正向的过程封存内部留出，不是 external/blinded validation，也不是 physical-cycle L80。
- 当前 source-specific pairwise development model families=4；absolute-L80 comparable=0、corrected absolute-L80 model-ready=0；已评分 internal holdout families=1；external/blinded holdout=0。
- Tongji 已在 A64 打开真值并作为失败留出被消耗；RWTH 已在 A72R2 评分。现有 D 盘对象中没有未触碰 holdout，不得改变既定角色补做留出。
- JCR Q1 仍未达到；A72R2 证明任务在该内部留出上可预测，但尚未证明 LifeTwin 相对朴素 `direct_pos5` 有实质增值。

## 当前规范入口

- 当前状态：`CURRENT_STATUS.md`
- A72R2 事务指针：`q1_v2_outputs/CURRENT_STATE_TRANSACTION_POINTER.json`
- 当前证据地图：`reproducibility/CURRENT_EVIDENCE_MAP_POINTER.json`
- A67 模型承诺：`q1_v2_outputs/a67_final_four_source_model_a1/final_model_commitment.json`
- A71R3 预测承诺：`q1_v2_outputs/a71r3_rwth_prefix_prediction_commitment_a1/rwth_prediction_commitment.json`
- A72R2 结果：`q1_v2_outputs/rwth_a72r2/rwth_endpoint_qualification_and_holdout_score.json`
- A72R2 只读语义复核：`reproducibility/A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json`
- A72R2 主结果表：`reproducibility/A72R2_MAIN_RESULTS_TABLE_20260828.csv`
- A73 条件固定预测电芯簇 bootstrap（仅补充不确定性）：`reproducibility/A73_RWTH_CELL_CLUSTER_BOOTSTRAP_20260828.json`
- 当前正向效能稿草案：`manuscript/LIFETWIN_CURRENT_EFFICACY_MANUSCRIPT_A72R2_20260828.md`
- 当前目标边界：`manuscript/LIFETWIN_SCI_Q1_EFFICACY_TARGET_R2_20260828.md`
- D 盘使用边界：`reproducibility/D_LFPDATA_USAGE_BOUNDARY_CURRENT_R7_20260828.json`
- D 盘数值接入路线图：`reproducibility/D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V5_20260828.json`

## 协议代际与冻结边界

- V1 的 MATR/ISU complete-case 结果保留为历史探索性证据，不填充当前 V2 主结果。
- V3 审计稿冻结为历史/补充素材，不再作为主投稿题型。
- A44R2 的 comparable=0 仍约束 absolute-L80 跨来源故事；它不否定 A67/A72R2 的 source-specific pairwise 路线。
- A64 Tongji 失败与 A72R2 RWTH 通过必须并列保留；不能重开 Tongji，也不能把 RWTH称为外部或盲法验证。
- 下一步只按用户确认进入校正三的归因/消融，不生成新的来源或留出尝试。

本次 V34 的实质增量是状态事实勘误与跨入口对账，不增加模型精度或独立验证等级。
