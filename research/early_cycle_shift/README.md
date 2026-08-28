# Early-Cycle Cross-Dataset Selective Prediction

状态：**第3–4周已收口；第5–13周授权前工程已锁定；第14–15周聚合评分器完成合成验证；真实训练/评分 No-Go**  
启动日期：2026-08-22  
计划第 1 周：2026-08-24 至 2026-08-30  
计划第 1–2 周冻结期：2026-08-24 至 2026-09-06

## 研究方向

本工作区承接 LifeTwin 的证据治理、未来标签隔离、区间与拒绝思想，但与旧的日历老化
竞赛主线分开管理。新论文拟回答：只观察新电芯最初 50 或 100 个循环时，模型在完整
未见数据集上何时仍可可靠预测循环寿命，何时应回退或拒绝预测？

旧项目中已经冻结的 V0.14–V2.1 结果不在此处重写、重跑或升级证据等级。

## 主要交付物

- [`TWENTY_WEEK_MASTER_BOARD_V1.md`](TWENTY_WEEK_MASTER_BOARD_V1.md)：2026-08-24 至
  2027-01-10 的统一任务板、当前进度、数据门与自动决策。
- [`EXPERIMENT_IMPLEMENTATION_STATUS_20260823_A9.md`](EXPERIMENT_IMPLEMENTATION_STATUS_20260823_A9.md)
  与 [`EXPERIMENT_IMPLEMENTATION_STATUS_20260823_A9.json`](EXPERIMENT_IMPLEMENTATION_STATUS_20260823_A9.json)：
  当前第 13 周授权前闭环、342 项合成/机器测试及全部真实执行 No-Go 状态。
- [`PROTOCOL_AMENDMENT_V3_20260823.md`](PROTOCOL_AMENDMENT_V3_20260823.md) 与
  [`PROTOCOL_AMENDMENT_V3_20260823.json`](PROTOCOL_AMENDMENT_V3_20260823.json)：
  结果前关闭跨 LODO 折的 H2 来源阈值泄漏风险，阈值按留出 family×前缀×seed×方法冻结。
- [`ANALYSIS_CODE_SUPPLEMENT_LOCK_V2_20260823.md`](ANALYSIS_CODE_SUPPLEMENT_LOCK_V2_20260823.md)
  与 [`ANALYSIS_CODE_SUPPLEMENT_LOCK_V2_20260823.json`](ANALYSIS_CODE_SUPPLEMENT_LOCK_V2_20260823.json)：
  当前 H1、H2 truth-free 导出/分析/密封评分和第 13 周描述性稳健性代码锁；机器有效但不授权执行。
- [`GOVERNANCE_CHANGE_20260822.md`](GOVERNANCE_CHANGE_20260822.md)：取消全部队员
  互审、双签和队员 B 保管后的自动治理与证据降级规则。

- [`RESEARCH_QUESTION_AND_HYPOTHESES_V0.md`](RESEARCH_QUESTION_AND_HYPOTHESES_V0.md)：
  新研究问题、任务边界、H1–H3 和术语约束。
- [`literature/literature_matrix.csv`](literature/literature_matrix.csv)：首轮核心文献矩阵。
- [`literature/references.bib`](literature/references.bib)：已核验元数据的首轮 BibTeX。
- [`literature/SEARCH_LOG_20260822.md`](literature/SEARCH_LOG_20260822.md)：检索式、来源和核验等级。
- [`literature/BATTERYLIFE_V7_FULLTEXT_NOTE_20260822.md`](literature/BATTERYLIFE_V7_FULLTEXT_NOTE_20260822.md)：
  BatteryLife 的输入、标签、分区、迁移和权利边界全文核验。
- [`literature/BATLINET_SUPPLEMENT_NOTE_20260822.md`](literature/BATLINET_SUPPLEMENT_NOTE_20260822.md)：
  BatLiNet 补充材料、样本分区和 Code Ocean 权利状态。
