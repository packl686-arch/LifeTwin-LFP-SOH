# MATR 本地活动归属冻结 V0

日期：2026-08-22  
判定：`passed_identity_only_campaign_assignment`  
训练授权：`false`

## 冻结结论

本地 `D:\LFPData\FastCharge` 的 140 个 BEEP JSON 表示 135 个唯一物理电芯和 5 个
追加分段。身份白名单复核把 135 个电芯全部归入
`MATR_SEVERSON_FASTCHARGE_2019`，没有任何本地电芯被归入
`MATR_ATTIA_CLO_FASTCHARGE_2020`。

三批物理电芯守恒为：

- 2017-05-12：45；
- 2017-06-30：43；
- 2018-04-12：47；
- 合计：135 个物理电芯、140 个文件分段。

官方 data.matr 项目页把这三批日期放在同一个 Severson 数据驱动寿命预测项目下，且
声明项目数据按 CC BY 4 发布。官方复现仓库的 Batch1/2/3 构建笔记与三个日期一致；
Attia/CLO 则有独立论文和独立代码仓库。因此，“三个传输批次”不能拆成三个 LODO
数据集，也不能把其中一批推断为 Attia/CLO。

## 124 与 135 的边界

论文分析队列是 124 个电芯，而当前本地身份层有 135 个。官方 `Load Data.ipynb` 记录
了 Batch1 排除 5 个、Batch3 排除 6 个，算术上得到 `135 - 11 = 124`。但 notebook 的
`b1c*` / `b3c*` 序号尚未与本地 barcode 形成冻结的一对一连接，所以本表不猜测这 11
个条码，也不把它们误写成 Attia 数据。

这不会阻止以后按 LifeTwin 预先冻结的数据质量规则重新审计全部 135 个原始候选；若要
严格复现论文 124 电芯队列，则必须先补齐 index-to-barcode join。

## 机器证据

- 逐电芯表：[`MATR_CAMPAIGN_ASSIGNMENT_V0.csv`](MATR_CAMPAIGN_ASSIGNMENT_V0.csv)，
  文件 SHA-256
  `1ed7e4f245c0cb3b5a719f9d6e5d309f1d7a97afd572ea74b8e20abbfbbeb458`；
- 证据与断言：
  [`MATR_CAMPAIGN_ASSIGNMENT_MANIFEST_V0.json`](MATR_CAMPAIGN_ASSIGNMENT_MANIFEST_V0.json)，
  文件 SHA-256
  `43b69ba1bad5cedbda8dfed8fcb9a74c172b8ccfdac8475e475ce9864be0b50a`；
- 上游 140 文件字节清单内容 SHA-256：
  `7f4c9bd6c65c344aa73b97cd305ac3e24893195adc75e061d84ba0f315f47416`；
- 活动归属表的规范化 frame SHA-256：
  `2a96229271c64039edd45b5d3172ea096b9fb6a69824495a9e4a7b8c55e24602`。

## 本轮未读取

本轮只读取 barcode、channel、source domain、batch、protocol、BEEP version、文件名和
字节数。`summary` parser 调用为 0；容量/曲线物化为 0；逐电芯 cycle life、L80 和标签
物化为 0。公开页面上的 124 仅作为已公开的论文队列总数登记。

## 尚未关闭

1. 冻结 MATR 专用 Q_ref、分段拼接、异常循环和观察 L80/删失规则；
2. 实现并验证真正只物化 p=50 或 p=100 的 direct-prefix reader；
3. 分别返回 p50/p100 的完整性、在险、观察事件和删失汇总；
4. 在至少三家独立 source families 和确认路径过门前保持训练 No-Go。
