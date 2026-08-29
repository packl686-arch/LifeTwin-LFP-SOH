# 投稿就绪独立审查报告（A74R2）｜2026-08-28

- 审查对象：`manuscript/LIFETWIN_JES_FULL_MANUSCRIPT_A74R2_20260828.md`、
  `manuscript/LIFETWIN_JES_SUPPLEMENT_A74R2_20260828.md`、
  `manuscript/LIFETWIN_JES_CLAIM_EVIDENCE_MAP_A74R2_20260828.json`、
  `FINAL_SUBMISSION_CHECKLIST_A74R2_20260828.md`。
- 方法：按 `academic-paper-reviewer`（ARS v1.11.1）五席位协议 + `paper-self-review`
  检查表执行**精简版内审**。单模型执行，席位是角色分离、不是独立错误过程
  （ARS Iron Rule #2 要求的披露）；结论为内部预审意见，不等于期刊评审结果。
- 只读约束：本审查未修改任何稿件、冻结结果或状态文件（ARS Iron Rule #6）。

## 终局判定：**Conditional GO（ready with minor edits + 工程门未全关）**

稿件科学内容与表述纪律已达可投状态；**未关闭的是投稿动作本身的前置门**，
不是稿件缺陷。该结论与方向确定会话终局审计（"科学上现在就可以投稿，仅剩
G5 工程收口"）独立收敛，未发现新的科学级阻塞项。

## 五席位精简意见

**EIC（期刊契合）**：JES 范围（储能测试与评估工程问题）契合；标题、摘要、
§4.2 均按 Correction 4 定位组织。Highlights 五条符合 Elsevier 要式。
无 venue 障碍。

**R1（方法学）**：三重门（可识别性 / 签发 / 预承诺）定义清晰且相互分离
（§2.3/§2.6）；A73 bootstrap 的条件性边界如实披露（§2.8、§3.3）；
margin 0.10 事后选择以全 8 档网格补偿（§2.6、§3.4、Table S1）。
分母链条 1,128→818→749→603 自洽（603/749=0.8051 与 §3.4 一致）。
无方法学阻塞项。

**R2（领域）**：12 个正文引用键全部在 `literature/references.bib` 中可解析
（bib 共 28 键，多余键不构成失败）；与 Severson/BatteryML/BatteryLife/
BatLiNet/conformal/reject-option 文献的定位为互补而非排名（§4.3），
规避了不可复现的比较。未发现关键漏引。

**R3（跨视角）**：对测试通道分配、发布风险的操作性论述（§1、§4.2）适合
JES 工程读者；"task feasibility ≠ model value"的区分（§4.1）是全文最有
辩护力的智识贡献。

**DA（魔鬼代言人）**：最强反方论点——"主结果是对平凡基线无增益的负结果，
贡献只是过程治理；内部封存时间戳为自证"。稿件已系统性前置回应：§4.4 四条
排除优越性解读、表 3 明示不宣告赢家、§2.7 承诺时间戳（02:39:36Z 早于
02:53:17Z）+ 独立只读校验器、Tongji 失败保留。**残留 DA 风险（不可消除，
只能接受）**：Q1 编辑仍可能以"增量不足"拒稿；内审通过不构成录用预期，
分区与录用结果按纪律不作任何承诺。DA 无 CRITICAL 级未决问题。

## paper-self-review 检查结果

- 结构：Abstract（问题/方法/结果/边界）✓；Method 可复现（冻结摘要、系数
  封存、种子 20260828）✓；Discussion 含 §4.5 局限 ✓。
- 主张审计：C01–C23 共 23 条主张全部命中机器可读证据（run_id + sha256）；
  抽核 C03/C14/C15 数值与正文表一致（0.9536/0.9872/0.2173/0.0588；
  RF 0.9519/0.9798/0.2717/0.0687）。无 keep 之外处置需求。
- 红线扫描：`SOTA/superiority/external/blinded/physical cycle 100` 命中均为
  否定式边界声明，无违规表述。Tongji="consumed failed"、RWTH=
  "process-sealed internal"措辞全文一致。
