# 第 16 周六张核心图｜结果前绘图规范 V1

日期：2026-08-23  
角色：development 结果的描述性可视化；不新增确认性假设，不接触 Tongji

## 1. 图组与中心结论

| 图 | 内容 | 中心结论 | 证据等级 |
|---:|---|---|---|
| 1 | 数据角色与访问边界 | MATR/ISU 已用于 development；Tongji 未触碰；失败来源不补数 | 已核验事实/流程 |
| 2 | 七类基线比较 | 树模型在当前 development 上最好，但误差仍高且线性/AFT 跨域失稳 | 探索性 development |
| 3 | risk–coverage | p50 四种排序重合；p100 uncertainty-only 优于 joint | 探索性 development |
| 4 | 90% 区间覆盖—宽度 | 跨 family 经验覆盖严重低于名义 90% | 探索性 development |
| 5 | 扰动敏感性与决策稳定性 | 小扰动平均变化小，但接受集不变源于分数恒定/哈希并列，不证明可靠 | 正式描述 + post-result 补充 |
| 6 | 失败模式链 | full family shift 触发支持不足、分数饱和、阈值退化和欠覆盖 | 事实汇总 + 明示解释 |

## 2. 冻结绘图规则

- 所有正文图使用英文标签，便于 SCI 稿件；说明文档提供中文解读。
- 同时输出 PNG 300 dpi、可编辑 SVG 和 PDF。
- 主聚合先在 campaign/family 内计算，再对两个 development families 等权；不以 pooled cell 平均替代。
- p50 与 p100 分面，不跨地标给单一成功结论。
- 图 2 的 x 轴使用对数尺度，以同时显示 0.56–17.69 的模型误差；不截去失败基线。
- 图 3 使用冻结 SHA-256 tie-break 和完整案例误差重建曲线，并用正式 H2 JSON 逐项断言 AURC。
- 图 4 只对 observed-L80 complete cases 计算覆盖；右删失行不点评分。
- 图 5 原第 13 周指标仍按正式报告展示；Jaccard/翻转/排序相关明确标为 post-result supplementary。
- 图 6 不使用发明的综合分数，只列机器结果支持的诊断与预定治理动作。
- Tongji 只显示 `untouched / not opened / not scored`，不得出现模型结果。

## 3. 输出目录

`research/early_cycle_shift/week16_outputs/core_figures_v1_a1/`

每张图的数值均另存到 `data/`，根目录保存 `figure_manifest.json`。原 development、H1/H2 和第 13 周文件只读，不覆盖。
