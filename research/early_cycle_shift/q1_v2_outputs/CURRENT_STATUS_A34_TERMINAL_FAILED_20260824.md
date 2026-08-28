# LifeTwin 早期循环寿命研究｜唯一当前状态

状态日期：2026-08-24  
权威级别：**CURRENT / AUTHORITATIVE**  
适用范围：`research/early_cycle_shift` 的研究进度、协议状态、训练状态、Tongji 访问状态和后续执行门。机器入口为 `q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json`。

> 若本目录其他任务板、授权文件、阶段报告或旧状态与本页冲突，以本页为准。它们仍作为当时状态和协议血缘保留，但冲突内容一律视为 **historical / superseded**，不得据此恢复训练或打开 Tongji。

## 1. 一句话状态

第 1–20 周 V1 阶段产物均已处理；其 H1/H2 没有成功确认。面向 Q1 整改的 V2.0+A1–A3、
区间删失 A4、前向保管/端点敏感性勘误 A5、SDU 身份前向修复 A6、p100 风险集/estimand
前向修正 A7、SDU 多阶段时间坐标前向修订 A8、RWTH 字节保管/时序/ZIP64 前向修正
A9–A11、Farasis 原始字节/成员结构保管 A12–A13，以及 Stanford-181 新鲜字节保管 A14 已冻结并执行。
A15 成员身份协议曾生成有效回执，但因权限校验未锁死 allowed reads/outputs 的精确集合，在任何实现锁、
输出目录或 181-member 访问前被 A16 前向取代；A15 文件原样保留、run ID 不复用。A16/A1 随后原子完成：
181 包的 181-file/181-unique 计数子门满足，但旧 41 包只有 38 个匿名 token 能直接在 181 包中匹配，
冻结的 41⊆181 一致性子门失败。A17 的 post-result、outcome-free 公开身份交叉核验随后完成：固定
BatteryLife 第三方处理提交的 109/36/36 split 共 181 个唯一身份与 181 包完全一致；旧 41 包的 38 个
regular 身份全部重合，另 3 个不重合身份均为 reference 类。这只支持处理表示版本差异，不把 A16
改写为通过。A18 已把这些 split 永久锁为 wrapper provenance only，禁止进入 LifeTwin 特征、折分、选择、
阈值、校准或评价。A19 DOI 唯一链假设失败并保留；A20 定位到一手论文 PII `S2542435124003532`，但
ScienceDirect/TRI 均返回 403，186→181 的非结局排除仍未闭合，因此只称 processed selected 181-cell cohort。
当前有效协议为 **A34**；A27 曾在 A26/A1 仅完成 20/181、最终聚合尚未出现时冻结，但独立协议审查随后
发现“支持通过即可增加可比来源”和主参考只需 5/10 两处缺陷；A27 未实现、未执行并已前向退役。A28 在
A26/A1 仅完成 70/181、仍无最终聚合时修正。A26/A1 现已原子完成 181/181，静态逐边层级门通过、
cross-role alias 为 0，且没有重构调用点；这仍只是静态结构证据。A29 在 A26 最终结果已见、一个纯端点函数
源文件已开始编写，但尚无实现锁、测试回执或任何 Stanford 数值访问时前向冻结，补正 A28 的互斥流程守恒
与 `already_spent_cycles` 坐标语义缺口。随后在实现复核中发现 A27 写入的归档路径实际指向 1,353,123,197-byte
文件，而同一合同的 6,534,047,028-byte 大小与 SHA-256 对应 A14/A26 已核验的隔离保管 `Stanford_2.zip`；
A30 在任何数值访问前仅前向修正路径—字节身份绑定。A30/A1 已于 2026-08-24 14:25:56 原子完成；随后代码审查在只看到
匿名成员序号进度、尚未看到来源级聚合或 `COMPLETE` 时发现：A30 的全序列 `semantic_pass` 会让位置 101
以后的 QC 改变前缀是否入组。A31 因而前向冻结为新的前缀—后缀选择防火墙：训练前缀资格只依赖身份及
位置 1–100；A30 即使原子完成，其前缀也永久只作诊断，不得进入模型清单。A31 实现锁和 62 项测试虽已
形成，但在真实执行前又发现其无路径全序列非 mapping 计数会让位置 101 以后改成 `None`、标量或 list 时
仍然影响前缀生成。A32 在 A30 只显示匿名进度 120/181、尚无来源聚合或 `COMPLETE` 时前向修正：解析表示
保留每个序列位置及元素类型，后缀结构失败只进入后缀/端点账本。A31 run ID 未执行、不复用；A32 实现锁、
83 项定向测试及 Ruff 已通过，仍只是工程一致性证据。A30 最终诊断显示 181/181 均在全序列语义 QC 失败、
前缀 0 行；这是表示/QC 失败，不是 0 个事件或无退化。A32/A1 随后因直接文件入口无法解析 `scripts` 命名空间，
在 `main()` 和归档访问前失败；该 run ID 永久保留且不重试。A33 作为 post-result 机械入口修复随后前向冻结，
使用新 run ID 和模块入口复用未改动的 A32 科学引擎；94 项测试、Ruff 与无归档访问的模块烟雾测试通过。
A33/A1 于 2026-08-24 14:41:30 启动，最后只显示匿名序号 70/181；任务中断后进程消失，原 `.inprogress`
目录为空，没有结果、清单、发布行或 `COMPLETE`。A33 已前向结案为执行中断、科学门未评价，原 run ID
不重试或恢复。A34 因而以新 run ID 冻结为机械执行恢复，并已自然关闭。A34/A1 已发布计算失败终态；科学支持门未评价，支持、可比、模型就绪与留出增量均为 0。该结果不是电芯无事件、来源无效或模型性能结论。终态收口本身不增加模型或 Q1 证据。
A28/A29 run ID 均未执行并退役。
A21 已原子完成 181/181 静态扫描，但因
字符串位置与重构 opcode 定义缺陷，无论其内部标签如何都只作 token/opcode inventory，不作 schema 或安全
通过证据。A22 已原子完成；它虽能证明字符串被当作 mapping key 使用，却丢失父子路径，因此只作无路径
mapping-key/reconstruction inventory；冻结门因 181/181 均有相同 6 类匿名未知键而 `failed_or_blocked`。
A23 已原子完成 181/181：root、非空 `cycle_data` 及直接 cycle record 的必需/可选字段全部满足；其门仅因
遗漏 root 下 `charge_protocol`/`discharge_protocol` entry 角色而被 6 个协议工况键和 2 个协议/循环共享键阻断。
该遗漏已用早于 Stanford 本轮结果的 HUST/BatteryLife 公共 schema 与 A22 匿名键哈希一一匹配来确认。
A24 虽已在 A23 最终结果前冻结逐 `REDUCE/NEWOBJ/BUILD` 调用点 provenance，但因继承该已知角色遗漏而在首次执行前退役，run ID 不复用。
A25 又在 A23 最终聚合前前向加入两个 direct-list protocol-entry 角色并继承逐调用点 provenance；A25/A1
现已原子完成 181/181，内部门显示字段齐全且无重构调用。不过在其完成 100/181、最终聚合尚未出现时，
合成反例证明其按“容器 ID 曾属于协议列表”路由会把同一列表经 `description/reference` 的别名路径洗白，
且其 callback 注入会临时改写 A24 模块全局。因此 A25 只能称 ID-based 静态结果，不能证明无 cross-role alias。
A26 已在 A25 最终结果前冻结并改用“父容器 + 当前键 + 子容器”的逐边角色，禁止全局 callback 变更；A26/A1
现已完成同一 181-member 归档的静态复核并通过冻结结构门，但没有读取标量数值。
A28 保留 A27 的 181-cell ITT、前缀/端点物理分离、25/25 支持门和 p100 左截断，并新增时间、容量、单位、
cycle-number 和 10/10 参考窗口 QC。A29 又要求每个来源、每个端点变体只有一个互斥终止原因，且同时满足
`total = exclusions + at_risk` 与 `at_risk = interval_event + right_censored`；Stanford 主坐标固定为处理后序列位置，
`already_spent_cycles` 不得静默平移 p100。即使 Stanford 通过支持门，A29 下也只能增加 1 个暂定支持来源、可比来源增量为 0；
当前 Michigan/MATR/ISU 历史端点表均待逐变体左截断重认证，A29 校正后模型就绪端点来源数为 0。
Stanford A34 位置级前缀—后缀防火墙已形成正式终态。A34/A1 已发布计算失败终态；科学支持门未评价，支持、可比、模型就绪与留出增量均为 0。该结果不是电芯无事件、来源无效或模型性能结论。
NASA 在旧 first-recorded 规则下失败，
Michigan 在该旧规则下 40/40 通过；旧计数为 3 development + 1 process-sealed internal
holdout。A4 把主任务改为区间删失的容量阈值穿越；当前解释进一步收紧为“按冻结观测规则
定义的穿越区间”，不把离散且可恢复的实测下穿直接等同于潜在真实物理 L80。旧来源必须按
新区间 schema 重认证。
SDU A1 因身份合同不匹配而执行失败、科学门不可评价；XJTU A4/A1 的 54-cell 排除敏感性
按严格 observed-test-capacity/exact-p100 合同得到 0 at-risk/0 events，科学门失败。A5 已在
该聚合结果被查看前恢复原始 55-cell ITT 主队列并冻结 persistence/79%/81% 敏感性；A5/A2
现已原样完成，55-cell ITT 与 54-cell 敏感性均为 0/0，且来源计数增量为 0。Michigan 的
post-result 机械区间重认证为 40/40。SDU outcome-free 交叉表证明 86 个 Battery_ID 一一对应，
但新 A6 数值运行在第 21 个成员的全局 Test_Time 单调合同处执行失败，未产生支持计数且增量为 0。
关闭后的四列结构审计进一步证明 86/86 完整文件身份恒定，29 个文件共有 59 次 Test_Time 回退而
Cycle_Index 无回退；这解释为多阶段测试时钟重置，不是 A6 重试或 L80 支持证据。MATR A6
机械重认证现已完成并通过 25/25 数量门，计 1 个 development family，但其冻结端点事件数
在 43/83/127 间变化，明确属于 endpoint-sensitive。ISU A6 也完成计算，但运行中识别出跨 p100
区间不能确认 p100 在险；关闭后审计发现 primary 有 1 个此类歧义记录，所以 A6 数字只作诊断。
A7 随后在不重开原始归档的前提下，保留 251 行流量并排除风险未确认记录；修正后 primary 为
242 at risk、202 interval events、40 right-censored，保留跨 p100 区间为 0。ISU 因而只作为一个
post-result、seen development family 计数，不是确认性证据。故当前可比分析门先为 3 development + 0
internal holdout。SDU A8 已在新 run ID 下完整处理 86 个成员，原样通过 routine-capacity
操作性端点的 25/25 支持数量门（primary 66 at risk / 66 events / 0 right-censored），使
`support-qualified` 开发来源达到 4；但 43/66 首次下穿后恢复，且 A8 用全循环平均负电流分类并
排除了已识别的标准化 RPT；post-close 构念审计现已判定 measurement-comparability 未建立。随后冻结的
聚合 schedule audit 守恒处理 86 个电芯、16 个 protocol 和 49,181 个循环。共同主结构虽为
`Cycle_Index % 5 = 1`，但冻结的全-protocol 90% 门失败：protocol 14 把 3,458 个循环全部落入
A8 RPT 电流带，导致其主余数占比和 Step-15 绑定率都只有约 0.201；本轮未创建 SDU A9 端点。当前只把
3 个来源视为 analysis-eligible comparable development，训练门继续关闭。Tongji 只有聚合资格暴露；其
模型输入、逐电芯真值和评分均未打开。RWTH 的 5,444,154,862 字节一手归档已进入隔离保管，
SHA-256 为 `fec386d79321f4d38f521ec65964f526fc16e1fd230f390389db0a722769d85f`。A10/A1 因校验器
过早拒绝 ZIP64 哨兵而失败并永久留痕；A11/A2 在新规则和实现锁下验证了字节身份及 ZIP64 尾部/
中央目录固定结构。两个成员名、成员内容、CSV 表头/行、数值、个体结局和资格计数均未打开。
RWTH 仍只是 process-sealed internal holdout candidate，来源和留出计数增量均为 0。
Farasis A12/A1 已完成 8,988,222,015 字节一手原始归档保管；A13/A1 又在结果前实现锁下完成
聚合成员结构审计，得到 123 个 Parquet 文件和 17 个目录。成员名只在受限进程内解码且未导出，
payload、Parquet footer/schema/rows、数值、个体结局和资格聚合均未读取，CRC 也未验证。它仍只是
development candidate，支持状态未评价、测量可比性未建立、来源计数增量为 0。
当前状态是“V1 阶段结题、V2 科学整改实施中、JCR Q1 科学证据仍未达标”。

