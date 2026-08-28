# LifeTwin SCI JCR Q1 效能论文目标 R1（2026-08-27）

## 唯一最终目标

最终稿定位为**删失感知、跨独立来源家族、可校准且可拒绝的早期寿命预测效能论文**。当前审计稿、协议版本、哈希、失败链和数据资格记录只作为研究治理、方法边界与补充材料；不把“负结果/方法学审计论文”作为替代终点。

若当前模型尚未形成足够效能证据，行动是继续补齐可比数据、模型、基线和未见验证，而不是把审计流程改写成主要创新或提前投稿。

## 待证伪的核心科学主张

在完整 source-family 隔离下，对 observation-defined、delayed-entry、interval-censored lifetime 使用来源特异观测模型与删失感知似然，并以风险分数可识别性门控制选择性拒绝，能在未见来源上同时改善：

1. 预声明主指标的区间似然或同估计对象风险；
2. 校准与来源级最坏伤害；
3. 风险—覆盖和带成本拒绝效用；
4. 相对 complete-case、点寿命、简单生存和直接竞品实现的公平比较。

若上述增益不成立，不宣称算法优越，也不以审计复杂度代替科学贡献；继续改进数据与方法或重新选择投稿方向。

## 投稿前硬证据

- **数据：**LifeTwin 内部充分性目标为至少 4 个独立且测量/坐标/删失估计对象可辩护的 development families；这是本项目门槛，不是普遍的 JCR Q1 法规。
- **验证：**至少 1 个真正未参与特征、调参、阈值和拒绝规则选择的 source-family holdout，目标为 2 个。Tongji 永不转训练；RWTH 保持候选留出角色。
- **模型：**source-family/group-aware nested evaluation；每个 OOF/holdout 预测均有未参与训练与调参的证明。
- **强基线：**同 endpoint、fold、输入暴露和预算下运行 Weibull/lognormal AFT、interval-censored PH、低维离散时间、naive complete-case，以及可公平实现的 Severson ΔQ(V)、BatteryLife/CyclePatch、BatLiNet；不能公平执行的项目明确原因。
- **评价：**逐来源主结果、共同支持上的单位不变汇总、校准、风险—覆盖/AURC、拒绝成本、最坏来源伤害、来源/高层簇级不确定性和预声明多重性控制。
- **消融：**至少比较无 interval likelihood、无 family equal、无 identifiability gate、无 reject cost，并报告所有结果而非择优版本。
- **复现：**当前协议、输入、代码、环境、矩阵、fold、结果与终态哈希闭合；从干净归档可重放最小主分析；失败和结果后修订全部保留。

## 当前进度与边界

- 历史 V1 的 MATR/ISU 已训练和 LODO，但属于 complete-case 历史探索，不能填入 V2 主结果。
- A44R2 当前 comparable=0、model-ready=0、interval holdout=0；当前没有可投稿的 V2 效能结论。
- Farasis A56R6 已得到 117 at-risk、58 interval events、59 right-censored，说明其 grouped C/3 RPT 路线具数量潜力；A57 又显示 123/123 原始 Parquet 缺少 official cycle 字段，physical-cycle mapping 和 planned-vs-realized schedule 均未建立，因此仍未训练或计入 current comparable/model-ready。Farasis 后续只能在明确的 EFC/time 或 observation-specific estimand 下重开前向版本。
- 当前审计稿保留为内部事实底稿/未来补充材料，不作为最终论文题型。

## 下一条最短科学路径

1. 完成 Farasis 明确的 EFC/time 或 observation-specific estimand、planned-vs-realized RPT schedule 与共同测量构念门；若失败，保留失败并按预排候选切换，不把 RPT ordinal 改名为 p100。
2. 对 MATR、ISU、Michigan 和通过门的 Farasis 生成同一规范的 source-specific release，冻结共同 estimand 与可合并规则。
3. 冻结特征、group-aware nested split、删失模型、强基线、UQ 与拒绝策略后运行 development-only 实验。
4. 在模型与预测 commitment 完全锁定后才开放 Tongji 最小资格/评分；任何 holdout 失败不改变其角色。
5. 只有主效能、强基线、消融、校准和未见来源结果均形成后，才生成投稿级标题、摘要、主结果和结论。

目标期刊顺序暂为 Journal of Energy Storage 优先，Energy and AI 仅在可泛化 AI 方法增量得到真实未见来源支持后作为备选。当前档位仍为“未达到 JCR Q1”。