- 图表：fig1–4（png/pdf/svg）+ S1/S2 CSV + asset_manifest 齐全，题注含
  数据源与解释；表 3 明示"boldface intentionally omitted"。
- 图/表风险（低）：Table 2 数字密集，排版后在双栏下可能需要横排；
  Figure 2 双 y 轴语义需在终稿 PDF 渲染后目检。

## 投稿前阻塞门（非稿件缺陷，完成前不要点提交）

1. **G5 工程收口**：§Code availability 自身承诺 "clean-extract replay and
   public-release closure are required before submission"（C23）。Codex 正在
   执行 G5 选项 B 与归档重建；完成后须同步更新本节表述与投稿信。
2. **三个人类章节**：Author contributions（CRediT）、Funding、Competing
   interests 均为 "To be completed"；AI 使用声明需对齐投稿日 JES 现场
   政策。全部须由作者完成签署，任何 skill 不能代填。
3. **渲染版清理**：删除 "Manuscript status and evidence boundary" 工作段
   （已在既定计划内）。
4. **投稿日分区核验**：经学校 WoS/JCR 入口核验 JES（首选）/Energy and AI
   （备选）并留存截图（清单第 3 节流程）。
5. **用户授权门**：归档发布、仓库推送、DOI 注册三项仍需用户明确确认；
   投稿信不得声称"全部测试通过"（65 个历史失败收据保留中）。

## 打磨建议（不阻塞投稿）

1. Abstract 第二段数字密度高，可考虑把 margin 端点数值移入正文；
2. §3.4 "coverage 0.8051" 与摘要 "73.7% of issued pairs" 两种分母口径并存，
   建议在 §3.1 已有解释的基础上于首次出现处再加半句提示；
3. 补充材料 § 编号与正文引用（Table S1/S2）在渲染时用脚本核对一次。

## JES 定向契合审查（2026-08-28 追加）

对照 Journal of Energy Storage 官方 Guide for Authors
（sciencedirect.com/journal/journal-of-energy-storage/publish/guide-for-authors；
官方页面抓取受限，highlights 要素经搜索结果与多个二手来源交叉确认，
其余按 Elsevier 通行标准）逐项核对：

**范围契合：适合。** 稿件按 Correction 4 以"储能测试与评估工程问题"组织
（§1 测试通道分配、§4.2 发布风险控制），命中 JES 的电池测试与评估读者群；
文章类型为常规研究论文，结构（Intro/Methods/Results/Discussion/Conclusions）
符合。范围层面无障碍。

**硬性格式：三处不符合，投稿前必改。**

| 项 | JES/Elsevier 要求 | 稿件现状 | 处置 |
|---|---|---|---|
| Highlights | 3–5 条，每条 ≤85 字符（含空格） | 5 条全部 102–113 字符 | 全部重写压缩 |
| 摘要 | 通常 ≤200 词（官方页面未抓到，投稿日以现场指南为准） | 约 361 词 | 压缩约一半，保留全部红线边界句 |
| 关键词 | 通常 ≤6 个 | 8 个 | 删并至 6 个 |

三处均为**纯格式编辑，不触碰任何冻结证据、数值或主张边界**，可在数小时
内安全完成；重写 highlights/摘要后应重跑一次红线扫描确认无措辞漂移。
其余 Elsevier 常规件：CRediT、Funding、利益声明、AI 声明（现为占位，已在
阻塞门清单）、Data availability（已具备）✓；Graphical abstract 为推荐项，
可用 Figure 1 改制，非必需。

**接收风险提示（不可消除）**：JES 常规论文以电化学实验与常规 ML 基准为主，
"负结果 + 治理框架"定位属少数派；稿件已用框架叙事对冲，但编辑初审被拒
的风险真实存在。这不构成不投的理由，但应如实告知用户预期。

## 结论（更新）

**稿件科学侧适合投 JES；但"现在能投"尚不成立。** 提交动作需等：
① 三处 JES 硬格式修正（highlights/摘要/关键词）；
② G5 工程收口；③ 人类章节补全；④ 投稿日现场分区核验。
本报告为新增文件，未改动任何冻结产物；不构成提交、发布或推送授权。
