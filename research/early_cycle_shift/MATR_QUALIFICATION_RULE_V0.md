# MATR 前缀与 L80 资格规则 V0

冻结日期：2026-08-22  
规则 ID：`MATR_PREFIX_AND_L80_QUALIFICATION_V0_20260822`  
当前授权：仅受限数据资格与开发前缀释放；不授权训练或确认评分

## 冻结依据

- Severson 等人的 2019 年 Nature Energy 论文（DOI
  `10.1038/s41560-019-0356-8`）明确写明电芯是 A123 APR18650M1A、额定容量
  `1.1 Ah`，cycle life 定义为容量降至额定容量 80% 时的循环数。
- 官方 data.matr 项目页固定三批实验日期，并声明项目数据按 CC BY 4 发布。
- 官方复现 notebook 使用每循环 `QDischarge` 构造 summary；本地 BEEP 表示对应字段为
  `summary.discharge_capacity`。当前 140 文件、135 barcode 和活动归属均已有哈希证据。

## 在读取本地 summary 容量前写死的规则

1. 候选总体是已归入 Severson 活动的全部 135 个本地 barcode。论文 124 样本子集不是
   本项目资格筛选器，尚未连接的 11 个排除序号也不被猜测。
2. 5 个追加文件按同一 barcode 组成 continuation segment；同一电芯的 batch 和规范化
   protocol 必须一致。segment 按首个 `date_time_iso` 升序、文件名破同序后完整拼接。
3. 每个 segment 的原始 `summary.cycle_index` 必须严格为 `0..n-1`；规范循环坐标是拼接后
   的一基顺序 `1..N`。不按寿命、容量或文件大小配对，不自动去重或插补缺口。
4. `Q_ref = 1.1 Ah`；每循环容量直接取 BEEP `summary.discharge_capacity`。布尔、非数值、
   非有限、零或负容量会令整次资格运行 fail-closed。
5. `SOH = Q_discharge / 1.1`；L80 是第一次实际记录到 `Q_discharge <= 0.88 Ah` 的规范
   循环位置。不插值、不外推、不做单调修复；后续容量恢复不撤销已经发生的事件。
6. p 只取 50 和 100。完整前缀必须含 `1..p`；在险要求 `SOH(p)>0.8` 且此前无 L80。
   无 L80 但有 p 后记录时右删失；p 后完全无记录时记为 outcome missing。
7. `paused` 只可作为地标前质量标志，不据此删除未来结局。论文预计算 `cycle_life`、
   论文排除列表和“噪声通道”描述都不能在没有 barcode join 时变成资格过滤器。
8. p50 与 p100 必须各自从冻结的 140 文件重新读取，写入不同目录；不得从 p100 包切出
   p50。释放包不含 L80、总随访长度、预计算寿命或任何 p 后数据。
9. 本轮 summary-level 资格只解析 BEEP 顶层 `summary`；超大的 `cycles_interpolated`
   电压、电流、温度曲线不做 JSON 解析或物化。分块读取器在识别顶层边界前可能读入有限
   的 look-ahead 字节，但这些曲线字节不会被解释为字段或进入内存对象。
10. 样本门保持 `MAIN_LODO_MIN25_V0_20260822`：每个 p 至少 25 个在险案例、25 个观察
    到的 p 后 L80，且两前缀共同观察事件至少 25 个。

完整机器规则见
[`MATR_QUALIFICATION_RULE_V0.json`](MATR_QUALIFICATION_RULE_V0.json)。