- [`literature/SELECTIVE_PREDICTION_TRACE_V0.md`](literature/SELECTIVE_PREDICTION_TRACE_V0.md)：
  选择性回归及最接近电池工作的首轮 8 篇追踪。
- [`literature/CONFORMAL_TRANSFER_ASSUMPTIONS_V0.md`](literature/CONFORMAL_TRANSFER_ASSUMPTIONS_V0.md)：
  零目标标签、covariate shift 和少量目标校准的表述边界。
- [`INNOVATION_COMPARISON_V0.md`](INNOVATION_COMPARISON_V0.md)：与 Severson、BatLiNet、
  BatteryLife、选择性预测和 Conformal 的差异。
- [`CLAIMS_REGISTER_V0.md`](CLAIMS_REGISTER_V0.md)：当前允许、必须限定和禁止的论文主张。
- [`WEEK1_TASK_BOARD.md`](WEEK1_TASK_BOARD.md)：第一周逐日任务与完成门槛。
- [`SECOND_REVIEW_20260822.md`](SECOND_REVIEW_20260822.md)：第二路径对 V0 的独立
  审稿式历史记录；其队员互审建议已被治理变更取消，不再是当前门禁。
- [`SECOND_DATA_AUDIT_20260822.md`](SECOND_DATA_AUDIT_20260822.md)：第二路径对
  V1、登记表和标签保管的第二轮复核；其“2 个条件 LFP families”是 UConn 补充核验前的
  历史快照；其队员互审/签字建议已取消，数据问题仍受机器门约束。
- [`STUDY_PROTOCOL_V1_DRAFT.md`](STUDY_PROTOCOL_V1_DRAFT.md)：针对 6 个 P0 修订的
  V1 草案；不再要求队员签字，仍待逐 campaign 数据规则与机器冻结记录。
- [`DATASET_ELIGIBILITY_REGISTRY_V0.csv`](DATASET_ELIGIBILITY_REGISTRY_V0.csv)：
  原始 campaign、权利、版本、地标与确认角色登记。
- [`DATASET_AUDIT_REPORT_20260822.md`](DATASET_AUDIT_REPORT_20260822.md)：第 3–4
  周数据资格结论及公开源补充。
- [`PUBLIC_DATA_SOURCE_AUDIT_20260822.md`](PUBLIC_DATA_SOURCE_AUDIT_20260822.md)：
  UConn LFP 新候选与 ISU-ILCC、RWTH、Tongji、Stanford 官方元数据核验。
- [`UCONN_PUBLIC_FILE_INVENTORY_20260822.csv`](UCONN_PUBLIC_FILE_INVENTORY_20260822.csv)：
  UConn 两项 LFP 活动的官方页面文件清单；精确字节数和内容哈希尚未取得，不是 snapshot。
- [`AI_ONLY_INTERIM_EXECUTION_20260822.md`](AI_ONLY_INTERIM_EXECUTION_20260822.md)：
  取消队员互审后的 AI 连续执行范围与不可越过的数据/证据门。
- [`TEAM_B_CUSTODY_AND_TASKS.md`](TEAM_B_CUSTODY_AND_TASKS.md)：已被治理变更取代的
  历史队员 B 任务底稿，不再是当前执行计划。
- [`DATA_RIGHTS_REQUEST_TEMPLATES.md`](DATA_RIGHTS_REQUEST_TEMPLATES.md)：SNL 与 MATR
  数据权利询问草稿；尚未发送。
- [`SOURCE_LINEAGE_CROSSWALK_V0.csv`](SOURCE_LINEAGE_CROSSWALK_V0.csv)：campaign、
  source family 与 wrapper alias 的机器可读血缘底稿。
- [`QUALIFICATION_SUMMARY_TEMPLATE.csv`](QUALIFICATION_SUMMARY_TEMPLATE.csv) 与
  [`DATA_ACCESS_LOG_TEMPLATE.csv`](DATA_ACCESS_LOG_TEMPLATE.csv)：自动门执行器的资格
  汇总和访问日志空模板；本轮实际记录见
  [`DATA_ACCESS_LOG_20260822.csv`](DATA_ACCESS_LOG_20260822.csv)。
