# Tongji ZIP 中央目录与身份规则 V0

冻结时间：2026-08-23（Asia/Shanghai）  
冻结点：三个 raw ZIP 已完成字节快照；任何 ZIP 中央目录尚未打开

## 身份规则

官方记录说明每个 CSV 对应一节物理电芯，文件名编码工况和 cell tag；论文报告三个电芯
型号合计 130 节。V0 因此把物理身份定义为：

```text
archive_stratum + ":" + Unicode NFC/casefold 后的 CSV basename stem
```

三个 ZIP 分别对应 NCA/LG 35E、NCM/Samsung MJ1 和 NCM+NCA/Samsung 25R 分层。同一
basename 若出现在不同型号分层，不自动视为同一电芯；同一 ZIP 内重复 basename 则失败。
不预先猜测三个 ZIP 各自应有多少电芯，但要求每包至少一个、总数严格等于论文的 130。

## 安全门

- 所有非目录成员必须是 `.csv`，不允许补充文件；
- 禁止绝对路径、`..`、反斜杠、驱动器路径、空路径与 NUL；
- 禁止加密成员、符号链接和规范化重复路径；
- 只读 ZIP 中央目录，不打开/解压 member payload，不导出成员名；
- 三个 ZIP 永远只计一个 campaign 和一个 source family。

身份门通过也不授权 CSV 数值访问。读取任何 CSV payload 前仍须另行冻结 Q_ref、循环号、
p50/p100、L80、缺失/删失和异常规则；训练、正式 LODO 与确认评分均保持 No-Go。

规范规则内容 SHA-256：
`b742ec5fb63176713a506d597efadacb62d43e3562e8165468810a4f376434b1`。