| 状态维度 | 当前结论 |
|---|---|
| 第 1–20 周阶段产物 | **完成** |
| V1 的 H1/H2 科学假设 | **未成功确认**：H1 不可估，H2 开发证据不支持 |
| 当前稿件与图件 | **英文历史稿 V3、核心图 V4、边界安全结题教材 V5R1，以及开题/中期回顾性重建 R4R1 已完成机器与页面视觉审计。开题、中期均为 2026-08-24 回顾性重建、非同期提交件；R4R1 已移除本机绝对路径并补齐竞品与参考文献。V5R1 仍是 A33 启动边界的 V1 历史教材；A34 现状以本页为准，任何文档通过都不是当前性能证据** |
| 当前复现候选 | **V2 成员锁定和内容扫描完成；仍未公开** |
| JCR Q1 科学门 | **未通过**：来源、嵌套评价、删失主任务、强基线仍缺 |
| 当前协议 / 最近执行 | **有效协议 V2.1 A34。A34/A1 已发布计算失败终态；科学支持门未评价，支持、可比、模型就绪与留出增量均为 0。该结果不是电芯无事件、来源无效或模型性能结论。校正后模型就绪端点来源数仍为 0，区间内部留出为 0，无 V2 模型或强基线结果。** |

```text
completed_formal_experiment_week = 13
completed_total_plan_week = 20
current_plan_week = post_week20_q1_v2_source_qualification_in_progress
week16_core_figures = complete_v4_a1_all_six_visual_qa_and_27_of_27_determinism_passed
week16_decision_stability = complete_post_result_supplementary
week17_methods_results = complete_v0_machine_validated
week18_full_manuscript = complete_v3_six_figures_integrated_machine_validated
week20_reproducibility_candidate = complete_v2_171_file_membership_locked_content_checked_inventory
week20_manuscript_audit = passed_16_of_16_including_caption_deletion_negative_control
week19_regression_tests = passed_209_with_2_warnings
week20_direct_competitor_matrix = complete_v1
week20_q1_submission_readiness = complete_no_go_current_evidence
week20_beginner_completion_report = complete_v5r1_A33_boundary_safe_historical_illustrated_edition_docx_pdf_62_page_word_render_QA_6_figures_0_raw_latex_controls
current_deliverables_pointer = CURRENT_DELIVERABLES_POINTER.json_V5R1_20260824_hash_bound
week20_formal_opening_midterm_chain = complete_R4R1_retrospective_noncontemporaneous_docx_pdf_openxml_business_and_all_page_QA
current_formal_reports_pointer = CURRENT_FORMAL_REPORTS_POINTER.json_sha256_90f9c3e57237358b7566c16fe2df70a1c0c5a14da2a40458f68a827161ffe5be
final_deliverables_index = FINAL_DELIVERABLES_INDEX_V2_20260824.md_sha256_1477ffb3299ae70e0138b12e67873b830212567e21f6db2da0233900d42a3b1a
week20_source_level_precision = complete_v1_a3_prospective_sensitivity_6_of_6_deterministic_not_empirical_evidence
q1_v2_source_transport_planning = complete_192_transport_plus_32_nested_selection_scenarios_deterministic_not_empirical_evidence
q1_v2_survival_evaluation_lock = complete_15_targeted_tests_bundle_5d0ca8bb_training_and_holdout_no_go
twenty_week_stage_closeout = complete_scientific_hypotheses_not_successfully_confirmed
jcr_q1_readiness = not_yet_reached_evidence_gaps_remain
journal_target_primary = journal_of_energy_storage_conditional_jcr_q1_recheck
energy_and_ai_indexing = official_page_lists_esci_not_scie
execution_authority = full_autonomous_user_authorization
external_review_is_blocking_gate = false
formal_development_lodo = complete
formal_h1_development = complete_not_estimable_not_supported
formal_h2_development = complete_not_supported_by_development_evidence
formal_week13_robustness = complete_descriptive_only
h3 = blocked_no_independent_role_locked_target
tongji_input_opened = false
tongji_truth_opened = false
tongji_scored = false
current_h2_confirmation = stopped_before_input
historical_superseded_q1_v2_protocol_at_earlier_snapshot = effective_v2_1_a28_chain_a918da40032ebd08_support_comparability_separation_numeric_QC_and_endpoint_recertification_pre_A26_final
historical_superseded_q1_v2_latest_completed_execution_at_earlier_snapshot = a25_a1_completed_181_of_181_internal_pass_ID_based_router_cannot_prove_cross_role_alias_absence
historical_superseded_q1_v2_current_protocol_execution_at_earlier_snapshot = a26_a1_running_edge_path_protocol_alias_and_callsite_audit_no_numeric_semantics
q1_v2_current_effective_protocol = a34_interruption_recovery_chain_eb383af6f0b29304e9ca12912d45e4ade248919584bb141e15ff7db6553326f9
q1_v2_latest_completed_execution = a30_a1_completed_diagnostic_scientific_support_failed_181_semantic_qc_fail_prefix_0_not_model_eligible
q1_v2_latest_terminal_attempt = a34_a1_failed_computation_scientific_gate_not_evaluated_payload_hash_chain_verified
q1_v2_in_flight_execution = none_a34_atomic_terminal_verified
q1_v2_a31 = retired_unexecuted_files_and_62_test_engineering_receipt_preserved_pathless_nonmapping_counter_gap
q1_v2_a32 = immutable_failed_run_preserved_implementation_locked_83_tests_position_and_element_kind_engine_not_executed_due_entrypoint_failure
q1_v2_a33 = immutable_interrupted_run_last_public_ordinal_70_no_aggregate_release_or_complete_science_not_evaluated_no_retry_or_resume
q1_v2_a34 = failed_computation_scientific_gate_not_evaluated_support_0_comparable_0_model_ready_0_holdout_0
q1_v2_a34_provisional_support_increment = 0
q1_v2_a34_measurement_comparable_increment = 0
q1_v2_a34_corrected_model_ready_increment = 0
q1_v2_a34_holdout_increment = 0
q1_v2_source_gate_snapshot = CURRENT_SOURCE_GATE_STATUS_V2_1_A34_FAILED_20260824.json_sha256_961eb6f6cb3e216c66ac0620d3edb0eaccc10c646badc753a846b3cb64e89781_support_4_comparable_3_model_ready_0_holdout_0
q1_v2_legacy_first_recorded_qualified_development_families = 3
q1_v2_legacy_first_recorded_qualified_internal_holdout_families = 1
q1_v2_interval_support_qualified_development_families = 4
q1_v2_interval_analysis_eligible_comparable_development_families = 3
q1_v2_a4_interval_recertified_internal_holdout_families = 0
q1_v2_nasa = failed_7_at_risk_3_events
q1_v2_michigan = passed_A5_interval_40_at_risk_40_events_post_result_mechanical_development_only
q1_v2_stanford_41 = representation_gate_failed_no_numeric_access_181_candidate_required
q1_v2_stanford_181_a14 = completed_6534047028_md5_3484565d_sha256_0b79cbec_legacy_partial_preserved_not_resumed_members_numeric_unseen_count_increment_0
q1_v2_stanford_181_a15 = effective_but_superseded_pre_execution_permission_validator_gap_run_id_not_reused
q1_v2_stanford_181_a16 = completed_181_files_181_unique_38_of_41_overlap_subset_gate_failed_no_payload_numeric_or_support_count_increment_0
q1_v2_stanford_181_a17 = completed_official_split_109_36_36_exact_181_match_three_A16_mismatches_all_reference_A16_failure_immutable_no_payload_numeric_or_support_count_increment_0
q1_v2_stanford_181_a18 = completed_split_firewall_and_first_party_landing_metadata_no_link_follow_count_increment_0
q1_v2_stanford_181_a19 = failed_unique_DOI_link_assumption_no_publication_body_or_scientific_increment
q1_v2_stanford_181_a20 = completed_three_external_HTML_candidates_sciencedirect_TRI_403_186_to_181_unresolved_processed_selected_cohort
q1_v2_stanford_181_a21 = completed_181_of_181_token_opcode_inventory_only_internal_pass_label_has_no_current_schema_or_safety_force
q1_v2_stanford_181_a22 = completed_181_of_181_pathless_inventory_six_unknown_key_hashes_all_members_schema_failed_or_blocked
q1_v2_stanford_181_a23 = completed_181_of_181_root_cycle_structure_satisfied_protocol_entry_role_omission_blocked_reconstruction_inventory_only
q1_v2_stanford_181_a24 = retired_without_execution_known_protocol_entry_role_omission_run_id_not_reused
q1_v2_stanford_181_a25 = completed_181_of_181_internal_pass_but_ID_based_role_router_alias_proof_gap_static_only
q1_v2_stanford_181_a26 = completed_181_of_181_edge_path_roles_cross_role_alias_zero_no_reconstruction_calls_static_only_not_science
q1_v2_sdu_a1 = execution_failed_identity_contract_scientific_gate_not_evaluable_no_retry
q1_v2_sdu_identity_a5 = completed_86_unique_Battery_ID_81_filename_mismatches_outcome_free
q1_v2_sdu_a6_a2 = execution_failed_ordinal_21_global_Test_Time_contract_scientific_gate_not_evaluable_no_retry
q1_v2_sdu_a6_postclose_structure = completed_86_identity_constant_29_members_59_Test_Time_resets_0_Cycle_Index_resets_no_endpoint_access
q1_v2_sdu_a8_a3 = completed_operational_routine_capacity_support_66_at_risk_66_events_43_recoveries_measurement_comparability_pending
q1_v2_sdu_a8_postclose_construct = completed_49181_cycles_12667_A8_RPT_only_1_capacity_step_RPT_35620_unresolved_comparability_not_established
q1_v2_sdu_primary_schedule_audit = completed_post_result_86_cells_16_protocols_49181_cycles_common_modulo1_but_frozen_gate_failed_protocol14_share_0_200694_A9_not_created
q1_v2_matr_a6_a1 = completed_passed_support_counted_one_development_endpoint_sensitive_43_83_127_events
q1_v2_isu_a6_a1 = completed_diagnostic_not_counted_primary_1_crossing_landmark_ambiguous_forward_correction_required
q1_v2_isu_a7_a1 = completed_post_result_forward_correction_242_at_risk_202_events_40_right_censored_0_retained_crossing_counted_seen_development
q1_v2_xjtu_a4_a1 = completed_54_cell_exclusion_sensitivity_0_at_risk_0_events_failed_support_gate
q1_v2_xjtu_a5_a2 = completed_55_cell_itt_0_at_risk_0_events_failed_support_pre_known_upper_bound_1_holdout_increment_0
q1_v2_rwth_a9_bytes = acquired_5444154862_sha256_fec386d79321f4d3_no_member_or_numeric_access
q1_v2_rwth_a10_a1 = failed_ZIP64_sentinel_parser_order_preserved_no_scientific_increment
q1_v2_rwth_a11_a2 = completed_byte_identity_and_ZIP64_fixed_structure_only_2_names_not_decoded_0_holdout_increment
q1_v2_farasis_a12_a1 = completed_raw_byte_custody_8988222015_sha256_12f5dbbc4c00196c_no_member_numeric_or_count_increment
q1_v2_farasis_a13_a1 = completed_123_Parquet_17_directories_safe_bounds_aggregate_only_payload_footer_rows_numeric_support_unseen_count_increment_0
new_method_training = no_go_until_q1_v2_a4_four_interval_development_plus_two_interval_internal_holdout_gate
```

