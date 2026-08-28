# Tongji header-only schema 探针 V0

状态：**通过；不是资格结果**

每个 chemistry ZIP 只打开确定性最小的一个 CSV，并只读取第一条逻辑行；每个 header
返回 101 bytes，未读取第二行、未解析数值、未导出所选 member 名或身份。三个分层的
header 完全一致：

```text
time/s
control/V/mA
Ecell/V
<I>/mA
Q discharge/mA.h
Q charge/mA.h
control/V
control/mA
cycle number
```

UTF-8-SIG、逗号分隔、9 列和两个官方必需字段门均通过，`issues=[]`。成员未读到 EOF，
但生产探针前已重新校验完整 ZIP 快照的大小、MD5 与 SHA-256。

机器记录：
[`TONGJI_HEADER_SCHEMA_PROBE_V0.json`](TONGJI_HEADER_SCHEMA_PROBE_V0.json)，
文件 SHA-256
`60fddd3706c7bdfe68d4f9f21cfdfab5ead5f14488429e1f7aeece1a2b25e29c`，
规范内容 SHA-256
`2b445f3519ee0e987b91420fe8e5bee71f22e54fd2975fd586c2829445aa1f22`。

本结果只关闭 reader 的字段名与编码。容量、循环坐标、L80、删失和样本资格仍须在下一
规则中先冻结后读取；训练继续 No-Go。

