# A37 Farasis 区间端点资格候选协议（未生效）

A37 只是 Farasis 的 development-only 候选协议，不是当前 A35R1 的有效协议，也没有打开新的数值 payload。它绑定已有的 Farasis 字节保管和 A13 成员结构审计，但不把字节完整性当成科学资格。

规则要点：RPT 必须是同一 C/3 放电段的容量；参考容量预先定义为前 5 个合格同段 RPT 容量的中位数；禁止插值和 imported cycle-life/EFC 标签；p100 只能在非插值坐标得到证明时使用，并对 sparse post-p100 锚点采用 delayed-entry 条件；cell-type 依赖的巡检间隔、7 个 RPT-only mission-profile 电芯、计划/实际访视和共同稀疏度敏感性必须单独报告。

即使 A37 通过 25/25 支持门，也只能增加 support-qualified 候选，不会自动增加 comparable/model-ready 计数。任何数值访问须等待新实现锁、单次运行占位和终态证据。
