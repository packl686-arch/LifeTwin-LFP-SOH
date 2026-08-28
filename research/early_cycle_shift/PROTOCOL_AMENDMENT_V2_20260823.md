# V2 结果前补充：第 9–12 周分析接口闭环

状态：**结果前修订；Training / H1 / H2 / Tongji scoring 全部 No-Go。**

本补充只关闭协议冻结后才显露出的分析接口细节。形成补充时没有真实开发发布、逐电芯
标签、真实拟合、正式 LODO、H1/H2 结果，也没有打开 Tongji 输入或真值。

H1 必须先验证风险分数表哈希与“目标标签输入数为 0”的回执，再合并独立结果表；共同
p50/p100 电芯的结果必须一致。四分位组在 campaign 内按平均秩划分并报告并列；2,000 次
bootstrap 在 campaign 内抽物理电芯，同一抽样跨模型 seed 配对。原 H1 成败条件不变。

H2 development 只用于配置证据，不是确认。联合分数必须精确等于冻结 simplex 权重下
ambiguity、domain 与 uncertainty 三个源交叉拟合百分位的线性组合。过程封存 H2 对每个
单一非随机基线的规则为：联合分数在 AURC 与 80% 风险两个点估计上都严格更低；或其中
一个配对 bootstrap 的 95% 上界低于 0，另一个点差不高于 0。三个单一基线都通过才算该
地标通过，并且 p50、p100 两个主地标都通过才允许 H2 总体通过。

V1 prediction commitment 只保存联合规则的实际 action，没有保存所有单一分数的源阈值
action。因此正式评分若仍使用 V1 commitment，所有方法的 source-threshold 动作比较必须
写 `not_estimable`；不得看真值后补阈值。H2 的冻结支持规则只使用预提交分数的完整案例
ranked AURC/80% 风险。`uncertainty_only` 在 V1 密封评分中用已提交的原始 log-scale
uncertainty 排序；单调百分位变换不改变排序，但不能借此补做源阈值动作主张。

本补充不改变地标、80% 接受率、误差、seed、模型网格、family-LODO、来源角色或 Tongji
过程封存边界。新分析代码在真实执行前仍须进入补充代码锁；本补充本身不构成任何授权。
