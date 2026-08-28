# 多化学路线结果前修订 V0

版本日期：2026-08-23  
状态：**路线与来源角色已冻结；训练、正式 LODO 与留出评分 No-Go**

## 1. 为什么触发修订

第 3–4 周资格门得到三个合格且保守独立的 source families，但它们不是三个 LFP 数据集：

| campaign | source family | chemistry domain | 共同 p50/p100 观察 L80 | 冻结角色 |
|---|---|---|---:|---|
| MATR Severson 2019 | `MATR_A123_FASTCHARGE` | LFP | 83 | development |
| ISU-ILCC 2024 | `UCONN_ISU_ILCC_AGING` | NMC | 203 | development |
| Tongji 2022 | `TONGJI_COMMERCIAL_18650` | NCA、NCM、NCM+NCA | 63 | process-sealed same-path holdout |

因此主问题改为显式标注 chemistry domain 的跨公开数据集可充电电池循环寿命预测，
不再允许 LFP 专属主张。Tongji 的三个化学档案仍只算一个实验 family，不能拆成三个
LODO 折或三个独立证据。

## 2. 来源角色与 LODO

- MATR 与 ISU 是唯一 development families；只有独立的训练授权记录存在后，才可释放
  它们的逐电芯前缀和训练标签。
- development-only LODO 包含两个折：MATR family 留出时只用 ISU family 作源训练，
  ISU family 留出时只用 MATR family 作源训练。目标折标签不得参与表示、归一化、模型、
  阈值或选择器选择。
- 两个开发折的方向若不一致，则相应假设不成立；不得用 Tongji 结果救援调参。
- 所有开发选择冻结后，最终拟合才可同时使用 MATR 与 ISU，并把冻结流水线一次性应用于
  Tongji。

MATR 相关活动必须随 MATR family 共同留出；UConn 候选必须随 ISU family 共同留出。
聚合平台、wrapper 或分段文件不能形成额外折。

## 3. Tongji 过程封存规则

Tongji 因为是在两个开发 families 之后第一个按结果无关规则通过资格门、且未导出逐电芯
身份或 L80 的独立候选，被结果前锁为 `process_sealed_same_path_holdout`。该选择不依据
任何模型表现。资格阶段已暴露的 85/63/63 聚合计数必须在论文中披露。

在训练授权前必须先生成并验证仅含 opaque ID、严格 `1..p` 前缀和允许元数据的 Tongji
前缀包。该包不得含逐电芯 L80、随访长度、事件状态、原始成员名或其他未来侧信道。
预测配置、代码、环境、eligible opaque-ID 承诺和评分脚本全部冻结后，才允许一次性释放
真值并评分。该结果最多称为 **process-sealed retrospective holdout evaluation**，不是
外部确认，也不是人员独立盲测。

Tongji 不允许 few-shot 校准。H3 若后续执行，必须建立新的目标角色，并把适配、Conformal
校准与最终测试电芯物理隔离，不能与 Tongji 的 zero-label 留出结果混合。

## 4. chemistry 压力测试

leave-one-chemistry-out 仅作为预注册的可行性门控敏感性分析，不替代 source-family
LODO。每个设置必须至少保留两个源训练 families，且每个地标至少有 25 个真实观察目标
事件；排除必须按整个 family 保守执行。若条件不可满足，只报告 `not_estimable`，不得
改成随机划分、拆 Tongji 分层或降低门槛。

## 5. 失败与停止规则

- 预测承诺前若 Tongji 前缀包失败：停止，并生成新版本角色锁；只有经过完整独立资格的
  RWTH、再到 Stanford 才可按既定顺序考虑，不能直接替换。
- 预测承诺或评分开始后若失败：本次留出尝试记为终止；不得更换确认目标、阈值或方法。
- 当前没有 `TRAIN_AUTHORIZATION`，所以不得训练、调参、正式运行 H1–H3 或读取 Tongji
  逐电芯留出真值。

## 6. 机器冻结对象

- 规范记录：[`MULTI_CHEMISTRY_ROUTE_AMENDMENT_V0.json`](MULTI_CHEMISTRY_ROUTE_AMENDMENT_V0.json)
- 来源角色锁：[`SOURCE_FAMILY_ROLE_LOCK_V0.csv`](SOURCE_FAMILY_ROLE_LOCK_V0.csv)
- 规范内容 SHA-256：
  `e1ed489608ffadaf8a73f2a0fbaa913ab148b9f786f0c1fc1922e18b53c08582`
- JSON 文件 SHA-256：
  `f2e1885f2a341a2f6a950182da7688baf2a77927f2bdd19ab1fd6e58d7f0a9e5`
- 角色锁文件 SHA-256：
  `1d8ced2759caffa3081299f69ec537839fb9e652a6b0ec3d647ea3e9e9a9f26f`

这些对象只冻结路线、角色和后续门禁，不构成模型或标签释放授权。
