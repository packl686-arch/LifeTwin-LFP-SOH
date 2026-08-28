# SDU A6 区间资格规则

这是 A1 失败与 outcome-free 身份交叉表完成后的新日期、development-only 规则。A1 不重试、不覆盖；A6 的唯一新运行标识为 `SDU_INTERVAL_QUALIFICATION_V2_1_A6_A2`。

物理键是交叉表中的 `Battery_ID`，成员文件名只是容器名。每个完整 CSV 的全部数值块都必须保持同一 `Battery_ID` 和 `Protocol_ID`，并与冻结交叉表一致；任一漂移均使整个运行失败关闭。86 个 Battery_ID 必须唯一。16 个 protocol 只表示一个 SDU 来源内部的实验异质性，永远不拆为 16 个来源或跨 source-level split。

端点、p100、80% 阈值、至少 5 个早期参考观测和 25/25 门均沿用 A4/A5，不降低、不插值、不结果后挑选。persistence-80、79% 和 81% 只作敏感性。通过时最多增加一个 development family；失败时增加 0。训练和留出评分仍为 No-Go。
