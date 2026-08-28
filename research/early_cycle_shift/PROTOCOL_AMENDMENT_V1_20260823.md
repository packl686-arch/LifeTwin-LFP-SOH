# 第7–8周无结果协议修订 V1

冻结时间：2026-08-23（真实开发发布、真实训练和科学结果之前）  
机器记录：`PROTOCOL_AMENDMENT_V1_20260823.json`

## 结论

V1 的可执行主模型网格固定为 7 类：源域观察寿命中位数、Ridge、Elastic Net、
Random Forest、HistGradientBoosting、Gaussian Process 和 log-normal AFT。

原设计中的 LSTM、TCN 与 BatteryLife cycle-patching 强模型槽不被删除，也不冒充已完成：
它们改为后续复现槽，`V1 primary_grid_eligible=false`。这项修订发生在任何真实开发
标签释放、真实拟合、正式 LODO 或 Tongji 留出打开之前，不依据科学结果作出。

## 为什么必须修订

1. 当前项目 `.venv` 没有 PyTorch；BatteryLife 固定提交的 `requirements.txt` 明确固定
   `torch==2.4.1`。未经安装与合成烟测，不能声称 LSTM/TCN 已进入可复现主网格。
2. BatteryLife 固定提交的 `models/CPTransformer.py` 接收
   `[batch, early_cycle, fixed_len, variables]` 的逐循环曲线张量；官方运行配置使用每循环
   电流、电压、容量曲线。本项目冻结的 MATR/ISU 发布只含循环级容量、Qref 与 SOH，
   不能无损构造官方输入。
3. 用 SOH 向量写一个“像 Transformer 的替代物”不等于精确复现；直接使用 BatteryLife
   life label 又与本项目“真实达到 L80，否则右删失且不外推”的标签规则冲突。

官方核验入口：

- [BatteryLife 固定提交](https://github.com/Ruifeng-Tan/BatteryLife/tree/3b17bb53202e10711deae0448c91f84144bb3dd9)
- [CPTransformer 实现](https://github.com/Ruifeng-Tan/BatteryLife/blob/3b17bb53202e10711deae0448c91f84144bb3dd9/models/CPTransformer.py)
- [CPTransformer 运行配置](https://github.com/Ruifeng-Tan/BatteryLife/blob/3b17bb53202e10711deae0448c91f84144bb3dd9/train_eval_scripts/CPTransformer.sh)
- [固定依赖](https://github.com/Ruifeng-Tan/BatteryLife/blob/3b17bb53202e10711deae0448c91f84144bb3dd9/requirements.txt)

## 没有改变的内容

p50/p100、family-LODO、25 个观察事件门、主误差、campaign-macro、AURC、80%接受率、
90%区间、全部 seed、删失规则、H1–H3 判定和 Tongji 封存角色均不变。修订本身不生成
`TRAIN_AUTHORIZATION`，也不授权打开留出输入、真值或评分。

若未来重新加入三项深度/强模型，必须在查看 V1 真实结果之前另开协议版本，完成固定
环境、精确代码与超参数哈希、逐循环曲线字段资格、来源专属归一化和标签隔离验证；
不得在看到结果后补模型以追求更好数字。
