# 审稿报告（Round 2）— 独立新窗口审稿子代理原文归档

稿件：LIFETWIN_JES_A74R6_20260828（14 页）
审稿时间：2026-08-29；审稿人：全新上下文子代理（无项目先验、未接触 Round 1 报告）
推荐意见：**Minor revision**

---

## ① 论文摘要（审稿人概括）

方法学论文：当不同电池老化数据源使用不同测试制度与容量口径时，早期寿命排序是否可迁移、何时允许签发。六个内部数据族分角色：四开发族（480 at-risk 电芯、25,943 可识别 pair），两内部流程密封 holdout（Tongji、RWTH）。任务不是绝对 L80 点预测，而是基于各源观测坐标的区间删失有序 pair（边界不能强制唯一顺序则拒签、不插补）。主模型为九特征 family-equal pairwise logistic（C=0.001，与 pooled 概率恒等），对比 direct position-5 与随机森林；签发过三道门（区间可识别、margin τ=0.10 结果知情、source-support）。

核心结果：(i) 开发侧源依赖反转（MATR pooled +0.7871；Farasis direct 更好 −0.0571；ISU 平手；Michigan 零签发）；(ii) Tongji 冻结门失败（0.1182）被永久消耗；RWTH 通过任务门（0.9536=575/603）但对 direct 无增值（AUC +0.0023 区间跨零、log loss/Brier 更差），冻结结论 `no_clear_general_holdout_value_add_over_direct_pos5`；(iii) margin 曲线表明 accuracy 上升来自挑选更易 pair（0.40 时覆盖 36.3%）。提出三道门五步发布协议，反复声明非外部/盲态验证、非模型优越性、非物理循环 L80。

## ② Major comments

**M1.** §2.5+Table 2+§4.1：direct position-5 基线设定不充分（"training-derived scale"的拟合集合与方向约定未说明），且其在 MATR 上远低于随机（accuracy 0.1973、AUC 0.1237）未解释——影响反转叙事的归因（世界 vs 基线构造）。建议给出精确定义、用冻结 A65 OOF 行做 per-source 方向敏感性、讨论 MATR 反向成因。[editorial]

**M2.** 正文/补充刻意不复现关键冻结参数（endpoint 阈值、entry 规则、support 上限、gate 判据）且代码/载荷无公开存档——与"可核验发布纪律"的核心贡献自相矛盾。建议抄录逐源参数表、建立 Zenodo/OSF 公开存档并给 DOI、公开 A71R3 committed payload。[editorial]

**M3.** §3.2 开发侧 OOF 折划分设计（折数、单元、是否 group-aware）完全未描述；若非 group-aware，MATR +0.7871 可能被夸大。建议补 A65 CV 设计描述并在 Table 2 脚注标注。[editorial]

**M4.** 六数据族中四个（Farasis、ISU、RWTH、Tongji）无数据集引用/DOI/获取路径；MATR 135 芯与 Severson 队列 124 芯的差异未解释。建议逐源溯源、说明 135 vs 124。[editorial]

## ③ Minor comments

1. 通讯作者邮箱占位（+建议 ORCID）；2. 三个展示公式未编号；3. 内部 run 编号密度过高；§5 snake_case 机器串建议加引号说明；4. "LifeTwin"首次出现在 §4.3，应在引言先引入；5. §3.4 "All 603 RWTH event intervals"数量错误（48 个电芯只有 48 个事件区间）；6. Table 1 列宽过窄、Table 2 跨页断行；7. 难度分层只给前三层计数，建议补 91/373 并说明五层完整划分；8. Table 1 "128 later records invalid" 的 records 粒度未定义；9. Michigan 零签发的"概率压缩"解释需 |p−0.5| 分布量化支撑；10. x₅−x₁ 与斜率完全共线、第 9 特征恒为 5，请说明保留冗余特征的理由；11. Figure 1 信息量低、Fig 3 下方空白、Fig 4 建议标 UTC 时间戳、Fig 2 标签字号小；12. [3] 建议 ICLR 正式出处、[9] DOI 年段与引用年份不一致请核对、[13][14][16] 可补 DOI；13. 补充材料为 .md 含未渲染 LaTeX 与未解析引用键，投稿需转 PDF；14. 内部术语密度高，建议补术语表；"at-risk"需正式定义；15. "approved manuscript skeleton"含义不明；16. coverage 百分数与小数不统一。

**应当肯定之处**：内部数值一致性极佳（复核 Table 1 加和、pair 守恒链、25,943、48C2=1128、575/603、全部 margin 覆盖率、置信层咬合、Table 2/3 与 Fig 2 差值、bootstrap 区间包含点估计、Tongji 63/533——无一不符）；S4 判定表逻辑严格；Turnbull/Harrell/Gönen–Heller 谱系引用正确；claim 边界诚实（margin 结果知情、自证封存、非外部验证、非优越性、Tongji 失败完整保留）。

## ④ 推荐意见

**Minor revision。** 不存在需要新实验/新数据的科学缺陷；方法在声明范围内可靠、主张边界与证据匹配、数值全部可复算。M1/M2 接受前必须解决（可能影响 Table 2 解读方式/核心主张可核验性），M3/M4 必须补齐方法描述与溯源——但均为 [editorial]。

## ⑤ 一句话总结

还差的是"把自家纪律对外兑现"：补 direct 基线精确定义与 MATR 反向解释、抄录全部冻结门控参数并公开存档代码/逐对结果、补 OOF 划分描述与四个未引用数据族溯源——不需要新数据，却决定这篇以"可核验"为卖点的论文能否被读者核验。
