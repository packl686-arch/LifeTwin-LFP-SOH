# LifeTwin 早期循环寿命研究｜最终交付与学习索引

> **HISTORICAL / SUPERSEDED（2026-08-24）**：本索引记录 2026-08-23 的 V1 阶段收口，
> 不再代表 A31 当前科学状态。当前权威入口为 `CURRENT_STATUS.md`；边界安全的文字版结题教材为
> `../../deliverables/research/LifeTwin_20周科研项目结题与学习报告_V4R2_20260824.docx`，其 PDF 与
> 验证记录位于同一目录。本文后续出现的“当前”“最终”“通过”均只在 V1 历史阶段语境内成立。

日期：2026-08-23  
状态：第 1–20 周阶段结题；当前 JCR Q1 投稿 No-Go；Tongji 未打开

## 1. 新手先看这三个文件

1. `../../deliverables/research/LifeTwin_20周科研项目结题与学习报告_V3_20260823.docx`  
   正式可打印报告。按电池基础、每周任务、方法词典、结果、代码地图和自测顺序学习。
2. `LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md`  
   Word 的可检索源稿，适合在仓库内点击文件名、复制公式和查关键字。
3. `CURRENT_STATUS.md`  
   唯一权威状态。任何旧文件中的“待授权、未执行、准备打开 Tongji”等冲突措辞都以它
   为准。

## 2. 想看论文写成什么样

- 英文全文 V3：`manuscript/LIFETWIN_FULL_MANUSCRIPT_V3_20260823.md`
- 补充材料 V0：`manuscript/LIFETWIN_SUPPLEMENTARY_INFORMATION_V0_20260823.md`
- Methods/Results 起稿：`manuscript/LIFETWIN_MANUSCRIPT_METHODS_RESULTS_V0_20260823.md`
- 证据追溯：`manuscript/WEEK17_EVIDENCE_TRACEABILITY_V1_20260823.md`
- Week 20 完成记录：`manuscript/WEEK20_COMPLETION_AND_VALIDATION_20260823.md`

论文一句话：

> 在两个完全留出的公开电池来源之间，联合风险分数在 20/20 主单元中饱和为常数，源
> 阈值和区间也发生退化；研究因此没有宣称模型成功，而是报告泄漏受控的失败模式并在
> 消耗 Tongji 前停止。

## 3. 想看“为什么现在不能直接投 Q1”

- Q1 就绪度与整改路线：`manuscript/WEEK20_Q1_SUBMISSION_READINESS_20260823.md`
- 直接竞品矩阵：`manuscript/DIRECT_COMPETITOR_MATRIX_V1_20260823.csv`
- 期刊定位：`manuscript/WEEK18_JOURNAL_POSITIONING_20260823.md`

四个核心缺口：只有两个开发来源；选择和描述复用同一两折；主评价排除删失样本；当代
强基线未公平执行。

## 4. 想看机器结果而不是文字解释

- 正式 LODO 清单：
  `authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/lodo_v1/lodo_manifest.json`
- 模型选择：
  `authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/lodo_v1/selection_record.json`
- H1：
  `authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/analysis_v3/h1_report.json`
- H2：
  `authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/analysis_v3/h2_development_report.json`
- 稳健性：
  `authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/robustness_v1/robustness_report.json`
- 决策伪稳定：`week16_outputs/decision_stability_v1_a2/decision_stability_report.json`
- 最新稿件审计：`week20_outputs/manuscript_audit_v2_a1.json`（16/16，含删图注负对照）

## 5. 想看最终图

- 当前目录：`week16_outputs/core_figures_v4_a1/`
- 图件清单：`week16_outputs/core_figures_v4_a1/figure_manifest.json`
- 六图视觉/确定性复核：`WEEK16_CORE_FIGURES_V4_QA_20260823.md`

不要把图3 p50 看成连续风险曲线：V4 已明确标记 `NON-IDENTIFIABLE`。不要把图6连接线
看成因果：它是 evidence map。

## 6. 想复现或检查文件

- 公开复现说明草案：`reproducibility/PUBLIC_REPRODUCIBILITY_README_V0_20260823.md`
- 发布白名单政策 V2：`reproducibility/PAPER_RELEASE_POLICY_V2_20260823.json`
- Week 20 本地候选清单（成员锁定、内容扫描）：
  `week20_outputs/reproducibility_manifest_v2_a6/paper_release_candidate_manifest.json`
- Word V3 验证记录：
  `../../deliverables/research/LifeTwin_20周科研项目结题与学习报告_V3_20260823_VALIDATION.md`
- 发布候选 V2 验证：`WEEK20_REPRODUCIBILITY_V2_VALIDATION_20260823.md`

当前只有本地候选，没有公开 revision、干净克隆端到端证明或 DOI。

## 7. 想理解“未来要多少独立来源”

- 前瞻 estimand 与精度说明：`PROSPECTIVE_SOURCE_LEVEL_ESTIMAND_AND_PRECISION_V0_20260823.md`
- 60 情景机器结果：`week20_outputs/source_level_precision_v1_a3/`
- 成功包清单：`week20_outputs/source_level_precision_v1_a3/source_level_precision_manifest.json`
- 失败血缘：`WEEK20_SOURCE_LEVEL_PRECISION_ATTEMPT_20260823_A1.md`、
  `WEEK20_SOURCE_LEVEL_PRECISION_ATTEMPT_20260823_A2.md`

这只是新协议设计敏感性，不是新增电池实验。核心结论是：至少五个总 family 只是工作流
下限；只有两个 holdout family 时，来源级总体区间通常非常宽。

## 8. 建议学习顺序

### 第一次：只求听懂

读 Word 报告的第 1–11 节，再回答：SOH、L80、右删失、LODO 和选择性预测分别是什么。

### 第二次：理解数据和泄漏

读第 3–6 周，沿 `l80_labels.py` 和 `early_cycle_relative_retention.py` 看一只电芯怎样变成
13 个特征与一个事件/删失结果。

### 第三次：理解模型和指标

读第 7–13 周，手算绝对对数误差、risk–coverage 和 AURC；解释为什么正的
`joint minus uncertainty` 表示 joint 更差。

### 第四次：理解科研结论

读第 14–20 周和 Q1 报告，练习回答：为什么用户完全授权后仍不打开 Tongji？为什么
Jaccard=1 仍不是可靠性？为什么 14/14 审计不等于模型有效？

## 9. 最终可以准确说的话

> 我们完成了一个两来源、物理电芯和未来标签隔离的早周期寿命开发审计。当前联合风险
> 分数在所有主单元中不可识别，p100 不优于不确定性单项，名义 90% 区间明显欠覆盖。
> 因此我们保留了 Tongji，没有把开发负结果包装成外部验证，并提出下一版多来源、来源级
> 嵌套、删失感知和强基线协议。

这句话是当前项目最完整、最诚实的答辩主线。
