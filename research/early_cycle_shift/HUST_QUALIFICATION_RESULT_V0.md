# HUST p=50/100 资格结果 V0

执行日期：2026-08-22  
判定：`blocked_by_frozen_observed_event_gate`  
训练授权：`false`

## 结论

HUST 当前 Zenodo v11 处理快照已通过字节、77 个物理 ID、schema、固定 Q_ref、两个独立
前缀包和计数守恒检查，但**没有任何一节处理轨迹实际记录到 SOH <= 80%**。因此不能把
BatteryLife 的预计算/外推 life label 当作观察 L80，也不能满足每个地标至少 25 个观察
事件的预注册门。

| 地标 | 物理电芯 | 完整前缀 | 地标在险 | 观察到的地标后 L80 | 右删失 | 资格结果 |
|---:|---:|---:|---:|---:|---:|---|
| 50 | 77 | 77 | 77 | 0 | 77 | Fail |
| 100 | 77 | 77 | 77 | 0 | 77 | Fail |

两地标共同观察 L80 数为 0；冻结门要求至少 25。门槛没有下调，Q_ref、阈值或事件定义也
没有在结果返回后修改。

## 已完成的工程门

- `Q_ref` 固定为论文给出的额定容量 1.1 Ah；每周期容量取
  `max(discharge_capacity_in_Ah)`。
- p=50 与 p=100 分别从 1.4 GB 冻结快照重新读取，共 154 次 primitive-only 对象解析；
  两套包物理分开，p=50 不是从 p=100 回切。
- p=50 包为 3,850 行、77 节、最大循环 50；p=100 包为 7,700 行、77 节、最大循环 100。
- 两个 `DirectPrefixReader` 回执均为完整 `1..p` 网格；包内没有 L80、最终随访、总循环
  数或 life label。
- 前缀包只保存在系统临时目录，项目中只保留规则、哈希、读取回执和 campaign 级汇总。

## 机器证据

- 规则文件：[`HUST_QUALIFICATION_RULE_V0.json`](HUST_QUALIFICATION_RULE_V0.json)，文件
  SHA-256 `ebda14c694a02b887f773e24826d860626c869d15cab371468a9c6e9d6085118`，
  规范内容哈希 `b5144266d7439c939a4bf38ead6079b82ec452af97b07fd9db0ed3334e3a20aa`。
- 聚合表：[`HUST_QUALIFICATION_SUMMARY_V0.csv`](HUST_QUALIFICATION_SUMMARY_V0.csv)，
  SHA-256 `16b6cbe31b04d6f11b800a75c88ca405869c6d8794d4e72ccca3111e001427cf`。
- 受限执行审计：
  [`HUST_PREFIX_RELEASE_AUDIT_V0.json`](HUST_PREFIX_RELEASE_AUDIT_V0.json)，SHA-256
  `65577bed26f3ad84345072c20c82154bc33bcf231c9783f98012945c6460e839`。
- 独立聚合校验：
  [`HUST_QUALIFICATION_VALIDATION_V0.json`](HUST_QUALIFICATION_VALIDATION_V0.json)，
  状态 `blocked_as_designed`，0 schema/守恒错误，SHA-256
  `e79952c175bf4b639faebeace6b8c7206e9496c6a291cde1cfd6f434b2745a2a`。

## 后续角色

当前处理快照不能成为主 LODO 事件折，也不能成为过程封存确认集。若以后获得并选择原始
Mendeley 快照，必须作为新 snapshot 从权利、字节、ID、规则和观察事件全量重审；不得
读取 BatteryLife 外推标签或调整 80%/25 例门补足。现有前缀包最多保留为未来获授权后的
无标签域适配或删失压力测试输入，本轮仍不训练。
