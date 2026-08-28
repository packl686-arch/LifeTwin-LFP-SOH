# LifeTwin Q1 V2.1/A6：SDU 身份前向勘误

冻结时间：2026-08-24 01:39 CST  
父链：A5 effective SHA-256 `32292c94d4a78e62cb08ec2acfa8ae456f46b170cd948b2673f6193532d89f6c`

## 时间与性质

本勘误写于 SDU A1 执行失败、纯身份交叉表完成和 XJTU A5 支持门失败之后，但在任何新的 SDU 数值行、A5 模型训练或 Tongji 模型输入/真值/评分打开之前。因此它是 **post-failure forward mechanical identity correction**，不是完整预注册。

## 为什么允许新运行

SDU A1 把文件名数字误当成 `Battery_ID`。纯身份审计只读每个成员的第一行身份字段，发现 86 个成员对应 86 个唯一 `Battery_ID`，无重复；81/86 的文件名数字与 `Battery_ID` 不同。这证明原断言是软件合同错误，不能等同于来源科学失败。

A1 必须永久保留，不能重试或覆盖。A6 新建运行标识 `SDU_INTERVAL_QUALIFICATION_V2_1_A6_A2`：以冻结交叉表中的唯一 `Battery_ID` 为物理身份，并要求该 ID 和 `Protocol_ID` 在整个成员内恒定。文件名只是容器名，不再充当物理 ID。

## 不变的科学规则

- 仍保留全部 86 个成员；
- p100 主地标、80% 主阈值、至少 5 个早期参考观测均不变；
- 25 个 at-risk 且 25 个 interval events 的双门不变，不得降低；
- measurement/coordinate 规则沿用 A4；persistence-80、79% 和 81% 敏感性沿用 A5；
- 结果不能反向改变身份、地标、阈值或模型。

若通过，只计作一个 development family，并始终注明它是失败后的前向身份修复；它不是独立确认。若失败，来源计数增量为 0，且不得说成“没有真实物理老化”。训练、预测承诺和留出评分仍为 No-Go。
