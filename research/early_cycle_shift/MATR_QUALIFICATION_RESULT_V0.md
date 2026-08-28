# MATR p50/p100 资格结果 V0

执行日期：2026-08-23（Asia/Shanghai）  
来源：`MATR_FASTCHARGE_LOCAL_140_JSON_20260822`  
活动：`MATR_SEVERSON_FASTCHARGE_2019`  
判定：`declared_qualified_pending_train_policy_gate`  
项目训练授权：`false`

## 聚合结果

| 地标 | 原始物理电芯 | 完整前缀 | 在险 | 观察到地标后 L80 | 右删失 | outcome missing | 其他排除 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 135 | 134 | 134 | 83 | 51 | 0 | 0 |
| 100 | 135 | 134 | 134 | 83 | 51 | 0 | 0 |

两个地标的共同观察 L80 电芯数为 83。冻结门要求每个 p 至少 25 个在险、25 个观察
事件和 25 个共同事件，因此 MATR 自身的 count gate 通过。1 个候选在两个地标均因前缀
不足而退出；机器产物不披露其身份。

计数守恒：

- `135 = 134 complete + 1 incomplete`；
- `134 complete = 134 at-risk + 0 not-at-risk`；
- `134 at-risk = 83 observed + 51 right-censored + 0 outcome-missing`。

## 解释边界

- L80 固定为第一次实测 `summary.discharge_capacity <= 0.88 Ah`；未插值、未外推、未做
  单调修复，也没有读取或使用论文/BatteryLife 的预计算 `cycle_life`。
- 51 个“右删失”只表示冻结 BEEP summary 在最后随访前没有实测到该阈值，不能写成这些
  电芯不会失效，也不能据此否定论文。它们保留为删失案例，不补造完整寿命标签。
- 本项目重新审计全部 135 个本地原始候选；论文 124 个分析电芯的 11 个排除序号没有
  作为资格过滤器。严格复现论文 124 子集仍需单独的 index-to-barcode join。
- 两次 guardian 分别从 140 个冻结文件读取 p50 和 p100；顶层 summary 被解析，
  `cycles_interpolated` 曲线 JSON 没有被解析或物化。
- p50 与 p100 输出在不同目录，分别包含 6,700 和 13,400 行；直接读取回执均证明每个
  释放电芯具有完整 `1..p` 网格，最大循环号分别为 50 和 100。

## 机器证据

- 冻结规则：[`MATR_QUALIFICATION_RULE_V0.json`](MATR_QUALIFICATION_RULE_V0.json)，
  SHA-256
  `0172307c1825676e3ac679b06d85033352005a3eb54a67aa231a4ba7b56ddda9`；
- 聚合表：[`MATR_QUALIFICATION_SUMMARY_V0.csv`](MATR_QUALIFICATION_SUMMARY_V0.csv)，
  SHA-256
  `0b308f59ad5fa00df84a20bc63251a9b251a5966bc948e5bb25abad61a95a259`；
- 释放与访问审计：
  [`MATR_PREFIX_RELEASE_AUDIT_V0.json`](MATR_PREFIX_RELEASE_AUDIT_V0.json)，文件
  SHA-256
  `148ffba350dedbd776f4fa0e44b3c1071d92cc722c635857ba51b27460c978a9`；
- 独立聚合校验：
  [`MATR_QUALIFICATION_VALIDATION_V0.json`](MATR_QUALIFICATION_VALIDATION_V0.json)，
  文件 SHA-256
  `4886d83562403aca810d824390b02e7b633357e96afabcef65772ff8dd3c4151`，状态
  `declared_qualified_pending_train_policy_gate`，issues 为 0；
- p50/p100 释放 manifest 内容 SHA-256 分别为
  `a707cf33a0b7a7ec3c5ecf7e85c97745761ee96f3c4871a19348177566c5612d` 与
  `1a5799a1227e4e4495436819286867d9c6c7f509bed4c6ed24729c355bf0dd67`。

前缀包保存在项目仓库之外的临时目录，仓库审计只登记哈希与汇总，不包含原始数据、逐
电芯结局或绝对释放路径。

## 为什么仍然不能训练

MATR 现在只完成了一个合格原始 campaign。20 周计划要求至少 3 个合格 campaign、来自
3 个独立 source families，并关闭过程封存留出路径。HUST 官方原始与处理快照的事件门
都已失败，UConn 仍只有页面级清单。因此项目总门仍为 Training No-Go；本结果不能单独授权训练、
调参、正式 LODO、H1–H3 或确认评分。
