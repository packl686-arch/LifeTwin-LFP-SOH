# 第 7–13 周实验设计锁 V0

冻结日期：2026-08-23。状态：**指标、seed 与候选网格已冻结；实现尚不完整；训练 No-Go**。

机器文件：[`EXPERIMENT_DESIGN_LOCK_V0.json`](EXPERIMENT_DESIGN_LOCK_V0.json)

- 文件 SHA-256：`cea2ed0411c072885e1d795b5159862449c81e71c7d0e5ae75149653be337583`
- 内容 SHA-256：`30d8a967c01bdf68c39ea4163bee4d92d45bdd02242471c096909d06fc139752`

## 已冻结的主规则

- 主地标：p=50、p=100；p=20 只保留为未来敏感性分析，当前没有发布计划，不能执行。
- 主点风险：`|ln(L80_hat) - ln(L80)|`；MAE、MAPE、log-RMSE 为次指标。
- 主点评价只用真实观察到地标后 L80 的完整案例；右删失电芯保留给 AFT 与删失敏感性分析，永不外推寿命。
- 聚合：每个 campaign 先算，再 campaign 等权；同时报告逐 campaign、最差 campaign 和仅作描述的 cell-pooled 结果。
- 选择性评价：完整 risk–coverage、AURC、请求 80% 接受率的风险；接受数固定为 `max(1, floor(0.8n))`。
- AURC：风险分数从低到高排序后，取 `k=1..n` 所有前缀风险的平均。
- 随机拒绝：固定 1,000 次排列；并列风险分数按预冻结 seed 与唯一身份的 SHA-256 打破。
- 区间：90% 为主名义覆盖，报告经验覆盖偏差和 log 区间宽度；zero-label 跨域不宣称形式覆盖保证。
- 五个模型重复 seed、五个内层分区 seed、五个区间分区 seed，以及 bootstrap、随机拒绝和 tie-break seed 均已写入机器锁，结果返回后不得更换。

## 候选模型

候选库存固定为：源域寿命中位数、Ridge、Elastic Net、Random Forest、sklearn HistGradientBoosting、Gaussian Process、log-normal AFT、LSTM、TCN，以及 BatteryLife CyclePatch 的固定提交复现槽。

其中深度模型尚缺固定 PyTorch 环境，CyclePatch 尚缺精确可执行配置和本项目前缀适配器。因此这些槽当前 `primary_grid_eligible=false`，不能为了赶进度静默删除；要么在新结果前完成实现与环境锁，要么形成显式方案修订并保留本 V0。

## H1–H3 决策边界

- H1 只有在至少一个主地标上，两个 development LODO 目标折的 seed 中位 Spearman 均为正、campaign-macro bootstrap 下界大于 0，且加入歧义度降低 macro AURC 时才支持。否则删除 forecastability 核心贡献，不事后换分数。
- H2 的两折 development LODO 只用于选择联合配置，不是确认性证据；最终支持必须来自仍未打开的 Tongji 过程密封评分。失败时保留负结果，不改权重、阈值或留出。
- H3 当前为 `blocked_no_role_locked_target`；Tongji 永不用于 few-shot。必须另建目标角色、样本量网格及 calibration/test 物理隔离协议后才可执行。

## 自动验证结果

- 选择性指标实现：10 项测试通过；
- 设计锁语义/篡改/授权翻转防线：5 项测试通过；
- 相关 Ruff 检查通过；
- 验证器返回 `valid_design_implementation_incomplete`，并明确
  `training_authorized_by_validation=false`。

当前剩余实现门：共享早期特征提取、family-LODO runner、源域模型网格、歧义/域/不确定性分数、源域区间校准、LSTM/TCN 固定环境和 CyclePatch 精确复现适配器。完成这些对象并冻结最终环境前，不生成 `PROTOCOL_FREEZE_RECORD` 或 `TRAIN_AUTHORIZATION`。
