# LifeTwin 科研项目｜最终交付与学习索引 V2

生成日期：2026-08-24  
索引属性：当前正式交付导航；不替代 `CURRENT_STATUS.md` 的实时科学状态  
当前结论：**20 周阶段产物已形成；JCR Q1 科学门仍未通过**

## 1. 先看清两个不同的“完成”

| 维度 | 当前状态 | 含义 |
|---|---|---|
| 阶段产物 | 已完成 | 开题、中期、结题/学习报告、历史英文稿、六图、审计与复现候选均已有文件 |
| 当前 V2 科学证据 | 未完成 | 校正后模型就绪开发来源 0、区间内部留出 0、无 V2 删失感知模型或强基线结果 |
| JCR Q1 投稿 | No-Go | 文档可读、哈希或测试通过不能替代独立来源、删失主评价和一次性留出结果 |

截至本索引生成时，A34/A1 正在按锁定实现自然运行，最近公开匿名进度为 40/181；没有
最终聚合、`COMPLETE` 或科学门结论。A30 是诊断性字段/表示失败，A32 是主入口前失败，
A33 是运行中断，三者均不能包装成模型成功或 0 个事件。

## 2. 唯一权威入口

1. 实时科学状态：`CURRENT_STATUS.md`
2. 当前协议：`q1_protocol_v2/PROTOCOL_CURRENT_POINTER.json`
3. 当前研究运行状态：`q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json`
4. 开题—中期—结题正式交付链：`CURRENT_FORMAL_REPORTS_POINTER.json`  
   SHA-256：`90f9c3e57237358b7566c16fe2df70a1c0c5a14da2a40458f68a827161ffe5be`

旧文件中出现的“当前”“最终”“通过”若与上述入口冲突，一律视为历史阶段表述。

## 3. 开题—中期—结题三阶段正式交付

| 阶段 | 当前版本 | 时间属性 | 正式文件 | 页面 QA |
|---|---|---|---|---|
| 开题 | R4R1 | 2026-08-24 回顾性重建；非同期提交、不倒签 | `../../deliverables/research/LifeTwin_科研项目开题报告_回顾性重建稿_R4R1_20260824.docx` / `.pdf` | OpenXML 0 error；9 页 A4 全页复核 |
| 中期 | R4R1 | 2026-08-24 回顾性重建；非同期提交、不倒签 | `../../deliverables/research/LifeTwin_科研项目中期报告_回顾性重建稿_R4R1_20260824.docx` / `.pdf` | OpenXML 0 error；7 页 A4 全页复核 |
| 结题/学习 | V5R1 | V1 历史阶段结题教材；A33 启动边界快照，不是当前性能 | `../../deliverables/research/LifeTwin_20周科研项目结题与学习报告_V5R1_20260824.docx` / `.pdf` | OpenXML 0 error；62 页、六图、全页复核 |

### 3.1 开题报告指纹

- 内容源：`formal_reports/LIFETWIN_FORMAL_OPENING_REPORT_RETROSPECTIVE_RECONSTRUCTION_R4_20260824.md`  
  SHA-256：`23a6c53243036339dcdbde29b0fa47e7ce95cc7ea1c662d815d4c0a81a782c72`
- DOCX R4R1：`1063b2a638ccda4d843743bb1fbed9eb2c4eab4b4ea227885b7698d6e1e12e7b`
- PDF R4R1：`417efad8f325b21ce31bac3f209ddd05b48f05aad28ec188a990971992b75343`
- 验证：`../../deliverables/research/LifeTwin_科研项目开题报告_回顾性重建稿_R4R1_20260824_VALIDATION.md`  
  SHA-256：`bd09ad1393fa8e2fde847bab4540849a9a4c583d1c648c75c16b9f2aa7243cdb`

开题稿含 7 项直接竞品比较与 14 条参考文献；R4R1 已移除本机绝对用户路径。获得学校
真实模板后只能做版式映射，不能改变生成日期、研究时序和证据等级。

### 3.2 中期报告指纹

- 内容源：`formal_reports/LIFETWIN_FORMAL_MIDTERM_REPORT_RETROSPECTIVE_RECONSTRUCTION_R4_20260824.md`  
  SHA-256：`cc1a292bc16b0b856f2cb279620be1f3aa5cd439c8c07ec02097d74a7bef277b`
- DOCX R4R1：`fe85a87ada906fdf37aafea32190dddccc48fa66da3c112fcc2ea2ea41fba6ab`
- PDF R4R1：`b7b1a39a2431a9ef5093d97c4f6d08429a3ec5a86a28ba8b42976e977c9decec`
- 验证：`../../deliverables/research/LifeTwin_科研项目中期报告_回顾性重建稿_R4R1_20260824_VALIDATION.md`  
  SHA-256：`b59c3cc85fe46155648f7287acfc5af3da407f0bd3b53480c7c232307e617d7e`

中期稿保留了 V1 H1 不可估、H2 不支持、区间欠覆盖与伪稳定，不把失败审计改写成成功。

### 3.3 结题/学习报告指纹

- 内容源：`LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md`  
  SHA-256：`af6e2f8b06b60755d9cb17d98f177d2c1b8d1003af568bf471db1c91d092545e`
