# Tongji 中央目录运行计划 V0

在真实 ZIP 中央目录首次打开前，以下对象已固定：

- raw snapshot 文件 SHA-256：`0cb2f49b522109fd1dd6d9be7c1f5d5054fab17142fb14b0ec0d0e62d2f581d8`；
- inventory rule 文件 SHA-256：`83afb5d3ae391d4c3ab0b0f61d8984902e3fcc893df20847ad2a3e6589436995`；
- 执行器、CLI 和测试代码哈希；
- 5 项合成测试与 Ruff 均通过；
- 唯一输出为 `TONGJI_RAW_ARCHIVE_INVENTORY_V0.json`，已有文件时拒绝覆盖。

生产运行先重哈希三个完整 ZIP，再按固定顺序只读中央目录。不得调用 member `open`、
不得解压、不得导出成员名。无论身份门结果如何，都不授权 CSV payload、训练、正式
LODO 或确认评分。

规范计划内容 SHA-256：
`01268c94a2846043dcbcb2cf049dd24afbb6cc5cf2fa3f3d61cc4aaee2769a1d`。