- [`../../scripts/validate_early_cycle_qualification.py`](../../scripts/validate_early_cycle_qualification.py)
  与 [`../../tests/test_early_cycle_qualification_validator.py`](../../tests/test_early_cycle_qualification_validator.py)：
  资格汇总 schema、三条计数守恒式和冻结最低样本门的 fail-closed 校验；测试只用合成数据。
- [`../../scripts/validate_confirmation_prefix_package.py`](../../scripts/validate_confirmation_prefix_package.py)
  与 [`../../tests/test_confirmation_prefix_package_validator.py`](../../tests/test_confirmation_prefix_package_validator.py)：
  确认前缀包的字段、循环上限、完整网格、ID、计数、文件库存和 SHA-256 校验；即使机器
  通过也不自动授权发布或评分。
- [`../../tests/test_early_cycle_governance_artifacts.py`](../../tests/test_early_cycle_governance_artifacts.py)：
  固化当前 3 个合格 campaign、3 个合格开发 source families、1 个仍阻塞的条件 LFP
  family、Tongji 三分层同 family、UConn/ISU 共同留出、公开清单非 snapshot 和访问日志
  唯一性的机器一致性断言。
- [`CONFIRMATION_PREFIX_PACKAGE_SPEC.md`](CONFIRMATION_PREFIX_PACKAGE_SPEC.md) 与
  [`PRIOR_EXPOSURE_DECLARATION_TEMPLATE.md`](PRIOR_EXPOSURE_DECLARATION_TEMPLATE.md)：
  确认前缀 V0.4 交付接口、无序 CSV 控制列投影例外、自动发布策略门及访问暴露声明。
- [`WEEK3_4_TASK_BOARD.md`](WEEK3_4_TASK_BOARD.md)：数据资格门的日期、责任人与停止条件。
- [`DECISION_RECORD_20260822.md`](DECISION_RECORD_20260822.md)：当前
  `revise / data-audit-continue / algorithm-pause` 决策。
- [`INTERIM_DATA_GATE_STATUS_20260823_A2.md`](INTERIM_DATA_GATE_STATUS_20260823_A2.md) 与
  [`INTERIM_DATA_GATE_STATUS_20260823_A2.json`](INTERIM_DATA_GATE_STATUS_20260823_A2.json)：
  Tongji 资格完成后的机器状态：3 个合格 campaign/3 个开发 families，来源数量门通过；
  但多化学协议、LODO 分区、过程封存与标签发布未冻结，确认集为 0、训练 No-Go。无
  `_A2` 后缀的 A1 文件保留 ISU 完成后的历史状态。
- [`MULTI_CHEMISTRY_ROUTE_AMENDMENT_V0.md`](MULTI_CHEMISTRY_ROUTE_AMENDMENT_V0.md)、
  [`MULTI_CHEMISTRY_ROUTE_AMENDMENT_V0.json`](MULTI_CHEMISTRY_ROUTE_AMENDMENT_V0.json)
  与 [`SOURCE_FAMILY_ROLE_LOCK_V0.csv`](SOURCE_FAMILY_ROLE_LOCK_V0.csv)：冻结多化学范围、
  MATR/ISU development 角色、Tongji 同路径过程封存留出角色、两折 development LODO、
  chemistry 压力测试及失败规则。
- [`INTERIM_DATA_GATE_STATUS_20260823_A3.md`](INTERIM_DATA_GATE_STATUS_20260823_A3.md) 与
  [`INTERIM_DATA_GATE_STATUS_20260823_A3.json`](INTERIM_DATA_GATE_STATUS_20260823_A3.json)：
  记录路线、family-LODO 和标签发布计划已经冻结，但 Tongji 前缀包、开发包、指标/seed/
  模型网格、环境与授权记录仍未齐，训练继续 No-Go。
