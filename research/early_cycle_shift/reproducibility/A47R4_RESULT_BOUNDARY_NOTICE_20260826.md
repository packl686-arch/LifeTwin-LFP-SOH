# A47R4 边界说明

A47R4 是在 A47R2 结果之后形成的前向工程修订候选，取代 A47R3 候选，但未进入当前指针、未授权读取开发 JSONL、未训练、未预测、未评分。

它修复的内容是：

- outer/inner fold 内的训练集局部中位数插补与缺失指示器；
- 模型与截距基线逐 cell 配对的 OOF 行及 row-pooled NLL；
- lower-quartile/median/upper-quartile 三个确切截距起点、梯度与尺度边界接受门；
- 输入、实现、环境和 run identity 的 fail-closed 绑定。

这些测试与哈希只证明工程合同，不提升当前 `model-ready=0`、`holdout=0`，也不能把 A47R2 的来源内诊断变成预注册或确认性结果。若未来授权执行，必须使用新的不可复用 run reservation 和新的终态目录；A47R2/A47R3 历史文件保持不变。
