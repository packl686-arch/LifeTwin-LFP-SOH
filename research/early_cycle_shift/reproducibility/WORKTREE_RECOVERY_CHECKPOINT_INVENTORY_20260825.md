# LifeTwin 工作树可恢复检查点审计

审计时间：2026-08-25 02:43（Asia/Shanghai）  
审计性质：只读分类与恢复规划；不是 Git 提交、发布包、科学结果或 JCR Q1 证据。  
机器清单：`WORKTREE_RECOVERY_CHECKPOINT_INVENTORY_20260825.json`

## 1. 结论先行

当前工作树还不能由干净克隆恢复。A35R1 虽已生效，但本审计给出的最小“当前协议 + 状态 + 方法验证”闭包共有 65 个精确文件：仅 2 个已在 Git 跟踪，63 个仍未跟踪。旧 A6 论文发布清单仍能核验自己的历史成员与哈希，但它早于 A35R1，不能充当当前恢复清单或当前投稿清单。

本轮没有删除、移动、暂存、提交、推送或发布任何用户文件，也没有把 `D:\LFPData` 纳入仓库。只新增了窄范围临时目录忽略规则、一个只读审计器、测试和本报告。

科学边界不变：校正后 model-ready development family = 0，interval internal holdout family = 0，没有 V2 模型、强基线或留出评分结果；工作树整理不提高证据等级。

## 2. 为什么“约 542 项”与“10,048 个文件”都曾成立

Git 默认把未跟踪目录折叠成一项，因此同行审查看到的约 542 项是目录级视图。审计开始时展开到文件级后得到：

| 指标 | 忽略规则补齐前 | 当前快照 |
|---|---:|---:|
| 展开的未跟踪文件 | 10,048 | 1,919（不计本 JSON/MD 两文件） |
| 根目录测试临时文件 | 8,142，约 92.19 MiB | 已被窄规则忽略，但未删除 |
| 折叠状态项 | 619 | 551 |
| Git 目录访问警告 | 2 | 0 |
| 已跟踪但修改 | 1 | 2（`.gitignore`、`pyproject.toml`） |

两个原访问警告来自：

- `.tmp_pytest_execution_v4_prefreeze_20260823_001/`
- `.tmp_pytest_execution_v5_postfreeze_20260823_001/`

本轮没有尝试改权限或读取其内部内容。`.gitignore` 新增的规则只覆盖根目录测试/文档构建临时树；故意没有忽略科学运行使用的 `*.inprogress-*`，以免隐藏运行中或失败的证据。

磁盘上仍保留 92 个符合这些临时命名规则的根目录。它们只是从 Git 状态噪声中移除，不等于删除或归档。

## 3. 当前未跟踪内容分类

| 分类 | 文件数 | 约 MiB | 处置角色 |
|---|---:|---:|---|
| 源码、脚本、测试候选 | 635 | 30.65 | 只按当前锁和依赖闭包精确纳入，不能整目录盲加 |
| A35R1 及历史协议候选 | 272 | 0.68 | 当前协议精确纳入；旧 amendment 保留为 historical lineage |
| Q1 状态/机器结果候选 | 296 | 6.48 | 必须逐文件允许；禁止整目录加入，防止个体行/局部失败载荷混入 |
| 当前状态/交付索引 | 5 | 0.02 | 当前指针及其目标应作为恢复入口 |
| 历史/复现证据 | 298 | 84.87 | 保留但标 historical/superseded，不作为当前科学结果 |
| 正式 DOCX/PDF 等交付物 | 141 | 45.39 | 与论文复现包分离，可进入内部交付归档 |
| 其他研究材料待定角色 | 272 | 1.54 | 先定 canonical/historical/sensitive，再决定 |

分类规则是保守规则：落入“机器结果候选”不代表可公开或应跟踪，只表示需要逐文件内容和许可审查。

## 4. 建议的最小 tracked 候选闭包

机器 JSON 的 `minimum_A35R1_preexecution_checkpoint.paths` 已逐项列出 65 个精确路径、存在性和 Git 状态。全部文件当前存在。建议按以下组建立一个**内部可恢复检查点**，而不是直接公开：

1. 环境与排除边界：`.gitignore`、`pyproject.toml`、`uv.lock`。
2. A35R1 有效协议：正式 JSON/MD、receipt、effective manifest、protocol-wide implementation lock、A35/A34 必需的前向血缘。
3. 唯一当前状态：`CURRENT_STATUS.md`，protocol/execution/research/source/endpoint/transaction pointers，以及这些指针所指向的 JSON/MD 和事务日志。
4. 方法实现与测试：只采用 A35R1 implementation lock 中三个 `authenticated_*_files` 集合的精确路径，并保留其哈希。
5. 方法工程收据：当前 receipt pointer、V2 receipt 与 trust anchor。
6. 失败留痕：只纳入 A35R1 锁明确绑定的 A34 `FAILED.json` 和必要 closeout transaction；不要纳入 A34 局部个体 ledger、endpoint JSONL 或零字节 prefix。
7. 本次恢复审计：只读模块、CLI、测试、JSON 和本报告。

这只是 A35R1 **preexecution** 的最小验证闭包，不是最终模型复现包。Michigan 的 source-specific adapter/runner/lock/result 应只在其原子完成并通过内容边界审计后，以新版本精确追加；不能现在把正在形成的目录整批加入。

