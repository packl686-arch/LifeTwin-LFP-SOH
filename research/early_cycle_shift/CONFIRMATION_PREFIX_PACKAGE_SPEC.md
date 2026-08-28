# Confirmation Prefix Package 规范

版本：`confirmation-prefix-v0.4`  
状态：接口与机器校验草案；没有创建、打开或发布真实确认前缀。

## 1. 目录与冻结对象

```text
confirmation_prefix_<package_id>/
  package_manifest.json
  feature_schema.json
  prefix_p050.csv
  prefix_p100.csv
  hashes.sha256
```

V0.2 冻结为 UTF-8 CSV 长表，一行对应一个 opaque cell 的一个物理循环。每个合格电芯
必须恰好包含 `1..p`，两个前缀文件使用同一 opaque ID 命名空间。Parquet 支持须另开版本，
不能在正式包中临时替换格式。

包中只能有上述 5 个普通文件，不得包含目录、软链接、原始 ID 映射或隐藏辅助文件。
`hashes.sha256` 精确覆盖 manifest、feature schema 和两个前缀 CSV；manifest 内的
`all_file_sha256` 覆盖 feature schema 和两个 CSV，避免自引用哈希。

## 2. `package_manifest.json` 必填字段

```text
package_schema_version
package_id
role_lock_id
campaign_id
source_family_id
snapshot_id
snapshot_sha256_or_md5
minimum_sample_gate_id
qualification_summary_sha256
rights_record_id
crosswalk_sha256
prefix_definition
feature_schema_id
opaque_id_namespace
physical_cell_count
prefix_p50_row_count
prefix_p100_row_count
prefix_p50_cell_count
prefix_p100_cell_count
common_opaque_cell_count
created_at_utc
created_at_asia_shanghai
gate_executor_id
custody_mode
generator_artifact_sha256
environment_lock_sha256
opaque_id_map_sha256
access_log_sha256
all_file_sha256
access_exposure_record_ids
release_gate_assertions
```

`minimum_sample_gate_id` 固定为 `MAIN_LODO_MIN25_V0_20260822`。p=50、p=100 和共同
opaque cohort 均不得低于 25 个电芯。`prefix_definition` 固定为：

```json
{
  "p50": "cycles_1_through_50",
  "p100": "cycles_1_through_100",
  "p50_generation_mode": "direct_read_cap_50",
  "p100_generation_mode": "direct_read_cap_100"
}
```

`release_gate_assertions` 必须恰好包含并逐项为 `true`：

- `campaign_family_crosswalk_frozen`；
- `rights_record_verified`；
- `qualification_gate_passed`；
- `access_exposure_record_frozen`；
- `source_only_transforms`；
- `no_individual_outcomes_in_package`；
- `p50_generated_with_direct_read_cap`；
- `p100_generated_with_direct_read_cap`。

`custody_mode` 只能是 `process_sealed_same_path` 或 `external_custodian`。这些字段是可追责
声明，不是机器可以独立证明的事实；结构校验通过后仍须满足冻结的发布策略。原始 cell ID
到 opaque ID 的映射单独封存，只将映射文件 SHA-256 登记到 manifest，映射本身不得进入
包或建模工作区。

## 3. `feature_schema.json`

顶层字段固定为：

```text
feature_schema_version
feature_schema_id
file_format
encoding
layout
source_only_transform_fit
target_batch_statistics_included
columns
```

其中 `file_format=csv`、`encoding=utf-8`、
`layout=long_one_row_per_cell_cycle`、`source_only_transform_fit=true`、
`target_batch_statistics_included=false`。每列必须登记 `name / dtype / unit / role /
source_time_scope`。

三个必备列是：

| name | dtype | role | source_time_scope |
|---|---|---|---|
| `opaque_cell_id` | string | identifier | identifier |
| `cycle_index` | integer | index | at_cycle |
| `prefix_p` | integer | prefix_marker | at_or_before_cycle |

其他允许信息仅限截至该循环可获得的容量/SOH、充放电时间、曲线派生特征，地标时已知的
温度、倍率、DoD、协议、化学体系，以及测量质量、缺失标记和单位。所有表示、归一化与
填补参数只能由源训练数据拟合。

## 4. 禁止字段与侧信道

- 原始 cell ID、原始路径或含寿命语义的文件名；
- p 后轨迹、总循环数、文件末行索引、最终容量、L80、EOL、删失终点；
- BatteryLife 等预计算 life label；
- 按寿命排序的 ID、结果相关排除原因或可反推结局的缓存键；
- 用完整目标轨迹拟合的参数或全目标批次归一化统计。

生成器必须从受限读取器直接生成 p=50 与 p=100；禁止先物化 p=100 或完整轨迹再裁剪
p=50。对物理存储按循环有序、支持谓词下推的来源，I/O 必须在 p 处停止。对 Tongji 这类
已经由冻结失败记录证明行顺序不满足该假设的扁平 CSV，允许逐成员扫描到 EOF，但每行只
解析 `cycle number` 控制列；仅当 `cycle<=p` 时才可数值化 `Q discharge`，p 后容量和
其他字段不得数值化、聚合或导出。两个 p 仍须独立从源文件重新读取，不能共享完整轨迹或
容量缓存。该例外必须在首次 V1 读取前以新 package ID、角色锁修订、代码哈希和访问日志
冻结。

机器校验会检查字段名、完整循环网格、`cycle_index<=p`、计数、文件库存和哈希，但不能
证明一个伪装名称的数值不含结局，也不能观察底层控制列投影，因此生成器代码审计与过程
封存仍是硬门。

## 5. 发布门与校验命令

只有以下全部存在，自动发布策略才可考虑发布确认前缀：

1. 唯一 snapshot 与 campaign/family crosswalk；
2. 权利与派生结果使用记录；
3. 冻结资格 summary 通过最低样本门；
4. 至少一份冻结的访问/暴露记录；
5. feature schema、受限读取生成器和环境锁的不可变副本；
6. 包内容扫描、完整行数/ID 校验和 SHA-256 清单；
7. 机器校验为 `valid_pending_release_policy_gate`，再由冻结的发布策略签发。

```powershell
.\.venv\Scripts\python.exe scripts\validate_confirmation_prefix_package.py `
  <confirmation_prefix_package_directory>
```

校验器无论通过与否，都把 `training_authorized`、
`confirmation_prefix_release_authorized` 和 `confirmation_scoring_authorized` 保持为
`false`；队员互审或签字不是发布条件。`process_sealed_same_path` 只能产生过程封存的
回顾性留出证据；只有 `external_custodian` 实际执行一次性评分时才可升级称外部确认。
任何 snapshot、ID 映射、schema 或生成器变化都会产生新 package ID，并使旧预测不可
用于新包。
