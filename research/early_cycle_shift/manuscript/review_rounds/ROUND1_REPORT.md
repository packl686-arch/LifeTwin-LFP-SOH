# 审稿报告（Round 1）— 独立新窗口审稿子代理原文归档

稿件：LIFETWIN_JES_A74R5_20260828（14 页）
审稿时间：2026-08-29；审稿人：全新上下文子代理（无项目先验，仅基于稿件与补充材料）
推荐意见：**Major revision**

---

## ① 论文摘要（审稿人自己的概括）

这篇论文研究的问题是：当不同电池老化测试数据源使用不同的测量节奏（dense BEEP summary、sparse RPT、processed cycle、session ordinal）和容量参考约定时，基于前 5 次容量检查的早期寿命**排序**（ranking）是否可跨源迁移，以及一个预测系统应当在何种证据条件下才允许"签发"（issue）一条排序预测。

方法上，作者将每颗电芯的阈值穿越表示为 observation-defined 的区间事件或右删失，仅当一对电芯的后期边界能**唯一强制排序**（interval-order identifiability）时才生成 pair label；用 4 个 development 家族（Farasis、MATR、Michigan、ISU，共 480 颗 at-risk 电芯、25,943 个 identifiable pairs）训练 family-equal pairwise logistic 模型，并与 direct position-5（第 5 个归一化容量）和 random forest 两个 in-house baseline 在同一 issued pair 集合上比较。签发需同时通过三道门：identifiability gate、source-support 与 confidence gate（margin τ=0.10，作者明确承认该值是看结果后选的）、prediction-before-truth commitment。

核心结果有三层。(1) **source-dependent reversal**：同一 frozen score 在 MATR 上大幅优于 direct position-5（accuracy +0.7871、AUC +0.8723），在 Farasis 上明显更差（−0.0571 / −0.1672），ISU 接近平手，Michigan 在 0.10 margin 下一对都无法签发。(2) 在 process-sealed internal holdout RWTH 上，accuracy 0.9536 与 direct 打平，AUC 仅高 0.0023（cell bootstrap 区间跨零），log loss 与 Brier 更差；作者冻结的机器结论是 `no_clear_general_holdout_value_add_over_direct_pos5`。(3) **procedural contrast**：更早的 Tongji holdout（A63/A64 代）在冻结 gate 下失败（selective accuracy 0.1182，比不筛选更差），被永久"consumed"；RWTH（A67 代）通过 task gate 但未显示模型增量价值。

作者反复、明确地声明：这不是外部、盲态或独立验证，不主张 model superiority，不是 physical cycle 100 或 absolute L80 验证；margin 0.10 为 result-informed；数字承诺仅由内部 repository 记录背书。论文的贡献定位为"异质老化测试下何时可以签发排序"的工程评估框架（结论给出五步 release protocol），而非新算法。

**数值一致性核验说明**：审稿人复算了正文、表、图与补充材料间的大量数字，绝大部分内部一致：Table 1 各行 event+censor=at-risk（如 Farasis 58+59=117），at-risk 合计 480、pairs 合计 25,943（3,329+7,024+777+14,813）均正确；RWTH pair 守恒 1,128=C(48,2)=749+379=818+310=603+215 全部吻合；coverage 603/749=0.8051、603/818=73.7% 正确；Supplementary Table S1a 八档 margin 的 issued/coverage/accuracy 与 §3.4、Fig. 3 一致；难度分层 72+74+139+91+373=749、385+188+30=603 吻合；Fig. 2 各差值与 Table 2 / 补充 S7 一致（如 Farasis log loss 0.9788−0.3811=+0.598）；Tongji 63+15=78、533/2,156=0.2472、0.1182−0.2987=−0.1805 正确。发现的例外见 Major comment 8（coverage 定义与数值矛盾）与 Major comment 9（"603 accurately ordered pairs"表述错误）。

## ② Major comments