## 2. 已完成的正式证据

### Q1 V2 科学整改状态

- 当前有效协议已前向推进到 V2.1 A34，effective SHA-256
  `eb383af6f0b29304e9ca12912d45e4ade248919584bb141e15ff7db6553326f9`；A15 因执行权限集合
  校验不完整而在首次成员访问前被取代，A16 精确锁定 allowed reads、allowed aggregate outputs、
  forbidden operations 及三者互斥。A16/A1 已完成且未打开 payload：181 个唯一 `.pkl` 计数子门满足，
  但旧 41-wrapper 只有 38 个匿名标识直接重合，因此冻结的集合嵌套门失败。A17 在看到该结果后
  前向冻结，只读取两个固定 BatteryLife 第三方代码元数据资源；其 109/36/36 split 共 181 个匿名身份与新包装完全一致，
  且 A16 的 3 个不重合项均为 reference 类。该机制解释不改变 A16 失败。A18 将第三方 split 锁为
  provenance only；A19 失败与 A20 的 403/未解析结果完整保留，186→181 仍未建立非结局排除规则。
  A21 的真实扫描已完成但已前向降级为 token/opcode inventory；A22 也已完成且因丢失父子路径而仅作
  pathless mapping-key/reconstruction inventory，其字段门被 6 类匿名未知键阻断。A23 在 A22 最终结果前锁定
  root 与 cycle-record 的分层结构合同，并已完成 181/181；所有 root/cycle 结构要求满足，但遗漏 protocol-entry
  角色，故其最终门仍 blocked。A24 又在 A23 最终结果前锁定逐重构调用点 provenance，但因继承该角色遗漏而
  在首次执行前退役。A25 在 A23 最终聚合前用既有 HUST schema 和匿名哈希对照前向加入 charge/discharge
  protocol-entry 角色并继承 A24 逐调用点逻辑；A25/A1 随后完成 181/181，内部静态门通过，但其
  container-ID 路由无法识别 protocol list/entry 经辅助路径的别名。该反例在 A25 最终聚合前已见，
  因而 A26 前向改为逐边路径角色并禁止模块全局 callback 变更；A26/A1 已原子完成 181/181，冻结静态门通过，
  但没有读取数值或建立来源支持。A27 曾在 A26
  最终结果前固定非执行数值解释、181-cell ITT、端点隔离和 p100 左截断，但协议审查发现支持/可比计数冲突与
  5/10 主参考不足，故未执行即退役。A28 前向改为支持通过最多 +1 暂定支持、可比 +0，主参考 10/10，并锁定
  数值 QC、逐源逐变体重认证与前缀泄漏攻击测试。A29 在任何 Stanford 数值读取前又前向锁定互斥流程优先级、
  两条守恒等式和 `already_spent_cycles` 仅作聚合诊断的处理后序列坐标语义；A30 随后仅修正 A27 的错误归档路径，
  绑定 A14/A26 已核验的保管字节身份。A30 启动后、任何来源级聚合出现前，代码审查确认全序列 QC 可让
  位置 101 以后信息改变位置 1–100 前缀的入组资格；A31 因而前向将前缀资格限定为固定身份和位置 1–100，
  并把 A30 前缀永久降为诊断性。但 A31 实现随后被合成反例证明仍把全序列非 mapping 计数用于前缀前门，
  因而位置 101 以后改成 `None`、标量或 list 仍可击穿声明。A32 在 A31 真实执行前前向改成逐位置元素类型
  解释器；A31 run ID 未执行、不复用。A28/A29 run ID 也未执行并退役。A30 随后原子完成，181/181 均在
  全序列语义 QC 失败，0 行前缀永久只作诊断；这不是事件数为 0 的物理结果。A32/A1 的首次入口在
  `main()` 前因 `ModuleNotFoundError: scripts` 终止，未读取归档且科学门不可评价。失败证据永久保留，同一 run ID
  不重试。A33 以新 run ID 前向修复为模块入口，但其运行中断且科学门未评价；A34 随后以新 run ID 机械恢复并自然关闭。A34/A1 已发布计算失败终态；科学支持门未评价，支持、可比、模型就绪与留出增量均为 0。该结果不是电芯无事件、来源无效或模型性能结论。A12 已完成 Farasis
  一手 8,988,222,015-byte 原始归档的精确字节保管，A13 只增加受限的聚合成员结构审计；
  123 个 Parquet payload、footer/schema/rows、数值与资格仍未读取，来源增量为 0。科学来源计数已由新的 A34 终态 source-gate 快照 `CURRENT_SOURCE_GATE_STATUS_V2_1_A34_FAILED_20260824.json`（SHA-256 `961eb6f6cb3e216c66ac0620d3edb0eaccc10c646badc753a846b3cb64e89781`）前向接管；支持数与可比/模型就绪数仍分开管理。
  A7 明确是看过
  MATR/ISU A6 端点结果和 ISU 风险集缺陷后的 post-result forward correction，不是预注册。父级 A4 在 XJTU/SDU
  数值成员和任何 V2 预测打开前，把主终点从 inspection-dependent first-recorded L80 改为
  区间删失穿越：事件似然为 `S(L)-S(R)`，右删失似然为 `S(L)`；鉴于 Michigan/MATR 的恢复
  与阈值敏感性，当前正式措辞是“按冻结观测规则定义的容量阈值穿越区间”，不声称等同潜在
  单调物理退化首次越线。旧精确事件实现锁保留为操作性敏感性，不被删除或倒签。