- [`TONGJI_PREFIX_PACKAGE_ATTEMPT_V0.md`](TONGJI_PREFIX_PACKAGE_ATTEMPT_V0.md)、
  [`TONGJI_PREFIX_ACCESS_RULE_AMENDMENT_V1.md`](TONGJI_PREFIX_ACCESS_RULE_AMENDMENT_V1.md)
  与 [`TONGJI_PREFIX_PACKAGE_RUN_PLAN_V1.md`](TONGJI_PREFIX_PACKAGE_RUN_PLAN_V1.md)：保留
  V0 行顺序假设失败，并在任何 V1 真实读取前冻结全成员 cycle-control 扫描、仅地标容量
  数值投影和新 package ID。
- [`TONGJI_PREFIX_PACKAGE_RESULT_V1.md`](TONGJI_PREFIX_PACKAGE_RESULT_V1.md)、
  [`TONGJI_PREFIX_RELEASE_POLICY_RECORD_V1.json`](TONGJI_PREFIX_RELEASE_POLICY_RECORD_V1.json)
  与 [`INTERIM_DATA_GATE_STATUS_20260823_A4.md`](INTERIM_DATA_GATE_STATUS_20260823_A4.md)：
  p50 100 个、p100 78 个、共同 78 个 opaque cells 的 outcome-free 包通过机器门；映射与
  key 在 D 盘只读封存。包仍不可作为模型输入，真值、训练与评分均未授权。
- [`WEEK5_6_CANONICAL_DATA_CONTRACT_V0.md`](WEEK5_6_CANONICAL_DATA_CONTRACT_V0.md)：
  outcome-free canonical 三表、L80/删失、p=50/100 直接读取接口、family-LODO、
  source-train-only 变换与合成攻击测试；真实适配器仍受数据门约束。
- [`DEVELOPMENT_RELEASE_MANIFEST_PLAN_V0.md`](DEVELOPMENT_RELEASE_MANIFEST_PLAN_V0.md) 与
  [`DEVELOPMENT_RELEASE_MANIFEST_PLAN_V0.json`](DEVELOPMENT_RELEASE_MANIFEST_PLAN_V0.json)：
  冻结 MATR/ISU 开发前缀与标签物理分表、精确计数、生成器代码束及授权先于源访问规则；
  当前未签发授权、未释放真实标签。
- [`EXPERIMENT_DESIGN_LOCK_V0.md`](EXPERIMENT_DESIGN_LOCK_V0.md) 与
  [`EXPERIMENT_DESIGN_LOCK_V0.json`](EXPERIMENT_DESIGN_LOCK_V0.json)：冻结主风险、AURC、
  80% 接受点、90% 区间、seed、经典/深度/近期强模型候选及 H1–H3 成败规则。
- [`INTERIM_DATA_GATE_STATUS_20260823_A5.md`](INTERIM_DATA_GATE_STATUS_20260823_A5.md) 与
  [`INTERIM_DATA_GATE_STATUS_20260823_A5.json`](INTERIM_DATA_GATE_STATUS_20260823_A5.json)：
  记录第5–6周授权前工程完成、108项集成测试通过及第7–8周仍只允许合成实现；训练、
  Tongji 输入、真值和评分继续全部为 false。
- [`TRAIN_AUTHORIZATION_SCHEMA_V0.md`](TRAIN_AUTHORIZATION_SCHEMA_V0.md) 与
  [`TRAIN_AUTHORIZATION_BLOCKED_TEMPLATE_V0.json`](TRAIN_AUTHORIZATION_BLOCKED_TEMPLATE_V0.json)：
  唯一训练开关的字段说明和明确不可执行的阻断模板；仓库中不存在真正的
  `TRAIN_AUTHORIZATION.json`。
- [`HUST_SNAPSHOT_AUDIT_V0.md`](HUST_SNAPSHOT_AUDIT_V0.md) 与
  [`HUST_SNAPSHOT_AUDIT_V0.json`](HUST_SNAPSHOT_AUDIT_V0.json)：HUST 77 个处理文件的
  中央目录、物理 ID、官方预处理映射、完整 MD5/SHA-256 快照与 Pickle 禁读边界；当前
  字节冻结、后续直接前缀与 L80/删失汇总的阶段边界均已记录。
