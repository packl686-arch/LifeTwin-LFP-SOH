# Tongji 最小 header-only schema 探针规则 V0

冻结点：raw snapshot 与 130-ID 中央目录门已通过；任何 CSV member 尚未打开。

每个 chemistry ZIP 只选择一个解压字节数最小的 CSV，平局按规范化 member path 排序；
选择的 member 名与身份不导出。每个成员最多读取首个 16 KiB，但只接受和解析第一条
逻辑行作为 header，不读取第二行或任何数值行，不读到 EOF，不解压到磁盘。

V0 严格要求 UTF-8-SIG 可解码、逗号分隔、9 列，并包含官方记录明确的
`cycle number` 与 `Q discharge/mA.h`；三个分层 header 去除首尾空白后必须完全一致。
若任一条件不满足，探针失败并保留，不扩大读取范围。

该探针只用于冻结后续 reader 的字段名和编码，不是地标资格，不访问容量值、L80、寿命
或随访，不授权训练。

规范规则内容 SHA-256：
`bd9bf2d90276a7ee67a31bbe7f46e24df462c639b58b2392fee432cb21ddf81a`。
