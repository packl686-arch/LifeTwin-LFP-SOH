# 第 5–6 周统一数据与防泄漏契约 V0

版本日期：2026-08-22  
实现状态：`pre_authorization_engineering_complete / experiment_core_synthetic_partial`  
真实数据状态：`source_count_passed / sealed_holdout_prefix_ready_unopened / development_release_locked_not_executed / training_no_go`

## 1. 用途与边界

本契约把不同公开电池库转换为同一套“身份—前缀—结局—分区—变换—哈希”接口，供
后续 family-LODO 和选择性预测使用。通用层已用合成 fixture 验证；MATR、HUST 与 SNL
已有各自的直接前缀适配器，ISU 与 Tongji 已有受限资格适配器。真实适配器的运行结果按
各来源资格角色隔离，当前仍不训练模型。

取消队员互审后，契约由自动测试、哈希和访问日志执行；这些检查不是独立同行评审，也
不改变“至少 3 个合格独立 source families”数据门。

## 2. 三张物理分离的表

### 2.1 outcome-free cycle long table

必需字段：

| 字段 | 含义 | 硬规则 |
|---|---|---|
| `source_family_id` | 保守同源族 | 同族 campaign 在 LODO 中共同留出 |
| `campaign_id` | 原始实验活动 | 一个 campaign 只能属于一个 family |
| `snapshot_id` | 冻结数据版本 | 每个物理电芯只能对应一个 snapshot |
| `physical_cell_id` | 去重后的物理电芯 ID | 同一 family 内不得跨 campaign 重复 |
| `cycle_index` | 规范化循环坐标 | 从 1 开始的正整数；物理电芯内唯一 |
| `discharge_capacity_ah` | 规范化放电容量 | 有限且大于 0；不得向未来插补 |

该表禁止 `cycle_life`、`l80_cycle`、`RUL`、`total_cycles`、`followup_cycle`、
`event_observed` 等结局或未来长度侧信道。完整物理键为
`source_family_id + physical_cell_id`；`campaign_id` 不是允许重复表示的逃生键。

### 2.2 frozen Q_ref table

每个物理电芯恰好一行，除四个身份字段外必须给出：

- `q_ref_ah`：有限且大于 0；
- `q_ref_rule_id`：逐 campaign 结果前冻结的参考容量/RPT 规则标识。

通用层只使用已冻结的 `Q_ref`，不替不同数据库擅自选择“前 5 周期均值”“额定容量”或
任何其他规则。每个真实适配器必须单独记录规则、缺失处理和原始字段血缘。

### 2.3 L80 outcome table

每个物理电芯恰好一行，保存 `l80_cycle`、`followup_cycle`、`event_observed`、
`is_right_censored`、`l80_threshold=0.8` 和规则 ID。它与前缀特征表物理分离。

冻结的 L80 规则是：

```text
SOH(c) = discharge_capacity_ah(c) / q_ref_ah
L80 = 第一个实际观测到 SOH(c) <= 0.8 的 cycle_index
```

- 不插值、不外推、不做单调修复；越阈值后恢复也仍取第一次真实越阈值；
- 从未越阈值时，`l80_cycle = null`，`followup_cycle = 最后实际观测周期`，并保留为
  右删失；
- 禁止用“最后周期 + 1”伪造完整寿命。

## 3. p=50/100 地标队列

主地标只允许 `p in {50, 100}`。一个电芯进入某个 p 的队列必须同时满足：

1. 有且仅有完整的 `cycle_index = 1..p` 前缀网格；
2. `SOH(p) > 0.8`；
3. 若观察到 L80，则 `L80 > p`；若右删失，则 `followup_cycle > p`。

输出严格拆为：

- `prefix_rows`：只含 `cycle_index <= p` 的 X、Q_ref 与 SOH，不含任何结局字段；
- `outcome_rows`：单独保存事件/删失及 `time_to_event_or_censor`；
- `qualification_summary`：总数、完整前缀、早期 L80、随访不足、合格事件与删失计数。

p=50 与 p=100 是两次独立读取和两条独立幸存者队列，禁止由 p=100 包回切 p=50，亦
禁止默认二者样本相同。

## 4. 直接读取接口

`DirectPrefixReader.read_prefix(p)` 是真实适配器的唯一公共入口。公共层每次只调用一次
指定 p，并校验：

- 适配器声明支持 I/O 时限制读取上限；
- 返回表没有 `cycle_index > p`、结局字段或 snapshot 混入；
- 发布用前缀中每个物理电芯恰有 `1..p`；
- 返回内容生成确定性 SHA-256 `PrefixReadReceipt`。

Receipt 能证明进入公共层的内容，不能证明黑盒存储后端内部扫描了哪些块。因此每个真实
适配器还必须保存查询、reader 参数或等价的底层访问日志。确认路径不得把“完整轨迹先入
内存再裁剪”的旧函数包装成 direct reader。

## 5. family-LODO 分区

目标 `campaign_id` 先解析到唯一 `source_family_id`，再把整个 family 标为 test。共享
原始来源、实验室活动或 wrapper 血缘的其他 campaign 不得留在 train/validation。机器
断言同时检查：

