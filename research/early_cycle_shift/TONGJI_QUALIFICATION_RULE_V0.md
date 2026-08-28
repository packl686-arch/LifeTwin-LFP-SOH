# Tongji 原始 CSV 双地标资格规则 V0

冻结时间：2026-08-23（Asia/Shanghai）  
冻结点：只读过三个受限 header；尚未读取任何 CSV 数值行

## 容量与 L80

[原论文](https://www.nature.com/articles/s41467-022-29837-w)明确说明恒流放电容量作为循环中
的剩余容量，并给出三种电芯的名义容量。按 archive stratum 固定：

| 分层 | Q_ref | 80% 阈值 |
|---|---:|---:|
| Dataset 1 / NCA / LG 35E | 3500 mAh | 2800 mAh |
| Dataset 2 / NCM / Samsung MJ1 | 3500 mAh | 2800 mAh |
| Dataset 3 / NCM+NCA / Samsung 25R | 2500 mAh | 2000 mAh |

每个**原始正整数** `cycle number` 内，取全部正有限 `Q discharge/mA.h` 的最大值作为该
循环恒流放电容量。L80 是容量首次实测 `<=` 对应阈值的原始循环号；不插值、不外推、
不做单调修复，也不用论文的总体 71% 循环范围或包装器寿命标签补逐电芯结果。

## p=50/100 资格

- 前缀完整：原始 cycle 1..p 每个都有有效聚合容量，不重编号、不补缺；
- 地标在险：完整前缀中尚未出现 `capacity<=80% Q_ref`；
- 观察 L80：最小的原始 `c>p` 且 `capacity(c)<=80% Q_ref`；
- 右删失：地标后有容量记录但没有观察阈值 crossing；
- 结局缺失：在险但地标后没有有效容量；
- 地标后的 cycle gap 不插补，标签仍是首次**观察到**的原始 crossing cycle。

每个 p 至少 25 个在险、25 个观察 L80，且 p50/p100 至少 25 个共同观察案例。三个 ZIP
合并为一个 Tongji campaign/family。p50 和 p100 必须独立全量重读，中间重新校验完整
快照；只写聚合计数，不导出个体身份、容量、L80、总长度或随访。

该规则允许资格 guardian 读取数值，但不授权训练、正式 LODO 或确认评分。

规范规则内容 SHA-256：
`d43c3c8af6c4706622605e59dfcdf04ccd2d1f3b6630ece2dc9f5a7883b2f5b6`。
