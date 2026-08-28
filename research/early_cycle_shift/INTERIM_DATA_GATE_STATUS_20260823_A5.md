# 第 5–8 周阶段门 A5

日期：2026-08-23。结论：**第 5–6 周授权前工程已完成，第 7–8 周仅合成实现已启动；真实训练仍 No-Go。**

机器状态：[`INTERIM_DATA_GATE_STATUS_20260823_A5.json`](INTERIM_DATA_GATE_STATUS_20260823_A5.json)，内容 SHA-256 `4c7760a0755c0c11a11a3ca351573232a2b7cfa3c2381858dc168cce77b22b98`。

## 已关闭的门

- MATR/ISU 开发包生成器、精确文件清单、源快照和预期计数已冻结；
- 缺少授权时先于任何原始路径访问失败关闭；
- 指标、五组模型 seed、分区 seed、区间 seed、bootstrap/random/tie seed 和候选模型库存已冻结；
- 共享特征、7类经典候选、源域内层 CV、交叉拟合预测/不确定性、歧义/域/不确定性分数、AURC 与90%源域区间已有合成实现；
- 108 项集成测试通过，Ruff 全部通过；其中模型拟合仅发生在 `SYNTHETIC_` 身份 fixture。

## 仍未关闭的门

- 真实 MATR/ISU 开发包和逐电芯标签尚未生成；
- family-LODO 总编排、预测 commitment、与开发路径物理分离的密封评分器尚未完成；
- LSTM/TCN 的固定 PyTorch 环境以及 BatteryLife CyclePatch 精确适配尚未完成；
- 最终环境锁、`PROTOCOL_FREEZE_RECORD` 与真正的 `TRAIN_AUTHORIZATION.json` 均不存在；
- Tongji 输入、真值与评分继续全部关闭。

因此 A5 只证明设计和部分软件门已经就绪，不能解释为数据发布、训练、正式 LODO、H1–H3 或留出评分授权。