- A4 同时冻结了 15-family 封闭来源注册表、最多 8 个前瞻 family 尝试、剩余数值资格顺序、
  measurement/coordinate class、巡检频率稀疏化、leave-one-measurement-class 和三类 IPCW
  source-shift 敏感性。A5 在 XJTU A4/A1 聚合结果打开前把 55-cell 原始队列设为 ITT 主队列，
  把 54-cell 代理暴露排除降为敏感性，并冻结持续性确认及 79%/81% 阈值敏感性。旧 3+1
  只证明旧门；Michigan、MATR 与 A7 修正后的 ISU 构成 3 个暂时 analysis-eligible 来源。
  A8 的 SDU routine-capacity 操作端点另通过支持数量门，使 support-qualified 计数为 4+0；但其
  测量构念可比性尚未通过，所以不开放训练。ISU A6 原始支持计数继续仅作诊断，只有 A7
  守恒转换后的 seen-development 记录计数。

- 冻结协议：`q1_protocol_v2/PROTOCOL_V2_0_20260823.json`，基础 bundle SHA-256
  `14ebc607c588bf18839ae0289d47db329eb8c9ffe2697a4cb27bde240a725b57`；A1–A3
  分别保留 prior exposure、更换来源顺序和 Michigan 表示交叉表修订的真实时序。
