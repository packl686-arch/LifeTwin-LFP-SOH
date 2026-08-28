# 跨域 Conformal 条件表 V0

版本日期：2026-08-22  
用途：约束 H3 的实验设计与论文表述，不是已实现的方法。

| 场景 | 可使用的校准证据 | 可安全声称什么 | 不能声称什么 |
|---|---|---|---|
| 同分布/交换的训练、校准、测试 | 与测试分布交换的独立校准电芯 | 对固定预测器的有限样本边际 interval coverage（写明 split conformal 假设） | 单电芯条件覆盖、跨任意子组覆盖 |
| LODO，零目标域标签，任意数据集漂移 | 只有源域带标签数据 | 经验覆盖、区间宽度和失覆盖现象 | 普通 Conformal 在未见数据集自动保持名义覆盖 |
| Covariate shift | 源域带标签校准数据 + 目标域未标注协变量；且 `P(Y|X)` 不变、支持集重叠、密度比已知或估计足够准确 | 在 Tibshirani et al. (2019) 条件下的加权 Conformal 结论 | 概念漂移、标签机制变化或无支持重叠时仍保证覆盖 |
| 少量目标域带标签校准 | 与最终目标测试电芯物理隔离、且可视为同一目标分布交换样本的校准电芯 | 对固定预测器报告目标域 split-conformal 边际覆盖；同时报告小样本离散性和宽度 | 用同一批目标标签既调模型/阈值又校准后仍直接套用标准保证 |
| 非交换、时间漂移或带权顺序数据 | 明确指定权重/漂移模型与算法稳定性条件 | 只报告 Barber et al. (2023) 对应条件下的界或经验结果 | 把 “beyond exchangeability” 简化成任意漂移下无条件有效 |
| 右删失 `L80` | 删失时间、观测截止和额外生存分析假设 | 先单独登记删失；采用专门生存/删失 conformal 方法后再写其条件 | 把未到 80% 的最后循环当完整寿命后做普通 CQR |

## H3 的推荐最小设计

1. **零样本目标域**：只报告经验 interval coverage、宽度与 selective risk，不写形式保证。
2. **少量目标域校准**：目标电芯先冻结为 `adaptation / calibration / final test` 三个互斥
   身份。若模型需要目标标签微调，微调集与 conformal 校准集必须分开。
3. 校准样本量必须预先按可用电芯数设网格；样本太少时，名义分位数会很粗，要展示
   可达到的离散 coverage 水平。
4. 所有归一化、表示、近邻数、联合权重和拒绝阈值在最终测试真值打开前冻结。
5. 同时报告 interval coverage（真值落入区间比例）和 selective coverage（接受比例），
   禁止混用两个 `coverage`。

## 主要一手依据

- Tibshirani et al. (2019), *Conformal Prediction Under Covariate Shift*。
- Romano, Patterson & Candès (2019), *Conformalized Quantile Regression*。
- Barber et al. (2023), *Conformal prediction beyond exchangeability*。

