# LifeTwin V2.1/A35R1：p100 风险集校正、延迟入组与巡检过程重认证

状态：**已前向冻结，待主代理复核摘要；尚无 receipt、effective manifest 或 implementation lock，因此尚未生效。**

冻结时间：2026-08-25 01:51:00（Asia/Shanghai）。这是一份在 A34 计算失败已经完成原子收口、延迟入组方法工程收据完成认证、且生效前独立审查关闭 fail-closed 验证与事务回滚问题之后形成的前向协议。A34 的科学门没有被评价，支持、可比、模型就绪与留出增量均为 0；A34 的失败文件和局部行永远不能成为本协议的输入。

时间线勘误：同一路径曾在 01:26:30 写入一份尚未生效的预冻结内容；其后四个延迟入组方法模块和三个测试在 01:27:05 继续变化，因此该预冻结在 receipt 和 effective manifest 生成前失效。其重建 JSON/Markdown 哈希分别为 `882670a5…621e` 与 `0c9625ce…c521`，从未成为有效协议。该 01:29:30 版本绑定 01:28 完成认证的方法工程收据，不能倒写为 01:26:30 已锁定。

生效前审查修订：01:29:30 内容（JSON `5d98543e…c462`；Markdown `ef176bd1…6b26`）随后被发现仍需补齐全 payload fail-closed 校验和 Windows 多文件事务的持久化 preimage journal、互斥锁及失败回滚，因此同样未收到 receipt、从未生效。01:51:00 版本是当前审查候选。

## 1. 为什么原 A35 候选不能直接生效

原 A35 候选是在 A34 仍运行、结果尚未看见时形成的，但它把 ISU 的“双侧均高于阈值”风险确认当作 p100 风险集，没有把首个 p100 后确认点作为逐行延迟入组时间。A35R1 候选勘误在同样尚未看见 A34 结果时指出了这个缺陷。现在的最终前向协议永久把原 A35 标记为 `superseded_before_effective`，并同时保留 A35 与 A35R1 候选原文件及哈希。

这里必须区分两个统计概念：

- `landmark risk-set correction`：排除在 p100 之前或恰在 p100 已经发生阈值穿越的电芯；
- `delayed entry`：稀疏 RPT 电芯只有在 p100 后右侧确认点仍高于阈值时才被确认进入风险集，因此条件似然必须除以该入组点的生存概率。

事件行使用 `(S(L)-S(R))/S(E)`，右删失行使用 `S(C)/S(E)`。精确 p100 来源的 `E=0`；ISU 无精确 p100 但有双侧确认时，`E=右侧确认锚-p100`。入组延迟、巡检间隔或其他 p100 后信息不得进入预测前缀。

## 2. 固定执行范围

如果且仅如果主代理复核 dry-run 摘要并用完全相同的 digest 激活本协议，开发来源按以下顺序各执行一次：

1. Michigan（40 个 ITT 电芯，精确 p100）；
2. MATR（135 个 ITT 电芯，精确 p100，需要哈希锁定的原开发数据重读）；
3. ISU/ILCC（251 个 ITT 电芯，稀疏 RPT，可能逐行延迟入组）。

四个端点变体固定为 `primary_80`、`persistence_80`、`threshold_79`、`threshold_81`。每个物理电芯、每个变体都必须落入唯一终止原因，并满足 ITT 守恒与 `at_risk = interval_event + right_censored`。同一 run ID 不得重试、续跑或覆盖。

输出键使用可复现 HMAC-SHA256 伪名：密钥由固定 domain、A35R1 effective chain、run ID、source family 和冻结输入哈希确定性派生。A35 候选中的新随机 salt 要求不再继承。该键只是可复现 pseudonym，不是隐私意义上的匿名化，任何公开发布仍需单独治理。

Tongji、RWTH、Stanford/A34 及 A34 局部失败行均不在执行范围内。激活协议不会授权训练、预测承诺、留出数值访问或评分。

## 3. 巡检过程与测量可比性

区间删失似然依赖“给定冻结的来源与 p100 前协变量后，巡检时间相对潜在阈值穿越可忽略”的工作假设；A35R1 不宣称这个假设已经被证明。正式解释前必须审计计划与实际 RPT 时点、缺访/提前终止原因，以及巡检时点与既往容量或工况的关联，并冻结共同稀疏日程、合成入组/日程移动、leave-one-measurement-class 三类敏感性。

支持数量通过不等于测量构造可比，也不等于模型性能。来源在端点重认证后仍要经过独立的测量构造协调门。本协议生效前后的科学计数都保持为：4 个支持来源、3 个历史可比来源、0 个校正后模型就绪来源、0 个区间内部留出来源。

## 4. 激活与可复现边界

激活工具默认只做 dry-run，不写 receipt、manifest、lock 或任何 current 指针。它绑定：

- A34 `FAILED.json`、A34 终态事务与当前事务指针；
- A35/A35R1 两份候选；
- 输入计划与测量构造协调计划；
- 端点内核、时间原点、AFT、离散时间模型、逐行评分五个方法模块及其测试哈希。
- 已认证的 V2 方法工程收据 current pointer、replacement receipt 与 caller-held trust anchor；它们只证明工程追溯，不是科学证据。

dry-run 和 apply 使用冻结协议时间作为唯一内容时间基准，不读取墙钟写入内容；因此相同工作树、相同 current 前置条件会生成完全相同的候选字节。只有主代理明确提供 dry-run 的精确 reviewed digest，工具才允许一次性写入协议证据与协调的 protocol/research/execution/endpoint current 事务；commit pointer 必须最后写入。

Windows 不提供本工作流所需的真正多文件原子替换。本实现使用独占 activation lock、在任何 current 写入前持久化的旧状态 preimage journal、逐写点失败回滚和最终聚合复核。成功时 commit pointer 最后写；失败时必须完整恢复旧 A34 commit 链。若回滚本身失败，lock 与 journal 必须保留并转人工恢复，禁止把混合状态当作有效 current。

工程测试和哈希只证明实现与协议一致，不增加任何电池科学证据，不代表已达到 JCR Q1。