- NASA ordinary ageing：34 个物理电芯、p100 仅 7 个 at-risk、3 个 observed L80，未过
  预先冻结的 25/25 门；九个 campaign 不能拆成九个来源，门槛未降低。
- Michigan formation：40 个电芯均保留 BatteryLife v11 已发布的存储循环坐标；A5 p100
  区间重认证为 40 个 at-risk、40 个 interval L80，过 25/25 门。该重认证发生在旧结果已见之后，
  只能称 post-result mechanical development recertification；该坐标不冒充 untouched raw
  Maccor operation count，且所有 formation/temperature subgroup 仍只算一个 Michigan family。
  首次下穿后恢复率为 15%–20%；配对审计显示 persistence-80 的首个区间未移动，而 79%/81%
  阈值分别令 40/40 端点后移/前移，因此相同事件总数不等于端点稳健。
- MATR：A6 post-result mechanical development recertification 保留全部 135 个本地冻结电芯，
  primary80 为 134 at risk、83 interval events、51 right-censored，过 25/25 数量门并计作 1 个
  development family。persistence80 与 threshold79 各只有 43 个事件，threshold81 为 127 个；
  81% 下 44/134 有首次下穿后恢复。结论只能是 `support adequate but endpoint-sensitive`，不能称
  robust，也不能用敏感性结果反向选模型或端点。
- ISU-ILCC：A6 稀疏 RPT 开发重认证完成 251 对成员流式读取，脚本原始 primary 聚合为
  243 at risk、203 interval events、40 right-censored，事件区间中位宽度 135 cycles。但该实现允许
  `L < 100 < R` 的电芯进入 p100 风险集；在最终聚合出现前已决定不采纳其支持计数。关闭后
  只读审计发现 primary80/threshold79 各 1 个、threshold81 2 个跨地标歧义记录；primary 的诊断性
  确认计数为 242/202。A7 已在结果后前向冻结，并只从哈希锁定的 A6 开发端点做确定性转换：
  251 行流量守恒，primary 修正为 242/202/40，保留 `L < 100 < R` 为 0。它现在只计作一个
  seen development family；不能称预注册、独立确认或模型性能。
- 当前旧规则机器核对：3 个 development families（MATR、ISU-ILCC、Michigan）和 1 个
  process-sealed internal holdout with aggregate qualification exposure（Tongji）。它们必须
  完成 A4 区间 schema 重认证才重新计数；训练和评分仍关闭。
- Stanford 41-member 处理包只通过了字节、中央目录和单成员静态 Pickle 指令审计；没有
  反序列化或数值读取。由于它是未闭合的 41/186 子集且可能存在 outcome-selected
  排除，它在表示层即失败，不计数；181-cell 完整表示保留为后续开发候选。
  A14 已在新传输前冻结 181-cell `Stanford_2.zip` 的精确字节合同，并完成独立的新鲜下载：
  6,534,047,028 bytes，MD5 `3484565dc7c1dd2baa3df02352bbe8a5`，SHA-256
  `0b79cbec6b28adebb0511df60f28cc8e9bf88eb13101cd660a744112de1e2548`。已有 5,890,048-byte `.part`
  仍只作历史中断片段原样保留，未被续传、拼接或作为 A14 种子。181-wrapper 成员名只在受限进程内
  解码且未导出；A21 已按冻结顺序完成 opcode 扫描，但不执行重构、不解释或输出数值。由于其
  parser 不能证明字符串处于 mapping-key 位置，且把普通重构 opcode 混作同一失败门，A21 结果已前向限定为
  token/opcode inventory；A22 只能证明无路径 mapping key。A23 已证明 181/181 的 root/cycle 层级要求满足，
  但漏建 charge/discharge protocol-entry 角色，所以不得把该 false failure 解释成 Stanford 数据异常；A24 因继承此
  缺陷未执行。A25 以预先存在的 8 字段协议 entry 词表完成 181/181，但其通过只表示 ID-based
  路由未报错，不能证明不存在 cross-role alias。A26 已在 A25 最终结果前冻结，按父容器、当前键、
  子容器的边分配角色，并以显式 callback/本地解释器消除全局副作用；A26/A1 已完成 181/181，静态门通过且
  没有 cross-role alias，但未读取标量数值。A27 又在 A26 最终结果前
  锁定数值语义、181-cell ITT、前缀/端点分离和“p100 前同一端点从未越线”的左截断条件，但因计数与参考窗缺陷未执行即退役。
  A28 在仍未见 A26 最终结果和任何 Stanford 数值时修正为支持 +1/可比 +0、主参考 10/10，并加入时间/容量/单位 QC；
  A29 在 A26 关闭后、任何数值前补正互斥流量与处理后序列坐标；A30 又在实现前把归档路径绑定到
  A14/A26 已核验字节。A28/A29 均未执行；A30 实现锁 SHA-256 为
  `1d58ada1f68b6ea77f29ee98ab2cb786151b3194c7b75c40af1aa0c2e4777a77`，63 项定向测试与 Ruff
  已通过。A30/A1 已于 2026-08-24 13:12:21 开始并在 14:25:56 原子完成；其后发现的选择泄漏没有倒改或终止运行，
  且其 0 行前缀永久禁止进入模型清单。A31 已在来源级聚合和 `COMPLETE` 出现前冻结，随后因
  后缀元素类型反例在真实执行前退役；A32 又在 A30 仅显示 120/181 匿名进度时前向冻结，但 A32/A1 在
  `main()` 前机械失败。A33 已中断且没有完成结果；A34 的正式终态已经过验真。A34/A1 已发布计算失败终态；科学支持门未评价，支持、可比、模型就绪与留出增量均为 0。该结果不是电芯无事件、来源无效或模型性能结论。匿名中间序号进度本身从不增加科学证据等级。
  A21–A26 都不执行反序列化或读取数值。
  A15 已在执行前被 A16 取代；A16 的匿名结果为 181/181 唯一，但 41-reference 仅 38/41 重合，
  所以组合表示门失败。A17 的公开交叉核验现已说明固定 BatteryLife 第三方处理列表与新包装完全一致，旧包装的 3 个差异
  全为 reference 类；这只能解释表示版本机制，不能把 A16 改写为通过。该失败不能写成无退化/无事件，
  186→181 五个缺失对象仍需 exclusion/selection 解释，41/181/186 始终只算一个 family。