- family 不跨折；
- canonical physical cell 不跨折、也不以不同 campaign alias 重复；
- campaign 不映射到多个 families；
- 留出后仍有 source-training cells。

这一定义按原始实验活动生成折，但以 source family 共同留出防止同源泄漏。

## 6. 只在源训练集拟合的变换

`fit_training_standardizer` 只选择 `split == "train"` 的行计算均值和总体标准差；零方差
特征的 scale 固定为 1。冻结状态包含：

- 特征顺序、位置、尺度和 split 字段；
- 拟合行数、物理电芯数；
- 训练身份集合 SHA-256、训练特征值 SHA-256；
- 整体变换状态 SHA-256。

`apply_training_standardizer` 只应用冻结状态，不读取目标域统计；状态被修改但 hash 未
同步时 fail closed。真实运行还须把 fold ID、输入 snapshot manifest hash 写入运行
receipt。

## 7. 当前代码与合成验证

| 文件 | 作用 |
|---|---|
| `src/lifetwin/data/early_cycle_contract.py` | 三表 schema、身份、禁用字段和事件/删失一致性 |
| `src/lifetwin/data/l80_labels.py` | L80/删失派生及 p-specific 地标队列 |
| `src/lifetwin/data/prefix_readers.py` | p=50/100 直接读取接口与内容 receipt |
| `src/lifetwin/data/early_cycle_split.py` | family 共同留出的 LODO 分区与隔离断言 |
| `src/lifetwin/data/source_transforms.py` | source-train-only 标准化与状态 hash |
| `src/lifetwin/data/integrity.py` | 稳定 JSON/表格 SHA-256 |
| `src/lifetwin/data/snapshot_manifest.py` | 明确文件清单、字节数、SHA-256 与 snapshot 重验 |
| `tests/test_early_cycle_data_pipeline.py` | 17 项合成正常/攻击路径测试 |
| `src/lifetwin/data/development_release.py` | 开发前缀/标签分表、包清单、哈希和授权文件严格校验 |
| `src/lifetwin/data/matr_development_release.py` | MATR 双地标独立源读取与冻结发布计数 |
| `src/lifetwin/data/isu_ilcc_development_release.py` | ISU 双 ZIP 有界流式双地标发布路径 |
| `src/lifetwin/features/early_cycle_landmark.py` | MATR/ISU 共用 outcome-free SOH 特征与序列哈希 |
| `src/lifetwin/experiments/early_cycle_model_grid.py` | 7 类经典候选，仅合成或精确授权执行 |
| `src/lifetwin/experiments/early_cycle_source_cv.py` | 源域内层 CV、模型选择和交叉拟合不确定性 |
| `src/lifetwin/experiments/early_cycle_scores.py` | 歧义、域距离、不确定性和冻结联合权重 |
| `src/lifetwin/evaluation/selective.py` | log-risk、risk–coverage、AURC、随机拒绝和区间指标 |

2026-08-22 定向结果：`17 passed`，Ruff：`All checks passed`。覆盖首次真实 L80、恢复后
不改事件、右删失、前缀/结局分离、后缀扰动、侧信道拒绝、family 共同留出、alias 重复、
结构合法但与曲线不符的 L80 篡改、目标域扰动不改变 scaler、状态篡改、稳定 hash、
p=50/100 分次调用、未来行注入、snapshot 重验、字节篡改、额外文件和路径穿越。

## 8. 2026-08-23 收口状态与不得越过的门

- MATR、ISU 与 Tongji 已分别通过冻结的单来源资格门，3-family 来源数量条件已满足；
  HUST 与 SNL 当前表示按冻结事件门失败，UConn 仍未取得可冻结字节。
- 多化学路线和 family 角色已冻结：MATR/ISU 为 development，Tongji 为
  `process_sealed_same_path_holdout`；这仍不是训练授权。
- Tongji outcome-free V1 包已通过机器门：p50 100 cells/5,000 rows、p100 78 cells/
  7,800 rows、共同 78；原始映射与 key 在仓库外只读封存。目标包仍不可作为模型输入，
  逐电芯真值不得释放。
- MATR/ISU development-release 生成器与精确输出 manifest 已冻结，但因没有
  `TRAIN_AUTHORIZATION`，真实逐电芯开发标签仍不得释放。
- 指标、seed、候选模型与成功/失败条件已冻结；共享特征、7 类 V1 主候选、源域 CV、
  选择性分数、区间、family-LODO、预测 commitment 与聚合式密封评分已通过合成实现。
  Windows CPU 环境和完整协议冻结记录已验证；LSTM/TCN/CyclePatch 按真实结果前修订
  保留为后续复现槽，不进入 V1 主网格。
- 因此不得运行真实数据训练、调参、正式 LODO、H1–H3 或 Tongji 留出评分。

下一合法状态转换是由用户另行决定是否签发与协议冻结 SHA-256 精确绑定的
`TRAIN_AUTHORIZATION.json`。在该文件不存在时，不得运行开发标签发布、真实拟合或
打开 Tongji。任何来源未过权利、身份、计数和 L80/删失门时，都不得为了推进周次而
降低门槛。