**M1. "Frozen task gate" 的判据从未定义**（[editorial]，若冻结记录不存在则收窄表述）
- 位置：Abstract（p.1）；§2.1（p.2）；§2.7（p.5）；§3.5（p.8）；Fig. 4（p.10）；§5（p.12）。
- 问题：全文叙事支柱是"一个 holdout 失败、一个通过"，但"task gate"的判别条件（指标、阈值、何时冻结、由谁批准）在正文与补充材料中均未出现。
- 建议：给出 gate 精确定义（指标、阈值、冻结时间戳），或弱化相应表述。

**M2. Issuance 规则不完整："source-level issuance conditions" / "source-support gate" 从未定义**（[editorial]）
- 位置：§2.6（p.5）；§4.2（p.10）；§5 五步协议第 3 步（p.12）；补充材料 S1 表 A65 行。
- 问题：margin 条件是唯一定义完整的 gate；source-level 条件的判定规则无处可查；与 A65 LODO source gate 的关系未解释。
- 建议：给出精确规则表；说明本研究中 source-level gate 实际是否被触发。

**M3. 各数据源 endpoint 阈值与 entry rule 数值缺失，且补充材料未兑现正文承诺**（[editorial]）
- 位置：§2.3（p.3–4）；Table 1（p.3）"128 later records invalid"；补充材料 S2–S11。
- 问题：每个源的阈值、reference 容量定义、entry rule 数值均未出现；正文声称补充材料已"enumerate"，与实际不符；"128 条 invalid"无解释。
- 建议：补充每源 threshold/reference/entry rule 数值表，并解释 128 条 invalid 记录。

**M4. Table 2 development 指标 provenance（in-sample vs out-of-fold）未说明；Michigan 零签发机制未解释**（provenance 部分 [editorial]；margin 分布 [needs-new-data]）
- 位置：Table 2（p.6）；§2.6（p.5）；补充材料 S1、S7；§3.2（p.6）；§4.1（p.10）。
- 问题：dev 分数是 in-sample 还是 OOF 未说明，影响 reversal 幅度解读；Michigan 777 个 identifiable pairs 全不签发非常反常且无证据。
- 建议：明确 provenance；报告各源 margin 分布；若声称 OOF，从冻结 A65 OOF rows 列出。

**M5. 标题与"transfer"叙事超出正文实际呈现的转移证据**（[needs-new-data] 或降级标题）
- 位置：标题；§1；补充材料 S1（A65 行仅一句定性描述）。
- 问题：唯一跨源转移诊断 A65（four-source LODO）没有任何分数/计数出现在正文或补充表格；"limit transferable"标题主张的关键实验数据读者看不到。
- 建议：(a) 报告 A65 各留出家族的 committed/issued/identifiable 计数与指标；或 (b) 收窄标题与摘要。

**M6. Data/Code availability 不可核验，且数据集引用缺失**（[editorial]）
- 位置：Data availability（p.12–13）；Code availability（p.13）；补充材料 S11；References。
- 问题：S11 只含 redistribution 声明表，无 acquisition instructions、licence 名称、URL、hashes；代码无公共存档；Farasis、ISU、RWTH、Tongji 无数据集引用。
- 建议：公共存档（Zenodo/figshare DOI）或声明 reasonable request；补全 S11；补齐引用。

**M7. Development 家族比较无不确定性量化；C 与 margin gate 的交互未讨论**（[needs-new-data]）
- 位置：§2.4（C=0.001）；§2.6；§2.8；Table 2；Fig. 2。
- 问题：dev 家族差值无区间支持；C=0.001 强正则化使 margin gate 通过率依赖 C，无敏感性分析。
- 建议：对 dev 家族补 cell bootstrap 或明确描述性定位并标注；补 C 敏感性或在 Limitations 声明条件性。

**M8. Coverage 的定义与全文所有报告值矛盾；"issued"术语不一致**（[editorial]）
- 位置：§2.8（p.5）；§3.1（p.6）；Fig. 3（p.9）；补充 Table S1a 与 S2.1。
- 问题：按 §2.8 字面定义 margin 0.10 的 coverage 应为 818/749>1，而报告的 0.8051 实为 603/749；Table S1a "Issued"列实为 issued∧identifiable。
- 建议：修正定义；统一列名。

