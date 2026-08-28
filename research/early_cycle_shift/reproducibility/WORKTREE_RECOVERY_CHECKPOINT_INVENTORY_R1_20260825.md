# LifeTwin 工作树可恢复检查点审计 R1

机器快照时间：2026-08-25 02:51:40.304213+08:00  
机器文件写入时间：2026-08-25 02:51:40.473048+08:00  
机器 JSON SHA-256：`1ce71988a9369581031fd85f11d2a6b8f05b24c8a3a0a6e90831735c8992d295`  
性质：前向只读恢复快照；不是 Git 提交、公开发布、模型性能或 JCR Q1 证据。

## 1. 前向勘误与时间边界

旧版 `WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_20260825.{json,md}` 原样保留，不改写。旧版机器内容写入约 02:42:54，却固定了 02:43:00 的未来快照时间；同时 Michigan `m35r1a1` 实际已于 02:41:39 原子完成。因此旧版只能视为被 R1 取代的历史审计快照，不能作为当前状态证据。

R1 不再手工预填时间。JSON 由审计程序以排他方式首次创建，程序完成只读观察后读取系统时钟；记录时间早于文件实际写入约 0.17 秒。相同输出路径再次执行会 fail closed，不会覆盖。

## 2. Michigan A35R1 终态已纳入恢复闭包

已核验的允许读取对象仅包括 source-specific lock、receipt、run reservation、aggregate、recertification manifest、payload manifest、finalize record 和 `COMPLETE`。审计没有打开两个个体 JSONL，也没有读取 `D:\LFPData` 原始数据。

Michigan 终态应解释为：

- 运行：`MICHIGAN_P100_DELAYED_ENTRY_RECERTIFICATION_V2_1_A35R1_A1`，2026-08-25 02:41:39 完成。
- 支持门：`passed_support_gate`；primary p100 为 40 at risk、40 interval events。
- 统计角色：post-result mechanical development correction，不是确认性证据或模型性能。
- measurement comparability increment = 0。
- model-ready family increment = 0。
- training、prediction commitment 和 holdout scoring 仍未授权。
- planned inspection schedule provenance 尚未建立，共同日程敏感性尚未执行。

因此，“支持数量门通过”和“可比较/可建模来源通过”必须继续分开。Michigan 不能据此把当前 model-ready 来源从 0 提升为 1。

R1 在不读取个体 payload 的前提下核对了五项链路：source receipt 绑定 source lock、reservation hash、`COMPLETE` 绑定 payload manifest、payload manifest 绑定 aggregate、payload manifest 绑定 recertification manifest；全部通过。

## 3. 当前状态指针尚未原子跟进

在 R1 观察时，以下五个当前入口均未提及 `m35r1a1`：

- `research/early_cycle_shift/CURRENT_STATUS.md`
- `CURRENT_RESEARCH_STATE_POINTER.json`
- `EXECUTION_STATUS_CURRENT_POINTER.json`
- `ENDPOINT_RECERTIFICATION_CURRENT_POINTER.json`
- `SOURCE_GATE_CURRENT_POINTER.json`

因此 R1 只能证明 immutable Michigan terminal 已存在并应进入恢复闭包；它不自行替代 current-state transaction。后续必须用新的不可变状态文件和最后写入的事务指针原子收口，旧 preexecution 状态保留为 historical。

## 4. R1 最小恢复闭包

R1 最小闭包为 81 个精确文件：全部存在，2 个已跟踪、79 个未跟踪。机器 JSON 的 `minimum_A35R1_recovery_checkpoint.paths` 对每一项记录了路径、字节数、SHA-256、Git 角色和发布角色。

相较旧版，新增的恢复对象包括：

1. Michigan source-specific implementation lock 与 receipt。
2. lock builder、CLI、adapter、runner、producer evidence 和对应测试。
3. `m35r1a1.reservation/RUN_STARTED.json` 与 `.sha256`。
4. aggregate、recertification manifest、payload manifest、finalize record 和 `COMPLETE`。

