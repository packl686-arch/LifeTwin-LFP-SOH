# LifeTwin 第 16 周核心图与决策稳定性报告

日期：2026-08-23  
状态：**completed — development descriptive figures V2**  
确认边界：未读取 Tongji 输入、真值或评分；未重训、未重选阈值

## 1. 本周完成了什么

1. 冻结了六张核心图的聚合、证据等级和输出格式。
2. 用机器哈希固定的 MATR/ISU development 结果重建模型、risk–coverage、区间和稳健性图。
3. 在看过第 13 周平均稳健性结果后，另建 post-result 补充计划，计算接受集 Jaccard、逐电芯决策翻转和风险排序可估性。
4. 保留决策稳定性 A1 的 Windows 路径失败，A2 在短路径新目录成功生成 700 个比较单元与 28 行 family 汇总。
5. 图组 V1 通过数据断言后完成视觉检查；发现排版问题，再以纯版式 V2 生成最终图。V1/V2 的 8 份数值数据逐文件 SHA-256 完全相同。

最终目录：`week16_outputs/core_figures_v2_a2`  
图文件：6 张 × PNG/SVG/PDF = 18 份  
图表数据：8 份 CSV  
manifest SHA-256：`06CB00813C8E5AA14CE564C06C06A3F64CFA9D706DEC3A6A1802F6005F53E6CA`

## 2. 新增的关键结果

### 2.1 接受集合表面上完全稳定

在 700 个“同 family、p、model seed、robustness seed 的扰动相对 baseline”比较单元中：

- 最小 accepted-set Jaccard = 1.00；
- 最大 cell-level 决策翻转率 = 0.00；
- `accept→abstain` 与 `abstain→accept` 均为 0。

只看这三个数字，容易误写成“选择性决策非常稳健”。

### 2.2 但这种稳定性是机械的，不是方法可靠

700/700 单元的 baseline 和扰动 joint-risk 向量都只有 1 个唯一值，最大并列比例为 1.00。因此风险排序相关在 700/700 单元均为 `not_estimable_constant_score`，没有任何一个可估。

接受集合之所以不变，是因为同样的常数风险加同样的 SHA-256 并列打破规则，会机械地选出同一批身份；不是扰动后模型仍正确识别了低风险电芯。

因此本周最重要的新结论是：

> **“Jaccard=1、翻转率=0”在风险全并列时不代表选择性方法稳定；必须与唯一值数、最大并列比例和排序可估性一起解释。**

该结论是 post-result supplementary，不能回写为第 13 周预冻结成功门。

## 3. 六张图怎么读

### 图 1：证据角色与访问边界

![Figure 1](week16_outputs/core_figures_v2_a2/fig1_evidence_roles.png)

MATR/ISU 已打开用于 development；Tongji 只存在经过资格验证的前缀包，模型输入、真值和评分均未打开。HUST/SNL 的失败没有被补数或降门槛。

### 图 2：七类预声明基线

![Figure 2](week16_outputs/core_figures_v2_a2/fig2_model_baselines.png)

p50 选择 HGB，campaign-macro MALE 0.560；p100 选择 RF，平均 0.667。Ridge、Elastic Net 和 AFT 的跨 family 外推误差很大，因此图 2 使用对数横轴并保留这些失败基线。

### 图 3：development risk–coverage

![Figure 3](week16_outputs/core_figures_v2_a2/fig3_risk_coverage.png)

p50 四种非随机分数完全重合；p100 uncertainty-only 的中位 AURC 为 0.650，joint/ambiguity/domain 为 0.678。曲线来自冻结 SHA-256 tie-break 重建，并逐项与正式 H2 JSON 的 AURC 断言一致。

### 图 4：名义 90% 区间的经验覆盖

![Figure 4](week16_outputs/core_figures_v2_a2/fig4_interval_coverage_width.png)

campaign-macro 覆盖只有 p50 0.628、p100 0.526。点只来自 observed-L80 complete cases；右删失行不点评分。区间较宽仍不能补偿跨 family 校准失配。

### 图 5：扰动平均变化与决策身份

![Figure 5](week16_outputs/core_figures_v2_a2/fig5_robustness_and_stability.png)

上半部分只说明冻结小扰动下平均 MALE/AURC/覆盖变化较小；下半部分揭示接受集“不变”是常数风险和固定哈希并列规则的机械产物。它不能支持“模型可靠”。

### 图 6：完整 family shift 的失败链

![Figure 6](week16_outputs/core_figures_v2_a2/fig6_failure_chain.png)

这张图把证据串起来：来源支持不足 → 点预测仍难 → 风险饱和 → 阈值全收/全拒 → 区间欠覆盖 → fail-closed 保留 Tongji、先重构协议。

## 4. 自动断言与视觉 QA

机器断言：

- 所有 9 个源文件 SHA-256 与冻结值一致；
- H2 重建 AURC 与正式报告逐方法、逐地标一致；
- 区间 coverage/width 与第 13 周 baseline 一致；
- `right_censored_rows_point_scored=false`；
- Tongji input/truth/score 均为 false；
- 原 H1/H2/robustness 文件未覆盖。

视觉 QA：

- V1 检出图 1 箭头/文字拥挤、图 2 图例/横轴重叠、图 5 场景标签拥挤；
- V2 只修改版式，重新检查 PNG；图 1–6 均可读；
- SVG/PDF 与 PNG 同源生成，便于后续期刊排版。

## 5. 证据边界

- 这是两个 development families 的探索性/描述性结果，不是独立外部验证。
- 图 5 的 Jaccard/翻转/排序可估性是看过原稳健性平均结果后的补充分析。
- 小扰动下平均变化小不等于误差低、区间可靠或跨域安全。
- 当前结果支持“失败模式与可审计基准”主线，不支持把 joint score 包装成新优越方法。
- Tongji 继续保留给新协议；完整自主授权仍有效，后续第 17–20 周继续推进。