## 5. 旧发布政策与清单漂移

`PAPER_RELEASE_POLICY_V2_20260823.json` 与 A6 清单的政策哈希、inventory 自身哈希仍匹配；A6 是 171 文件、只做哈希清点且未复制/发布的历史 V1 候选。这一点可以保留。

但它已不是当前清单：

- 当前文件中有 3 个 A6 成员发生哈希变化：`pyproject.toml`、`CURRENT_STATUS.md`、历史稿 `LIFETWIN_FULL_MANUSCRIPT_V3_20260823.md`。
- A6 记录生成时有 6,739 个未跟踪文件；当前经窄范围忽略后为 1,919。两者属于不同工作树时点。
- 65 个当前最小闭包中，62 个不在 A6 inventory；A6 没有覆盖 A35R1 协议、事务指针、延迟入组方法与当前状态。
- A6 仍把 V3 两来源 complete-case 稿作为 canonical paper，而该稿现已是 historical/superseded。

因此不能重用 A6 并声称“当前发布可复现”。后续需要新的显式 policy/manifest 版本：逐文件列出当前稿、补充材料、协议、聚合机器结果、源码和测试；新增任何无关草稿时成员集合不得漂移。内容筛查必须准确称为 schema/key/value-pattern screen，并保留独立人工复核，不能称全面隐私审计。

## 6. 大体积、原始与潜在私有数据边界

`D:\LFPData` 存在且位于工作区之外。只读人工核查仅看了顶层，共 34 个条目；本审计脚本不递归枚举、不复制、不哈希整树。所有内容统一归为 `large_raw_or_private_local_data_excluded`，不得加入 Git 或公共论文包。

现有仓库收据还表明，至少三个大归档合计 20,966,423,905 bytes（约 19.53 GiB）：RWTH 5,444,154,862 bytes、Farasis 8,988,222,015 bytes、Stanford 6,534,047,028 bytes。它们只能保留在外部本地保管区；公共可访问不等于有再分发权。复现包最多提供一手下载地址、固定版本/哈希、许可说明和数据获取脚本；未经逐源许可核验，不提供原始字节、个体标签、前缀行或预测行。

Tongji 仍是同任务保管、聚合资格已暴露的 process-sealed internal holdout candidate。其个体输入、真值和评分产物不能因“建立检查点”而进入公开或开发路径。

## 7. 干净克隆当前不能重建的缺口

1. 65 个最小闭包仅 2 个已跟踪；当前 HEAD `7bd6efaa67dfeeefb6bbf2cb8f3d28dd85b45766` 的干净克隆会缺失其余 63 个。
2. `pyproject.toml` 已修改，而 `uv.lock` 仍未跟踪；依赖声明与锁文件需要作为同一环境单元冻结，不能只提交其中一个。
3. A6 论文 release policy/manifest 不覆盖 A35R1，也不覆盖当前方法和状态。
4. 尚未从干净克隆实际运行 A35R1 validator、状态一致性校验和 source-specific runner；依赖导入闭包仍需用真实 clean-clone 试验确认。
5. Michigan source-specific lock 和首次端点重认证尚未成为当前终态，本报告不能替代它们。
6. 原始数据在仓库外，且许可/下载可持续性尚需逐来源说明；不能靠本机绝对路径复现。
7. `.git/info/exclude` 含本地工作说明和竞赛资料排除项，它是本机状态，不会随克隆传播；它不应承担论文复现所必需的排除策略。

## 8. 不删除文件的安全收口顺序

1. 让当前 source-specific lock/执行链按协议自然完成；在有 `*.inprogress-*` 时不做发布快照。
2. 运行当前状态一致性校验，核对所有 pointer、transaction、receipt 和实现哈希；失败时先前向修正，不改写历史。
3. 从机器 JSON 的 65 路径起步，追加已原子完成的 source-specific 精确文件；对 `q1_v2_outputs` 采用 allowlist，绝不整目录纳入。
4. 对候选逐项做许可、个体粒度、隐藏 ID/结局、绝对路径、二进制元数据和 SVG 文本审查；区分内部恢复包与公共复现包。
5. 建立新的 current release policy/manifest，绑定干净 revision、精确成员集合和内容哈希；旧 A6 保留为 historical。
6. 在新的临时干净克隆中，仅凭跟踪文件和公开数据说明重建协议验证、状态审计、表图与聚合结果。记录命令、环境、退出码和哈希。
7. 干净克隆通过后，再由用户决定是否提交、推送或公开。当前没有执行这些动作。
8. 92 个已忽略临时目录可以继续原地保留；若以后要释放磁盘，应另做精确路径、占用量和恢复价值核对，不能在本检查点任务中顺手删除。

## 9. 本轮验证

- `tests/test_reproducibility_checkpoint.py`：4 passed。
- 新增模块、CLI 与测试：Ruff 通过。
- 补充忽略规则后，Git 状态不再出现两个 permission denied 警告。
- 机器 JSON 可解析，65 个最小候选全部存在，且没有未归一化的 `..` 路径。

上述测试只证明清点器和分类规则按设计工作，不增加任何电池科学证据或投稿等级。
