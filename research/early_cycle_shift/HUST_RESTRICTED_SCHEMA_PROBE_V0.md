# HUST 受限 schema 与内部 ID 探针 V0

日期：2026-08-22  
状态：`passed_schema_and_internal_id_only`  
角色：`development_candidate_only`  
训练授权：`false`

## 安全边界

探针先重新核验完整 HUST 快照的精确大小、Zenodo MD5、本地 SHA-256 和 ZIP 中央目录，
再逐一处理 77 个 Pickle。反序列化器禁止所有 global/class/function 解析、persistent
reference、尾随对象和超过 90,000,000 bytes 的单条目；恶意 `os.system` Pickle 合成
测试已证明会在调用前拒绝。

处理文件是完整轨迹对象，因此 77 个对象确实在受限进程内被物化。探针逻辑只检查容器
键、数组长度、循环号、序列长度和内部 ID，不读取容量数组元素；输出中不含逐电芯曲线、
逐电芯循环数、L80 或标签。这个访问边界只适合开发资格审计，不能成为确认集通道。

## 汇总结论

- 77/77 文件名与内部 `cell_id` 一致，0 个冲突；
- 77/77 具有第 50 个和第 100 个序列位置；
- 77 个对象共享同一种顶层 schema、循环 schema、充电 protocol schema 和放电
  protocol schema；
- 77/77 的存储循环号逐次递增；76/77 从 1 开始；
- 因官方预处理对一个已知异常电芯删除开头两个循环，规范 cycle index 冻结为
  `one_based_sequence_order_not_stored_number`；
- `SOH(p)>80%`、`L80>p`、观察 L80、删失和 Q_ref 尚未检查。

机器结果见
[`HUST_RESTRICTED_SCHEMA_PROBE_V0.json`](HUST_RESTRICTED_SCHEMA_PROBE_V0.json)，文件
SHA-256 为
`ee82b784c6500209d183514065b3d6ff2fac231fde198bd792ffc3f6f90216f7`。

## 下一门

下一步不是训练，而是由同一受限执行器生成只含 p=50/p=100 的开发前缀包，再由独立
代码路径只输出 Q_ref、SOH(p)、观察 L80 和删失的 campaign 级资格汇总。完整 Pickle
不能直接实现 `DirectPrefixReader`，也不能用于过程封存确认。
