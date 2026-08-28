# Tongji 原始 CSV 双地标资格结果 V0

日期：2026-08-23（中国标准时间）  
结论：**冻结的单来源计数门通过；项目训练仍为 No-Go。**

## 汇总结果

| 地标 | 总身份 | 前缀完整 | 前缀不足 | 地标在险 | 地标前/当期已达 L80 | 地标后观察 L80 | 右删失 | 结局缺失 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| p=50 | 130 | 118 | 12 | 100 | 18 | 85 | 15 | 0 |
| p=100 | 130 | 117 | 13 | 78 | 39 | 63 | 15 | 0 |

p50/p100 共同观察 L80 队列为 `63`，两个地标的在险数、观察事件数和共同队列均高于
结果前冻结的 `25`。统一 validator 返回
`declared_qualified_pending_train_policy_gate`，`issues=[]`。

## 执行边界

- 三个官方 cycling ZIP 分别含 66、55、9 个 CSV，合计 130 个复合身份；三个化学分层
  共同计为一个 campaign、一个 `TONGJI_COMMERCIAL_18650` source family；
- p50 与 p100 各自在完整大小、MD5、SHA-256 复核后重新打开并读完 130 个 CSV；每个
  成员均到达 EOF/CRC；
- 每遍处理 56,075,702 个非空数据行；只把原始 `cycle number` 和
  `Q discharge/mA.h` 解析为数值；37,932,982 行因放电容量不满足正有限规则而在行级
  忽略，不是被重复计算的电芯或寿命标签；
- 同一原始周期取正有限放电容量最大值，不重编号、不补点、不插值、不外推、不做单调
  修复；Q_ref 使用论文给出的 3.5/3.5/2.5 Ah 分层名义容量；
- 没有导出逐电芯身份、前缀、容量、L80、总长度、排名或随访；没有读取 BatteryLife
  wrapper 寿命标签，没有训练、调参、正式 LODO 或确认评分。

## 证据文件

- 运行计划：`TONGJI_QUALIFICATION_RUN_PLAN_V0.json`，SHA-256
  `1ba0968d18dc643f064323d15de01015d24193d852783ae31c495f5b40ce7284`；
- 资格汇总：`TONGJI_QUALIFICATION_SUMMARY_V0.csv`，SHA-256
  `3b3db1d0d1f2bb92d98a76dee3b1810121d244e51c97e05000571213eee573d9`；
- 执行审计：`TONGJI_QUALIFICATION_AUDIT_V0.json`，SHA-256
  `40e7ab0e61c8ada5b32a59f667fd2dc80f213d61c68e47bc254aa398358c005b`；
- 汇总验证：`TONGJI_QUALIFICATION_VALIDATION_V0.json`，SHA-256
  `5f6e0e43d33f4d857c872cd56aa97aecd9b4eb5197954997525b6507ec76406d`；
- p50 汇总检查点：`TONGJI_P50_QUALIFICATION_CHECKPOINT_V0.json`，SHA-256
  `992b108d22e191abb7a952054b7ba07c1481fe7b13b0fa7e7f374708ccb3dc72`。

## 项目门解释

Tongji 是第 3 个合格开发 campaign/source family，但其化学体系为 NCA、NCM 与
NCM+NCA，不是 LFP，也不是过程封存确认集。项目已满足“三个保守独立开发 families”的
数量条件，但合格 LFP family 仍只有 MATR，`locked_confirmation_ready=0`。下一步必须先
冻结多化学协议修订、source-family LODO 分区、过程封存留出与 development-label release，
再单独生成 `TRAIN_AUTHORIZATION`；本结果自身不授权训练。
