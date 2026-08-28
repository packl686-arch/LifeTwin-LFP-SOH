# HUST 处理快照身份与传输审计 V0

日期：2026-08-22  
当前状态：`current_processed_snapshot_failed_observed_event_gate`  
允许角色：`development_unlabeled_or_censoring_only`  
训练授权：`false`

## 已关闭的部分

1. 原始 Mendeley v2 条目说明 77 个 LFP/石墨商业 18650 电芯，许可为 CC BY 4.0；
   BatteryLife Zenodo 处理记录也为 CC BY 4.0。
2. 对官方 `HUST.zip` 的最后 131,072 字节执行经典 ZIP 中央目录解析，得到：
   - 78 个条目；
   - 1 个 `HUST/` 目录；
   - 77 个非空 `.pkl`；
   - 77 个唯一 `HUST_<raw-id>.pkl` basename；
   - 压缩条目总字节 1,393,231,080，解压后声明总字节 4,135,274,378。
3. 77 个 basename 与 BatteryLife 当前官方仓库提交
   `3b17bb53202e10711deae0448c91f84144bb3dd9` 的 `DISCHARGE_RATES` 键完全一致；脚本明确
   使用 `cell_file.stem` 并输出 `HUST_<raw-id>`。脚本 SHA-256 为
   `88c2dc696d20b1fe08d56aa0d3f13783567775e72b14bbbfc08f5fa71040bd5e`。
4. 已新增 `hust_snapshot.py`：可校验远程 tail、完整 ZIP 中央目录、77 个 ID、路径穿越、
   额外 sidecar、精确字节、Zenodo MD5 和本地 SHA-256；不会打开或反序列化 Pickle。

机器记录见 [`HUST_SNAPSHOT_AUDIT_V0.json`](HUST_SNAPSHOT_AUDIT_V0.json)。

## 完整快照冻结

目标对象固定为 Zenodo 记录 `19688272` 的 `HUST.zip`：

```text
expected_size_bytes = 1393245274
expected_md5 = de6b6d1b0b20616fbb96c72f3231c082
verified_sha256 = d6e0be705b3d74bbac2034feb267a0e50ef28c7ae08392ef4c1d847bd633a73c
transport = completed_resumed_from_existing_partial
central_directory = verified_78_entries_77_pkl
semantic_content_read = false
```

完整对象已于 2026-08-22 到达：精确字节数、Zenodo MD5、本地 SHA-256 和完整 ZIP 中央
目录全部通过。归档保留在系统审计临时目录，未复制进 Git。快照冻结阶段没有打开或
反序列化 Pickle；此后按单独记录执行了受限 schema/内部 ID 探针，不能把早期的 0 次
读取断言扩展到探针之后。它现在可以称为“字节、目录、内部 ID 与 schema 已核验的处理
快照”，不能称为合格训练集。

## 后续受限探针

[`HUST_RESTRICTED_SCHEMA_PROBE_V0.md`](HUST_RESTRICTED_SCHEMA_PROBE_V0.md) 记录了
77 个对象的 primitive-only 反序列化：77/77 内部 ID 一致，77/77 存在 p=50 和 p=100
序列位置，未导出容量值、逐电芯循环数或 L80。完整对象在受限进程中物化，因此 HUST
固定为开发候选，不能作为过程封存确认。

## 后续前缀释放与资格结果

容量访问前先冻结
[`HUST_QUALIFICATION_RULE_V0.json`](HUST_QUALIFICATION_RULE_V0.json)：固定 1.1 Ah
额定容量为 Q_ref、每周期取最大放电容量、L80 为第一次实际 `SOH<=0.8`，禁止插值、
外推和单调修复。随后从冻结源快照分别执行 p=50 与 p=100 两次读取：

- 两个前缀均为 77/77 完整网格，p=50 释放 3,850 行，p=100 释放 7,700 行；
- 两个物理隔离的前缀包及 `DirectPrefixReader` 回执通过，且没有结局列；
- 两个地标均有 77 个在险对象，但观察 L80 均为 0、右删失均为 77；
- 共同观察事件为 0，低于预先冻结的 25 例门，资格校验器返回
  `blocked_as_designed` 且没有 schema/守恒错误。

完整结果见
[`HUST_QUALIFICATION_RESULT_V0.md`](HUST_QUALIFICATION_RESULT_V0.md)。这说明当前处理快照
可提供无标签前缀和删失压力测试输入，却不能成为主 LODO 事件折；不得导入 BatteryLife
外推 life label 补足事件。

## 尚未关闭的门

- 当前官方仓库代码与 Zenodo v11 的精确生产提交没有被 Zenodo provenance 直接证明；
- Pickle 是完整对象序列化，不能证明 I/O 层只读取 p=50/100，因此不能成为确认集的
  `DirectPrefixReader`；派生后的隔离前缀包只能用于开发角色；
- 当前处理快照的观察 L80 为 0；若改审原始 Mendeley 快照，必须从 snapshot/权利/ID/
  前缀/L80 全门重启，不能把它当作同一资格结果；
- HUST 仍不计入 `fully_qualified_original_campaigns`，不得训练。

当前不再对该处理快照重复资格运行，也不降低阈值。下一步转向 MATR campaign 血缘、
UConn snapshot/确认路径，或在新审计记录下评估 HUST 原始存档是否值得取得。