- Farasis 123-cell RPT 小包先完成 schema/方法兼容性审计；随后 A12 完成一手 `raw_data.zip`
  字节保管，A13 在冻结实现下只输出 123 个 Parquet 文件、17 个目录及路径/压缩边界聚合。
  个体成员名未导出，payload、Parquet footer/schema/rows 与数值未读，CRC 未验证。RPT period 随 cell type
  改变，论文自身在 EFC50 使用插值；在 V2 exact-p100/no-interpolation 规则下不能直接计数，支持数量门
  即使未来通过也不自动建立测量可比性。含作者寿命标签的 `number_relationship.xlsx` 未打开、继续禁用。
- SDU first-party primary-use A1 在首个成员的身份断言处停止：`1.csv` 的首行
  `Battery_ID=9` 与文件名导出编号 1 不一致。该运行执行失败、科学门不可评价、没有端点
  计数；同一 run ID 不重试。A5 outcome-free 交叉表随后证明 86 个成员对应 86 个唯一
  Battery_ID、无重复，只有 5 个文件名相等而 81 个不相等；16 个 Protocol_ID 始终只算一个
  SDU family。A6 在新 run ID 下以 Battery_ID 为物理键、要求完整文件身份恒定，但在第 21 个
  成员的全局 `Test_Time(s)` 单调合同处执行失败，未产生 86-cell 端点聚合或支持计数；A6
  同样不重试、来源增量 0。其后另行冻结的非端点四列结构审计完成 86/86 完整文件检查：身份均
  与交叉表一致，29 个文件共有 59 个 `Test_Time(s)` 回退边界，`Cycle_Index` 回退为 0。它只说明
  A6 的表示合同不适合多阶段时钟重置，不是 A6 的补跑、不是 L80/25-25 支持，也不把 SDU
  冒充为科学无效。A8 随后在容量再次访问前冻结原始行序、非递减 `Cycle_Index`、同循环容量
  最大值和全负电流均值规则，并以新 run ID 完成 86-cell 开发资格：primary 为 66/66/0，四个
  端点均过 25/25，29 个文件/59 次 Test_Time 回退与结构审计一致。该结果只证明 routine-capacity
  操作端点支持数量充分；43/66 首次下穿后恢复，且容量值与测量分类电流可能来自不同阶段，
  因此 measurement-comparability 暂为 pending，不得称 SOH/L80 可比、稳健或模型证据。
  关闭后的哈希锁定构念审计进一步汇总 49,181 个合格循环：A8 均值法标为 36,514 routine、
  12,667 RPT，而容量最大值所属 Step 仅 1 个仍标为 RPT、13,560 个为 routine、35,620 个
  unresolved；9,918 个循环有冻结定义下的混合负电流平台。由于容量关联 Step 对照本身也有
  72.4% unresolved，它不是替代端点；但这些结果足以说明 A8 分类尚不能建立跨来源测量同构。
  因而 A8 的支持数量结果永久保留，SDU 当前分析贡献为 0，任何 RPT-primary 或 protocol-conditioned
  新定义必须另立带日期的 post-result 前向协议。其后冻结的 primary-use schedule audit 未把官方
  second-life `%5==1`/Step-15 规则直接套到 primary-use，而是重新汇总本地结构：9,905 个带终值容量的
  Step-15 循环全部位于 modulo 1；12,667 个 A8 RPT 电流带循环中只有 9,903 个与其重合。冻结门仍失败，
  因为 protocol 14 的 3,458 个循环全部落入该电流带并近乎均分到五个余数，主余数占比和绑定率均为
  约 0.201。这证明 protocol-current confounding，而不是结果后“救回”端点的许可；SDU A9 端点未创建，SDU 继续
  作为 measurement-diagnostic family，分析贡献仍为 0。
- RWTH 一手 `Rawdata.zip` 已按 A9 进入隔离保管；下载浏览器没有暴露 HTTP 状态、Content-Length、
  Content-Type、ETag 或 Last-Modified，因此这些字段明确记为 unknown，不作推断。A10/A1 在完成字节
  核对后因旧校验器把 ZIP64 传统 EOCD 的 `65535/4294967295` 哨兵提前判成多卷而失败；失败目录不覆盖、
  不复用 run ID。关闭后只读固定字段诊断显示 ZIP64 locator 为 disk 0 / disk_count 1。A11 在新实现前
  冻结机械修正规则，并以新 A11/A2 验证 SHA-256、ZIP64 locator/EOCD 和 213-byte 中央目录固定结构；
  中央目录条目数为 2，但未解码名称。该结果只把状态从 `bytes acquired` 提升为
  `validated byte custody`，不验证成员 CRC/本地头，不产生资格、模型或留出证据。A10 还前向纠正了
  A9 的不当顺序：RWTH 资格聚合必须晚于第四个可比开发来源和完整 development-only 模型锁；RWTH
  角色不可改为 development。
- XJTU first-party A4/A1 已按冻结规则处理 54 个未暴露成员并保留 1 个保管排除项；严格
  observed-test-capacity/exact-p100 合同产生 0 at-risk/0 interval events。A5 在此聚合结果打开前
  恢复原始 55-cell ITT 队列；A4 关闭后可知 A5 at-risk 上界至多为 1，故 A5/A2 的自然完成只作
  ITT/保管/端点敏感性闭环。正式结果在四个冻结端点下均为 0/0、科学门失败、来源增量 0；
  关闭后最小聚合原因审计表明 55/55 均因合格早期参考容量观测少于 5 而在结构/测量层失败，
  不是 endpoint-dependent not-at-risk，也不说明真实物理事件为零。同一运行不得重试。
- 当前唯一权威动态门见 `q1_v2_outputs/CURRENT_SOURCE_GATE_STATUS_V2_1_A8_R2_20260824.json`；
  `q1_v2_outputs/SOURCE_GATE_CURRENT_POINTER.json` 原子绑定该 JSON/MD。V2.0 状态与其 receipts
  以及 A5/A6 旧当前快照仅保留为 historical / superseded，不能再据其旧计数开启训练。
- 来源运输规划原输出覆盖 128 个 5/8/10/20-family 重尾、偏态、罕见伤害、异方差和多重比较
  情景，另有 32 个嵌套选择情景；原 manifest SHA-256 为
  `b9e6dfdb7ad1ce37813ad2b6943a5bdb1023a7cb202b60835047b5e00b1ef07c`。A5 前向扩展另加
  64 个 30/40-family 情景，manifest SHA-256 为
  `8a1da2e9b65cf53ab773be51cd2daa0d9ba08803897fbf124d532e17e5302d0b`，合计 192 个 transport
  情景；旧 128 场景未覆盖。它们均不读取电池行，只用于说明 7–8 个来源是工作流/复现目标，
  并不自动产生精确的未来来源总体推断。
- A4 之前的精确 first-recorded 评价机械实现已在任何 V2 模型预测前锁定：右删失离散时间
  log loss、development-only 反向 Kaplan–Meier IPCW、Uno C、固定时点校准截距/斜率及失败关闭规则
  共通过 15 项针对性测试；implementation-lock bundle SHA-256 为
  `5d0ca8bb088be2619dc33c5c152ffabaf35ebac24e17e3885ce574551436f27b`。
  该锁现作为 A4/A5 的操作性 first-recorded 敏感性实现保留。区间主损失已另行锁定，
  bundle SHA-256 为 `d55e490c90948c9e14abdde3ea27ff7857a3d82b208a0c06c77fa5c06c4faa55`；
  它不开放来源门、不授权训练或留出评分，也不是完整预注册。