- DOCX V5R1：`2fb572601a7585897b2e0d96245ec764d72c813aff030d31c0274a3a60947c37`
- PDF V5R1：`972abaae11ce39c2ee02c14e98ac9c6bb4339edd9115ff52f4f20f860eb00e4a`
- 验证：`../../deliverables/research/LifeTwin_20周科研项目结题与学习报告_V5R1_20260824_VALIDATION.md`  
  SHA-256：`da567ea3e4660dd35f886cad00503f69044a26a3233ba3e3997e2a12e62af948`

这份报告适合新手系统学习，但主体六图与数字属于 `V1_HISTORICAL_EXPLORATORY`，不能
脱离页眉/图注传播为 A34/V2 当前性能。

## 4. 当前可以准确复述的科学结论

### 4.1 V1 历史探索结果

- 数据角色：MATR 与 ISU 两个开发来源；complete-case、first-recorded operational endpoint；
- H1：20/20 主单元联合风险分数恒定，风险排序不可识别，H1 不可估且不支持；
- H2：p100 联合分数相对 uncertainty-only 的 AURC 差值约 `+0.0283`，80% 风险差值约
  `+0.0458`，正值表示更差；
- 名义 90% 区间覆盖约 p50 `0.6275`、p100 `0.5255`，明显欠覆盖；
- 700/700 表面决策稳定来自恒定分数和固定哈希并列规则，是伪稳定而非可靠性。

这些数字只能称为 two-source historical exploratory development audit，不能外推为未来
来源总体、真实储能电站或海辰产品性能。

### 4.2 V2.1/A34 当前路线

- 目标已改为按冻结观测规则定义的容量阈值穿越区间，并保留右删失；
- Stanford A34 只是在做位置级前缀/后缀隔离与字段合同诊断；运行中间进度不是结果；
- 所有旧 helper 端点已降为待重认证；当前模型就绪开发来源为 0；
- 在 4 个测量构造可辩护的开发来源与 2 个过程封存内部留出达到冻结门前，不启动正式
  来源级模型选择和一次性评分。

## 5. Tongji 的规范边界

Tongji 只能称为：**有聚合资格暴露的同项目 process-sealed internal holdout candidate**。
个体模型输入、真值和评分仍关闭；它不是 external、blinded、untouched 或 independent
external validation。未来是否使用须服从冻结后的模型、评价和可见字段合同。

## 6. 论文、图表与复现候选

- 英文历史全文：`manuscript/LIFETWIN_FULL_MANUSCRIPT_V3_20260823.md`
- 补充材料：`manuscript/LIFETWIN_SUPPLEMENTARY_INFORMATION_V0_20260823.md`
- 六张历史开发图：`week16_outputs/core_figures_v4_a1/`
- 直接竞品矩阵：`manuscript/DIRECT_COMPETITOR_MATRIX_V1_20260823.csv`
- Q1 差距报告：`manuscript/WEEK20_Q1_SUBMISSION_READINESS_20260823.md`
- 复现候选政策：`reproducibility/PAPER_RELEASE_POLICY_V2_20260823.json`
- 本地候选清单：`week20_outputs/reproducibility_manifest_v2_a6/paper_release_candidate_manifest.json`

当前没有公开 DOI、冻结公开 revision 或从干净克隆重算原始数据到最终表图的独立证明。
英文 V3 是历史两来源稿，不是当前 A34/V2 投稿完成稿。

## 7. 历史版本与不覆盖原则

- 开题 R1–R4、中期 R1–R4 的 DOCX/PDF 保留为 superseded rendered artifacts；R4 Markdown
  仍是 R4R1 的哈希绑定内容源。R4 的 Word 封面曾含本机绝对路径，R4R1 已前向修复，旧文件不覆盖；
- 结题 V3、V4、V4R1、V4R2、V5 保留为历史快照；
- `FINAL_DELIVERABLES_INDEX_20260823.md` 是 V1 阶段索引，已 superseded；
- 所有失败、终止、修订和后验解释均保留真实时间顺序。

## 8. 新手推荐阅读顺序

1. 先读 V5R1 结题/学习报告第 1–6 节，理解 SOH、L80、右删失、LODO 与未来信息泄漏；
2. 再读开题 R4R1，理解研究问题、为什么按来源留出、为什么模型要能拒绝；
3. 读中期 R4R1，练习解释 H1 不可估、H2 不支持和“稳定地表现不佳”；
4. 回到 `CURRENT_STATUS.md`，区分 V1 历史数字与 A34/V2 当前证据；
5. 最后读英文 V3 与 Q1 差距报告，理解为什么现在仍不能直接投稿。

## 9. 下一科学工作

1. 让 A34 原样自然关闭并只按锁定字段合同解释；
2. 前向修复 optional temperature、charge/rest 零放电与 capacity-producing cycle 语义；
3. 完成 Michigan、MATR、ISU 的 p100 左截断/区间端点统一重认证；
4. 获得第 4 个测量可比开发来源与至少 2 个角色不可漂移的过程封存内部留出；
5. 冻结后运行来源级嵌套、删失感知模型、强基线、校准和风险—覆盖评价；
6. 只有真实科学门通过后，才生成当前 V2 投稿全文、最终复现包和投稿版结题报告。