- [`HUST_RESTRICTED_SCHEMA_PROBE_V0.md`](HUST_RESTRICTED_SCHEMA_PROBE_V0.md) 与
  [`HUST_RESTRICTED_SCHEMA_PROBE_V0.json`](HUST_RESTRICTED_SCHEMA_PROBE_V0.json)：禁止
  global/class/function 的 primitive-only 探针；77/77 内部 ID 与 p50/p100 序列存在性通过，
  完整对象仅在受限进程物化，不导出逐电芯曲线或 L80。
- [`HUST_QUALIFICATION_RESULT_V0.md`](HUST_QUALIFICATION_RESULT_V0.md)、
  [`HUST_QUALIFICATION_SUMMARY_V0.csv`](HUST_QUALIFICATION_SUMMARY_V0.csv) 与
  [`HUST_PREFIX_RELEASE_AUDIT_V0.json`](HUST_PREFIX_RELEASE_AUDIT_V0.json)：容量访问前冻结
  1.1 Ah Q_ref/L80 规则，分别生成 77 节 p50/p100 前缀并通过直接读取回执；当前处理快照
  观察 L80 为 0、右删失为 77，按冻结 25 事件门 Fail，不授权训练。
- [`HUST_MENDELEY_ORIGINAL_SNAPSHOT_AUDIT_V0.md`](HUST_MENDELEY_ORIGINAL_SNAPSHOT_AUDIT_V0.md)、
  [`HUST_MENDELEY_ORIGINAL_QUALIFICATION_RULE_V0.md`](HUST_MENDELEY_ORIGINAL_QUALIFICATION_RULE_V0.md)
  与 [`HUST_MENDELEY_ORIGINAL_QUALIFICATION_RESULT_V0.md`](HUST_MENDELEY_ORIGINAL_QUALIFICATION_RESULT_V0.md)：
  冻结官方 Mendeley v2 原始归档、静态 Pickle/精确白名单 schema、结果前容量/L80 规则和
  双地标资格；结果仍为 0 个观察 L80、77 个右删失，关闭 HUST 条件路径且不授权训练。
- [`LOCAL_LFP_ASSET_AUDIT_20260822.md`](LOCAL_LFP_ASSET_AUDIT_20260822.md) 与
  [`LOCAL_LFP_ASSET_AUDIT_20260822.json`](LOCAL_LFP_ASSET_AUDIT_20260822.json)：项目外部
  本地数据根目录的表示漂移、MATR/SNL 聚焦清点和零结局访问边界。
- [`MATR_FASTCHARGE_SNAPSHOT_MANIFEST_V0.json`](MATR_FASTCHARGE_SNAPSHOT_MANIFEST_V0.json)：
  本地 140 个 MATR BEEP JSON 的逐文件字节数与 SHA-256；其冻结时保留 unresolved 标记，
  不授权训练。
- [`MATR_CAMPAIGN_ASSIGNMENT_V0.md`](MATR_CAMPAIGN_ASSIGNMENT_V0.md)、
  [`MATR_CAMPAIGN_ASSIGNMENT_V0.csv`](MATR_CAMPAIGN_ASSIGNMENT_V0.csv) 与
  [`MATR_CAMPAIGN_ASSIGNMENT_MANIFEST_V0.json`](MATR_CAMPAIGN_ASSIGNMENT_MANIFEST_V0.json)：
  identity-only 证据把本地 135 个物理电芯全部归入 Severson 活动，Attia/CLO 本地成员为
  0，三批 45/43/47 和 140 个分段守恒；论文 124 子集的 11 个排除条码连接仍未关闭。
- [`MATR_QUALIFICATION_RESULT_V0.md`](MATR_QUALIFICATION_RESULT_V0.md)、
  [`MATR_QUALIFICATION_SUMMARY_V0.csv`](MATR_QUALIFICATION_SUMMARY_V0.csv) 与
  [`MATR_PREFIX_RELEASE_AUDIT_V0.json`](MATR_PREFIX_RELEASE_AUDIT_V0.json)：冻结 1.1 Ah
  Q_ref、segment/L80 规则后完成两次独立 summary 读取；p50/p100 均有 134 在险、83
  观察事件和 51 右删失，直接前缀回执通过，MATR 单来源资格门通过但项目训练仍 No-Go。