**M9. 结果陈述错误："603 accurately ordered pairs"**（[editorial]）
- 位置：§4.4（p.10）；§5（p.12）。
- 问题：603 是被评分 pair 总数；accuracy 0.9536 意味着约 575 对正确。两处表述把分母当正确数。
- 建议：改为"603 issued, truth-identifiable pairs, of which 95.36% were correctly ordered"。

## ③ Minor comments

1. p.1 通讯作者 email 为占位符，正式投稿必须写出。
2. 摘要 coverage 范围不完整（grid 到 0.40，建议"36.3% at 0.40"）；免责声明链冗长，建议压缩。
3. §2.1 交叉引用错误：run 角色表是补充材料 S1 节中未编号的表，非"Supplementary Table S1"；建议统一编号并改正。
4. 摘要首句 primary/pooled 关系初读费解，建议点明二者只是同一分数在不同 issuance 程序下的标签。
5. Fig. 4 时间线无时间轴；建议标注 timestamp 与 Tongji 序列日期（需改图）。
6. p.4/p.7 大面积留白，Fig. 1、Fig. 2 可放大；Fig. 2 数值标签字号偏小。
7. A63–A74 run 编号在正文出现约 20 次，建议正文保留最少必要编号。
8. family-equal pair weights 未给公式；direct comparator "training-derived scale" 未定义（需查 A67 spec）。
9. 补充 S8 表 "Point/median estimate" 含糊（bootstrap median 与 Table 3 点估计不一致），建议拆分两列。
10. AUC/accuracy tie 处理规则未说明。
11. 缩写 BEEP、MATR、CU/CUv2、OOF、CyclePatch、XJTU 未展开。
12. 参考文献偏少；[3] 建议 ICLR 正式出处；建议补数据集引用、interval-censored/AFT 文献；2026 年卷期页码校样阶段核对。
13. AI 声明标题建议用 Elsevier 规定措辞 "...in the writing process"；补充材料 .md 需转 PDF/DOCX 提交；CSV 须随稿上传。
14. Table 1 "Event / right-censor"→"Event / right-censored (cells)"；ISU "181/189 delayed entries" 建议改写；Table 2 表头与 M8 一并消歧。
15. Table 2 可加 development 家族 coverage 列（数字已在补充 S2.1）。
16. running head 为自制样式，校样阶段可删。

## ④ 推荐意见

**推荐：Major revision（大修）。**

支持录用的方面：(1) 数值内部一致性整体非常好（约 40 处复算，仅 M8/M9 两处表述问题）；(2) 证据边界自律程度显著高于同类投稿；(3) 选题与 JES scope 相关，五步协议有工程读者价值；(4) 方法构件组合有新意，统计谱系定位正确。

必须大修的原因：(1) 可复现性链条三处硬缺口（M1/M2/M3）；(2) 中心实证结果 provenance 未声明（M4）；(3) 标题 "transferable" 主张缺乏可见证据（M5）；(4) data/code 可核验性为零（M6）；(5) dev 比较无 UQ、C 敏感性缺失（M7）；(6) coverage 定义与结果陈述两处错误（M8/M9）。

## ⑤ 属性汇总

| 编号 | 简述 | 属性 |
|---|---|---|
| M1 | task gate 判据未定义 | [editorial]（若记录不存在则收窄） |
| M2 | source-level issuance 规则未定义 | [editorial] |
| M3 | endpoint 阈值/entry rule 数值缺失 | [editorial] |
| M4 | provenance 未声明 + Michigan 机制 | [needs-new-data]（重算制表） |
| M5 | 标题 "transferable" 与证据不匹配 | [needs-new-data]（或改题） |
| M6 | data/code 存档缺失 | [editorial] |
| M7 | dev UQ + C 敏感性缺失 | [needs-new-data] |
| M8 | coverage 定义矛盾 | [editorial] |
| M9 | "603 accurately ordered" 陈述错误 | [editorial] |
