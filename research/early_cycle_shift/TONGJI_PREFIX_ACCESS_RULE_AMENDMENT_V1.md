# Tongji 前缀访问规则修订 V1

状态：**结果无关结构修订已冻结；V1 真实读取尚未开始；训练与评分 No-Go。**

V0 首次 p50 封存包尝试在确定性序号 15 发现原始 CSV 行顺序不满足“正循环号单调不降”
假设，已按 fail-closed 留痕且同一 package ID 不重试。该失败发生在包创建和预测承诺前；
受限诊断未输出身份，也未读取模型结果或逐电芯结局。

V1 不改变来源角色、Q_ref、80% 阈值、p50/p100、在险条件或最低 25 例门。MATR/ISU 仍为
development，Tongji 仍为 process-sealed same-path holdout，且继续禁止用于模型或阈值选择。
角色锁只把 Tongji 前缀发布政策升级到 V1：
[`SOURCE_FAMILY_ROLE_LOCK_V1.csv`](SOURCE_FAMILY_ROLE_LOCK_V1.csv)。

新的读取规则为：

- 每个 p 前都完整重验三个源 ZIP，并从源文件独立重读；
- 对行顺序不固定的每个 CSV 扫描到 EOF/CRC，只解析所有合法行的 `cycle number` 控制列；
- 只有 `cycle<=p` 才数值化 `Q discharge`；p 后容量与其他字段不数值化、不聚合、不缓存、
  不导出；
- 不导出 p 后行数、最大循环或随访信息，不物化完整目标容量轨迹；
- p100 eligible ID 必须是 p50 子集；包继续只含 opaque ID 与严格 `1..p` 特征。

该例外已写入 `confirmation-prefix-v0.4` 规范，并在首次 V1 真实读取前完成 30 项相关测试
与 Ruff 检查。机器记录见
[`TONGJI_PREFIX_ACCESS_RULE_AMENDMENT_V1.json`](TONGJI_PREFIX_ACCESS_RULE_AMENDMENT_V1.json)。