- [`SNL_LFP_LOCAL_SNAPSHOT_MANIFEST_V0.json`](SNL_LFP_LOCAL_SNAPSHOT_MANIFEST_V0.json)、
  [`SNL_LFP_LOCAL_QUALIFICATION_RULE_V1.md`](SNL_LFP_LOCAL_QUALIFICATION_RULE_V1.md) 与
  [`SNL_LFP_LOCAL_QUALIFICATION_RESULT_V1.md`](SNL_LFP_LOCAL_QUALIFICATION_RESULT_V1.md)：
  本地 60 个原始 CSV/30 对 LFP 电芯的字节快照、V0 结构失败、仅循环号结构诊断和不插补
  V1 规则；V1R1 的 p50/p100 均为 28 在险、7 观察事件、21 右删失、2 前缀不合格，
  validator 为 `blocked_as_designed`，SNL 不增加合格 fold 或确认集。
- [`ISU_ILCC_FIGSHARE_V2_METADATA_MANIFEST_V0.md`](ISU_ILCC_FIGSHARE_V2_METADATA_MANIFEST_V0.md)
  、[`ISU_ILCC_FIGSHARE_V2_SCHEMA_AUDIT_V0.md`](ISU_ILCC_FIGSHARE_V2_SCHEMA_AUDIT_V0.md)
  与 [`ISU_ILCC_QUALIFICATION_RULE_V0.md`](ISU_ILCC_QUALIFICATION_RULE_V0.md)：
  多化学备用路径的官方 v2 API/许可/7 文件清单、251 个不重复身份、README raw schema
  和静态处理代码边界；结果前 p50/p100、0.25 Ah Q_ref、raw RPT C/5 L80 与缺失规则已
  冻结。两个 raw archive 后续均完成官方 MD5/本地 SHA-256 校验和 251-ID 中央目录门。
- [`ISU_ILCC_IDENTITY_COMMITMENT_V0.md`](ISU_ILCC_IDENTITY_COMMITMENT_V0.md)：在 raw
  成员读取前冻结官方 251-ID 集合的非识别性承诺哈希；中央目录必须逐包精确匹配该承诺，
  不能只凭相同数量和两包互相配对放行。
- [`ISU_ILCC_RAW_ARCHIVE_SNAPSHOT_V0.md`](ISU_ILCC_RAW_ARCHIVE_SNAPSHOT_V0.md)、
  [`ISU_ILCC_RAW_ARCHIVE_INVENTORY_V1.md`](ISU_ILCC_RAW_ARCHIVE_INVENTORY_V1.md) 与
  [`ISU_ILCC_STREAMING_MEMBER_PROBE_V0.md`](ISU_ILCC_STREAMING_MEMBER_PROBE_V0.md)：
  两个官方 raw ZIP 的精确快照、251 对 JSON 身份守恒和 64 MiB 有界流式解析证据；V0
  清单把 238-byte `.m` 误作身份而失败，V1 在成员读取前只修订结构规则并保留失败记录。
- [`ISU_ILCC_QUALIFICATION_RESULT_V0.md`](ISU_ILCC_QUALIFICATION_RESULT_V0.md)：
  p50/p100 两次独立全量读取分别得到 203 个观察 L80，共同观察事件 203，冻结计数门通过；
  该 NMC campaign 与 UConn 保守共同 family，不能增加 LFP family。
- [`TONGJI_RAW_ARCHIVE_SNAPSHOT_V0.md`](TONGJI_RAW_ARCHIVE_SNAPSHOT_V0.md)、
  [`TONGJI_RAW_ARCHIVE_INVENTORY_V0.md`](TONGJI_RAW_ARCHIVE_INVENTORY_V0.md) 与
  [`TONGJI_QUALIFICATION_RESULT_V0.md`](TONGJI_QUALIFICATION_RESULT_V0.md)：三个官方
  cycling ZIP 的精确快照、66/55/9 共 130 个复合身份和双遍 EOF 审计；p50/p100 分别
  观察 85/63 个 L80，共同 63，单来源门通过。三个 chemistry 档案只计一个非 LFP family，
  训练仍 No-Go。
