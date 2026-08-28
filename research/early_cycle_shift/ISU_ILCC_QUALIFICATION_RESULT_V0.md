# ISU-ILCC v2 双地标资格结果 V0

运行完成：2026-08-23（Asia/Shanghai）  
结果：**单来源计数门通过；项目训练仍 No-Go**

## 冻结规则

- p=50 与 p=100 分别执行独立全量归档重读；
- Q_ref 固定为官方额定 0.25 Ah；
- L80 只认 raw RPT C/5 放电容量首次实测 `<=0.20 Ah`；
- 不插值、不外推、不单调修复，不使用 `capacity_fade`、`Q_interpolated` 或包装器寿命标签；
- 每个前缀及 p50/p100 共同队列的最低观察 L80 门均为 25；
- 只输出聚合计数，不导出逐电芯身份、L80、总长度或随访。

## 聚合结果

| 地标 | 总电芯 | 前缀完整 | 前缀不完整 | 地标在险 | 观察 L80 | 右删失 | 结局缺失 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 251 | 251 | 0 | 251 | 203 | 46 | 2 |
| 100 | 251 | 247 | 4 | 247 | 203 | 40 | 4 |

p50/p100 共同观察 L80 为 203，超过冻结的 25 例门。两行均通过三条计数守恒，聚合
validator 返回 `declared_qualified_pending_train_policy_gate`，`issues=[]`。

## 运行与访问审计

- 两次完整归档哈希复核、两次独立地标归档重读；
- 每次地标均打开并读完 251 对 Cycling/RPT 成员；
- 每个打开成员都读到 EOF/CRC；
- 未物化 QV 或数值时序，未打开派生 `capacity_fade`/`Q_interpolated`；
- 未打开或执行 `.m`，未执行下载的处理代码；
- 个体 L80 只在受限 guardian 内短暂计算，未写入文件；
- 没有训练、调参、正式 LODO 或确认评分。

关键文件：

- [`ISU_ILCC_QUALIFICATION_SUMMARY_V0.csv`](ISU_ILCC_QUALIFICATION_SUMMARY_V0.csv)，
  SHA-256 `4754305ebf79dbff9d89656a73ab1a08630bf9550fb4b3681c8b9ca25f55b513`；
- [`ISU_ILCC_QUALIFICATION_AUDIT_V0.json`](ISU_ILCC_QUALIFICATION_AUDIT_V0.json)，
  SHA-256 `2834f0b1543bb1771120535cd1c5ba49477f4b760f265fa48bc1a547c3b63d2a`；
- [`ISU_ILCC_QUALIFICATION_VALIDATION_V0.json`](ISU_ILCC_QUALIFICATION_VALIDATION_V0.json)，
  SHA-256 `2c954dd2e2b7af946a972a808ec0b81d49f28f9d4134bcbc4064c27425527cfa`。

## 项目级含义

ISU-ILCC 是 NMC/石墨 campaign，不增加合格 LFP family；并继续与 UConn 候选保守使用
`source_family_id=UCONN_ISU_ILCC_AGING`，不得把两者当成独立折。当前项目因此只有
两个已资格开发 families（MATR、UConn/ISU family），且没有可锁定确认集；尚不满足
至少三个独立 families 的训练门，`training_authorized=false`。