### V1 两来源探索性证据

固定事实一致性表：

| 项目 | 权威值 |
|---|---|
| development source-family 数 | 2（MATR、ISU-ILCC） |
| MATR chemistry | LFP/graphite |
| ISU-ILCC chemistry | NMC/graphite |
| 正式七类候选 | source observed-event median、Ridge、Elastic Net、Random Forest、Histogram Gradient Boosting、Gaussian Process、log-normal AFT |
| 不在正式 V1 网格 | Weibull AFT、LSTM、TCN、CyclePatch |

该表只固定名称与数量，不表示七类都是强基线，也不表示两种 chemistry 的差异可以与来源
效应分开识别。

- 数据角色：MATR 与 ISU 是两个 development source families；Tongji 的规范角色是“带聚合
  资格暴露、逐电芯标签对建模路径不可访问的同项目过程封存内部留出”。三者跨化学体系，
  只有 MATR 是 LFP；Tongji 不是外部、盲法或完全未触碰验证。
- 正式 development LODO：2 families × p50/p100 × 5 seeds 的主评价已完成。
- H1：20/20 主单元联合风险分数恒定，Spearman 排序不可识别；状态为 `not_estimable`、`supported=false`。
- H2：p50 联合与非随机单项打平；p100 联合相对 uncertainty-only 的 AURC 点差为 +0.0283、80% 风险点差为 +0.0458，后者配对 bootstrap 95% 区间为 `[+0.0107,+0.0850]`，正值表示联合更差。
- 可识别性警告：p50 的 83 个观察事件中 `risk_score_tie_count=82`；源阈值在若干单元产生 0% 或 100% 接受率。
- 区间警告：名义 90% 区间的 development 经验覆盖约为 p50 0.6275、p100 0.5255。
- 第 13 周：152,000 行冻结目标前缀扰动预测完成。只能表述为“冻结小扰动下平均指标变化较小”，不能表述为模型可靠或稳健成功。
- A1/A2 失败、V6–V8 修订和回执永久保留。
- 第 16 周六张 development 核心图的当前投稿候选已形成 V4 A1：18 个 PNG/SVG/PDF、8 份图表数据；图 1 边界文字和图 6 叠压已修复，图 3 显式标记 p50 不可识别并省略伪曲线，图 6 为非因果证据地图。六图均按原尺寸人工查看；独立临时目录重建 27/27 文件哈希一致；底层聚合数据未改变。
- 第 16 周 post-result 决策稳定性补充：700/700 比较单元 accepted-set Jaccard=1、翻转率=0，但 700/700 joint-risk 向量恒定，风险排序相关全部不可估；表面稳定来自固定哈希并列规则，不能证明可靠。
- 第 17 周：4,662 词英文 Methods/Results V0 与 37 项证据追溯 V1 已完成；数据计数、模型选择、H1/H2、区间和 700 单元稳定性的 9 组机器复核全部通过。
- 第 18 周：8,043 词完整英文论文 V1 已装配；Week 19 形成证据边界更严格的 V2，把标题/摘要改为 two-source development audit，并把 bootstrap 限定为两个已观察 campaign 内的条件电芯重采样。Week 20 的 V3 把六图按首次出现顺序接入正文并补齐独立可读图注；机器审计 16/16 通过，删除图 1 图注的内置负对照会失败。
- 第 19 周历史候选：补充材料、复现说明、图表证据映射、失败关闭发布政策和 192 文件清单已完成，审计 14/14。Week 20 复现候选 V2 改为逐文件/锁定集合成员契约，纳入正文 V3、竞品矩阵和图 V4，并对 48 个结构化/文本文件执行真实内容扫描；当前 171 个候选成员。209 个早周期/选择性回归测试通过（1 条非失败 Gaussian Process 收敛警告）。候选尚未发布、无 DOI，也未声称已完成独立干净克隆端到端原始数据重算。
- 第 20 周：直接竞品矩阵、JCR Q1 投稿就绪度/整改路线和面向新手的第 1–20 周结题学习
  总报告已完成；开题与中期报告也已按通用正式结构完成 R4R1 DOCX/PDF。开题/中期均显著
  标注为 2026-08-24 回顾性重建、非同期提交且不倒签，不能冒充当时提交记录。三份正式
  文档均有独立哈希、结构与页面 QA；结论仍为当前证据 No-Go，文档完成不替代新增来源、
  删失感知主评价和强基线。
- 第 20 周前瞻来源级设计：60 个模拟情景只用于解释未来独立来源数与区间宽度/检验能力的关系。A1 GUI 后端失败、A2 矢量元数据非确定性、A3 修复后 6/6 文件重建哈希一致，三次尝试均保留。它没有读取任何电池行或 Tongji，也不提高当前证据等级。
- 期刊核验：JES 官网列 SCIE，Energy and AI 官网当前列 ESCI；当前科学证据仍未达到低风险 JCR Q1 投稿水平。

主要机器证据：