- [`confirmation_prefix_tongji_2022_process_sealed_v1_20260823`](confirmation_prefix_tongji_2022_process_sealed_v1_20260823)：
  `confirmation-prefix-v0.4` 的 Tongji outcome-free 冻结包；p50/p100 分别 5,000/7,800
  行，所有身份均为 HMAC opaque ID，不含原始身份、L80、删失、随访或 p 后特征。当前只
  允许完整性校验，不允许模型开发流程打开。
- [`TONGJI_ZENODO_6405084_METADATA_AUDIT_V0.md`](TONGJI_ZENODO_6405084_METADATA_AUDIT_V0.md)、
  [`RWTH_818642_METADATA_AUDIT_V0.md`](RWTH_818642_METADATA_AUDIT_V0.md) 与
  [`STANFORD_FORMATION_METADATA_AUDIT_V0.md`](STANFORD_FORMATION_METADATA_AUDIT_V0.md)：
  备用来源的官方活动、权利、版本和运输清单。Tongji 后续已完成 raw 资格；RWTH 为
  48-cell NMC/碳且 L80 只能用 RPT，官方 raw 直链当前返回 HTML；Stanford 为一个
  186-cell formation 活动，current/original 均未下载并须保留 CC BY-NC 非商业边界。

## 当前硬门槛

1. 当前数据审计结果是：合格原始 campaign 为 3（MATR Severson、ISU-ILCC、Tongji），
   属于 3 个保守独立 source families；来源数量门已通过。MATR 与 ISU 是 2 个 development
   families，Tongji 是 1 个同路径 process-sealed family。其中只有 MATR 是 LFP，ISU 是
   NMC，Tongji 是 NCA/NCM/NCM+NCA。UConn 64-cell LFP 仍是与 ISU 同 family 的条件候选，
   HUST 与 SNL 当前路径均已失败；Tongji 包已就绪，但外部确认集仍为 0。不得把当前状态
   写成三个合格 LFP 数据集、三个开发 families、外部确认或训练已授权。
2. 不把 `forecastability` 一词本身当作创新；该词已有时间序列文献。当前更精确的候选量
   是 **prefix-label ambiguity（前缀—寿命标签歧义度）**。
3. 不把普通随机划分、跨工况拆分或混合数据集测试称为 leave-one-dataset-out。
4. 零样本目标域下不宣称普通 Conformal 具有跨域形式覆盖保证。
5. 未达到 80% SOH 的电芯作为删失样本，不人为外推成完整寿命标签。
6. 当前允许协议、文献、权利、身份、schema、地标/删失汇总、第 5–13 周授权前工程，
   以及只接受 `SYNTHETIC_` fixture 的模型、拒绝、H1/H2 和稳健性软件验证；不在真实
   数据上训练、调参、运行正式 LODO/H1/H2/稳健性或打开 Tongji。
7. 相似历史电芯检索和邻居轨迹分散带已有 2026 年直接工作；候选创新必须收窄为
   “近邻最终寿命离散度能否在 LODO 下提供增量风险排序与选择性价值”。
8. 电池寿命 Conformal 区间、跨数据集 zero-shot/prefix-adapted 预测、Bayesian
   prefix pooling 和条件方差拒绝均已有直接先例，不能作为首次主张。
9. UConn 64-cell LFP/Gr 只是预留的过程盲确认候选；公开总数/EOL 设计已暴露，且文件身份、
   前缀、L80/删失和保管尚未过门，不能称完全盲或已锁定确认。
10. 队员互审、双签和队员 B 保管已取消。机器检查不称为独立同行评审；若没有非队员
    外部保管方，留出结果只能称过程封存的回顾性评价。