九个 Michigan 聚合/生命周期候选文件均标记为 `requires_license_and_content_review`，不是自动公开许可。精确 SHA-256 已记录在机器 JSON；核心终态哈希为：

| 对象 | SHA-256 |
|---|---|
| source lock | `f9bac6ba870618ff99eb72141ff673ff128fef6e44e5d230068d3846f3ce64d7` |
| source receipt | `3a66ea35bece69768a6994decdcd5f8981772304c91e358fc673ffa9c8a85da7` |
| RUN_STARTED | `38ad0ba44b4ba7608ad8091bff5b86e20cabdd857e1f60efda2ead3a64f2a9c2` |
| aggregate | `1419c582ffe783e0ed60b96488f149bd0931ad3530d9938eb4b4406e05df77e4` |
| recertification manifest | `e1898fcdab953d5240dbe86877ad4f1883b8a8fcfc07801b2d8ba65971cfb9fb` |
| payload manifest | `0f478d33318faa007c7da6ec2c9921cc09c7840782d84831765b8a614c47db70` |
| COMPLETE | `5ba66d2ac10d347df26091ecf258133ed596153ac78f7aa9b603cb4e5a2fbbde` |

## 5. 明确禁止进入公共候选的 Michigan 文件

下列四个文件不在最小 tracked/public candidate 闭包中，R1 不记录其内容哈希，不读取其内容：

- `m35r1a1/prefix_inputs_development_only.jsonl`
- `m35r1a1/cell_interval_endpoints_development_only.jsonl`
- `michigan_formation_qualification_v2_a1/capacity_observations_development_only.csv`
- `michigan_formation_qualification_v2_a1/cell_qualification_development_only.csv`

它们含个体级前缀、端点或输入记录。公共复现只能在逐源许可、粒度、伪名可逆性和隐私审查通过后另行决定；当前默认排除。payload manifest 可以保留这些文件的名称、大小和封存哈希作为内部完整性证据，但不能据此公开行数据。

## 6. 工作树与旧发布清单

R1 时点共有 1,929 个未跟踪文件（不计旧版和 R1 的两对审计文件），主要分类为：

| 分类 | 文件数 |
|---|---:|
| 源码、脚本、测试候选 | 635 |
| 协议候选 | 272 |
| Q1 机器结果/状态候选 | 306 |
| 当前状态/索引 | 5 |
| 历史/复现证据 | 298 |
| 正式交付物 | 141 |
| 其他研究材料 | 272 |

旧 A6 paper release inventory 仍有三个当前哈希不匹配：`pyproject.toml`、`CURRENT_STATUS.md`、历史 V3 稿；81 个 R1 最小闭包中有 78 个不在 A6 inventory。A6 继续作为历史 V1 清单保留，但不能用于 A35R1 当前恢复或投稿。

## 7. 不删除文件的下一步

1. 先对 Michigan COMPLETE 后的当前状态做独立一致性复核，再生成新的 current-state transaction；完成标志和事务指针最后写入。
2. R1 的 81 文件作为内部 checkpoint 起点；Michigan 个体 JSONL、输入 CSV、所有 `D:\LFPData` 原始归档保持排除。
3. 等 MATR、ISU 各自形成 source-specific lock 和终态后，以新快照前向追加，不能回写本 R1。
4. 新建 A35R1 对应的 release policy/manifest，逐文件 allowlist；不要整批添加 `q1_v2_outputs`。
5. 在干净克隆中复跑协议验证、状态一致性和允许公开的聚合重建。未经用户明确要求，不提交、推送或发布。

## 8. 验证

- 恢复审计测试：6 passed。
- 新增/修改审计代码：Ruff 通过。
- 81 个最小文件：0 missing，全部带 SHA-256。
- Michigan 聚合终态链检查：全部通过。
- 两个个体 JSONL 内容读取：false。
- `D:\LFPData` 原始数据读取：false。

这些验证属于工程与证据治理，不增加模型准确性、跨来源可比性、外部验证或 JCR Q1 就绪度。