- `authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/lodo_v1/lodo_manifest.json`
- `authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/analysis_v3/h1_report.json`
- `authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/analysis_v3/h2_development_report.json`
- `authorized_runs/USER_EXPLICIT_TRAIN_AUTHORIZATION_20260823_064022Z/formal_development_v0/robustness_v1/robustness_report.json`
- `FORMAL_ROBUSTNESS_ATTEMPT_20260823_A1.md`
- `FORMAL_ROBUSTNESS_ATTEMPT_20260823_A2.md`
- `week16_outputs/decision_stability_v1_a2/decision_stability_report.json`
- `week16_outputs/core_figures_v4_a1/figure_manifest.json`
- `WEEK16_CORE_FIGURES_V4_QA_20260823.md`
- `manuscript/LIFETWIN_MANUSCRIPT_METHODS_RESULTS_V0_20260823.md`
- `manuscript/WEEK17_EVIDENCE_TRACEABILITY_V1_20260823.md`
- `manuscript/WEEK17_COMPLETION_AND_VALIDATION_20260823.md`
- `manuscript/LIFETWIN_FULL_MANUSCRIPT_V3_20260823.md`
- `manuscript/LIFETWIN_SUPPLEMENTARY_INFORMATION_V0_20260823.md`
- `manuscript/WEEK19_COMPLETION_AND_VALIDATION_20260823.md`
- `manuscript/DIRECT_COMPETITOR_MATRIX_V1_20260823.csv`
- `manuscript/WEEK20_Q1_SUBMISSION_READINESS_20260823.md`
- `manuscript/WEEK20_COMPLETION_AND_VALIDATION_20260823.md`
- `LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md`
- `week20_outputs/manuscript_audit_v2_a1.json`
- `../../deliverables/research/LifeTwin_20周科研项目结题与学习报告_V5R1_20260824.docx`
- `../../deliverables/research/LifeTwin_20周科研项目结题与学习报告_V5R1_20260824.pdf`
- `../../deliverables/research/LifeTwin_20周科研项目结题与学习报告_V5R1_20260824_VALIDATION.md`
- `formal_reports/LIFETWIN_FORMAL_OPENING_REPORT_RETROSPECTIVE_RECONSTRUCTION_R4_20260824.md`
- `../../deliverables/research/LifeTwin_科研项目开题报告_回顾性重建稿_R4R1_20260824.docx`
- `../../deliverables/research/LifeTwin_科研项目开题报告_回顾性重建稿_R4R1_20260824.pdf`
- `../../deliverables/research/LifeTwin_科研项目开题报告_回顾性重建稿_R4R1_20260824_VALIDATION.md`
- `formal_reports/LIFETWIN_FORMAL_MIDTERM_REPORT_RETROSPECTIVE_RECONSTRUCTION_R4_20260824.md`
- `../../deliverables/research/LifeTwin_科研项目中期报告_回顾性重建稿_R4R1_20260824.docx`
- `../../deliverables/research/LifeTwin_科研项目中期报告_回顾性重建稿_R4R1_20260824.pdf`
- `../../deliverables/research/LifeTwin_科研项目中期报告_回顾性重建稿_R4R1_20260824_VALIDATION.md`
- `CURRENT_FORMAL_REPORTS_POINTER.json`
- `FINAL_DELIVERABLES_INDEX_V2_20260824.md`
- `reproducibility/PAPER_RELEASE_POLICY_V2_20260823.json`
- `reproducibility/PUBLIC_REPRODUCIBILITY_README_V0_20260823.md`
- `week19_outputs/reproducibility_manifest_v1_a1/manuscript_audit.json`
- `week20_outputs/reproducibility_manifest_v2_a6/paper_release_candidate_manifest.json`
- `PROSPECTIVE_SOURCE_LEVEL_ESTIMAND_AND_PRECISION_V0_20260823.md`
- `week20_outputs/source_level_precision_v1_a3/source_level_precision_manifest.json`
- `SOURCE_TRANSPORT_PLANNING_REPORT_V2_20260823.md`
- `q1_v2_outputs/source_transport_planning_v2_a1/source_transport_planning_manifest.json`
- `q1_v2_outputs/stanford_41_compatibility_audit_v2_a1/compatibility_audit.json`
- `q1_protocol_v2/SURVIVAL_EVALUATION_IMPLEMENTATION_LOCK_V2_0_RECEIPT.json`
- `q1_protocol_v2/PROTOCOL_V2_1_AMENDMENT_A4_RECEIPT.json`
- `q1_protocol_v2/PROTOCOL_V2_1_A4_EFFECTIVE_MANIFEST.json`
- `manuscript/WEEK18_JOURNAL_POSITIONING_20260823.md`
- `manuscript/WEEK18_COMPLETION_AND_VALIDATION_20260823.md`

## 3. 当前不能越过的边界

1. 不打开 Tongji outcome-free 模型输入，不读取逐电芯真值，不执行评分，不生成当前配置的正式预测 commitment。
2. 不把 development 负证据称为 Tongji 外部确认；也不把 Tongji 包已经存在称为“已经测过”。
3. V1 主点评价仍是 observed-L80 complete cases，且
   `right_censored_rows_point_scored=false`；不得事后称其已解决右删失。V2 已锁定删失感知
   右删失二级指标；A4 又前向纠正了 first-recorded 事件的区间删失问题。在新区间损失完成
   实现锁、来源重认证、嵌套评价和留出结果前，只能称“协议已纠正、实现进行中”，不能称
   “删失与巡检偏差已由实证解决”。
4. H3 仍无独立 role-locked few-shot 目标，Tongji 不得切分复用。
5. 不改写本轮 p50/p100 冻结规则，不删除 A1/A2，不为得到好看结果修改阈值、seed 或成功条件。
6. 用户已授权项目行动，但当前停止是科学 fail-closed 决定，不是权限不足。

## 4. 协议修订血缘

- V6：**post-result amendment**。修订时已看见 H1 20/20 单元恒定和不可估计；尚未看见 Tongji 输入、真值或评分。它记录负结果并缩小主张，不是完整预注册。
- V7/V8：**mechanical pre-metric fixes**。修订时已知道 A1 会话中断、A2 分组键错误和冻结预测文件；尚未收到正式稳健性聚合指标，也未看见 Tongji。它们不是完整预注册。
- 当前论文不得笼统声称“全部实验完整预注册”；应逐项披露修订时已见与未见信息。

## 5. 论文当前主线

主线已转为：

> **泄漏受控的跨数据集选择性寿命预测失败模式与两来源探索性开发审计。**

当前最有价值的贡献是：

- 物理电芯身份与 source-family 边界下的泄漏审计；
- observed-L80/右删失资格和前缀未来信息隔离；
- 完整 family shift 下分数饱和、阈值全收/全拒、区间欠覆盖等失败模式；
- 负结果、失败尝试和协议修订可追踪的研究治理。

目标期刊定位：Journal of Energy Storage（JES）首选，Energy and AI 备选；投稿前重新核验当年中科院/JCR 分区和栏目适配。

## 6. 新协议的前置门

任何新的确认性评价前，必须先在尚未用于配置选择的新来源结果打开前冻结：

1. 冻结的 A7 执行门为至少 6 个独立 source families：至少 4 个区间重认证 development、
   至少 2 个 process-sealed internal holdouts；投稿目标为 7–8 个（优先 3 个 internal
   holdouts）。任何数量下限都不自动保证来源总体推断充分；
2. p100 为主要分析、p50 为次要分析；本轮旧规则保持原样；
3. 联合分数最小唯一值数、最大并列比例、源阈值实际接受率允许范围、拒绝率不得为 0/1；
4. 接受集 Jaccard、逐电芯决策翻转率、风险排序相关和逐 family 最坏变化；
5. 相对 random rejection 与 no-rejection 的最低增益，以及未过门时的回退/停止动作；
6. Severson `ΔQ(V)`、CyclePatch/BatteryLife、BatLiNet、跨域与生存基线；
7. 删失感知主要任务/指标，或把论文严格限定为完整随访样本上的诊断性基准；
8. 任何看过当前结果后提出的新表示、分数或阈值使用新的协议版本；
9. 以独立 source family 为外层统计单位，按预期 family 间异质性冻结 estimand、精度目标和来源数敏感性设计。

## 7. 当前允许继续的工作

- 第 16 周：六张核心图 V4 A1 和 post-result 决策稳定性补充已完成；后续只做期刊格式需要的无数值版式调整；
- 第 17–18 周英文主体完成，Week 20 六图整合后的全文 V3 已通过 16/16 机器审计；
- 第 19–20 周：复现候选 V2、引用/数字/图表审计、补充材料、来源级精度敏感性和开题—中期—结题正式交付链已完成；开题/中期是回顾性重建，候选包仍未自动发布；
- V2.1 A34 已形成正式终态；下一阶段继续做许可、身份、端点资格、测量构造、强基线可执行性和结果前统计设计；达到 4 个测量可比开发来源 + 2 个 process-sealed internal holdout 的冻结门前不启动正式模型选择；
- 数据侧仅做许可、身份、资格、prior-exposure 与候选 source-family 的结果前审计；
- 所有上述工作均不得读取 Tongji 模型输入、真值或评分结果。

面向新手的完整说明见 `LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md`；三阶段正式
交付的当前机器指针见 `CURRENT_FORMAL_REPORTS_POINTER.json`，总导航见
`FINAL_DELIVERABLES_INDEX_V2_20260824.md`。

工作树分层与不删除清单见 `WORKTREE_INVENTORY_AND_ARCHIVE_PLAN_20260823.md`。

第 16 周旧图组中文解读见 `WEEK16_CORE_FIGURES_REPORT_20260823.md`；当前 V4 视觉复核见 `WEEK16_CORE_FIGURES_V4_QA_20260823.md`。
