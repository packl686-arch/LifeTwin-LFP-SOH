# HUST 前缀与 L80 资格规则 V0

冻结日期：2026-08-22  
规则 ID：`HUST_PREFIX_AND_L80_QUALIFICATION_V0_20260822`  
当前授权：仅数据资格与开发前缀释放；不授权训练或确认评分

## 冻结依据

- HUST 原论文（DOI `10.1039/D2EE01676A`）明确给出 A123 APR18650M1A 的额定容量
  `1.1 Ah`，并说明实验持续到“每周期最大放电容量首次达到额定容量的 80%”。
- 原始数据条目为 Mendeley Data v2（DOI `10.17632/nsc7hnsg4s.2`）；当前处理快照固定为
  Zenodo v11 的 `HUST.zip`（DOI `10.5281/zenodo.19688272`）。
- 官方 BatteryLife 预处理代码把该数据的 `nominal_capacity_in_Ah` 写为 `1.1`；BatteryML
  的 SOH/RUL 标签与绘图实现均取每周期 `max(discharge_capacity_in_Ah)`。
- Zenodo v11 没有把精确生产 commit 写入 provenance，因此本规则只主张“官方处理记录、
  当前官方代码和逐文件结构相符”，不声称已证明精确生产环境。

## 在看资格结果前写死的规则

1. `Q_ref = 1.1 Ah`，所有 77 节电芯固定一致，不使用首周期或前若干周期均值。
2. 每周期容量取 `discharge_capacity_in_Ah` 中全部有限、非负数值的最大值；空数组、布尔、
   非数值、非有限、负数或最大值不大于 0 时整次资格运行 fail-closed。
3. 循环坐标采用处理后 `cycle_data` 的一基序列顺序；不把存储的 `cycle_number` 当作规范
   坐标。该选择已在读取容量值前冻结。
4. `SOH = Q_discharge / 1.1`；L80 是第一次实际记录到 `SOH <= 0.8` 的序列位置。
   不插值、不外推、不做单调修复；阈值后容量恢复也不撤销先前事件。
5. p 只取 50 和 100。完整前缀必须包含恰好 `1..p`；地标时在险要求
   `SOH(p)>0.8` 且此前没有观察到 L80。
6. 无 L80 且有 p 之后观测时按最终观测右删失；在 p 时仍在险但没有任何 p 后观测时记
   `outcome_missing`。
7. p=50 与 p=100 各自从冻结源快照重新读取并写入不同目录；不得从 p=100 包回切出
   p=50。发布包只含对应前缀和固定 Q_ref，不含 L80、最终随访或总寿命。
8. 样本门固定为 `MAIN_LODO_MIN25_V0_20260822`：每个 p 至少 25 个在险案例、至少
   25 个观察到的 p 后 L80，且两前缀的共同观察事件至少 25 个。

完整机器规则见
[`HUST_QUALIFICATION_RULE_V0.json`](HUST_QUALIFICATION_RULE_V0.json)。
