# ISU-ILCC A6 稀疏 RPT 区间重认证规则

ISU 的 C/5 容量来自稀疏 RPT，而不是每个循环的同类容量检查。p100
风险锚点固定为映射到 p100 及以前的最后一次合格 RPT；不要求恰好在
p100 有 RPT。事件区间由最后一次阈值上方 RPT 与第一次阈值下方 RPT
构成。没有 p100 后 RPT 随访或映射区间非正的记录不进入可评分主集。

不插值、不外推、不补值、不单调修复，不打开 capacity_fade 或
Q_interpolated。V1 结果已见，因此这是 post-result mechanical development
recertification，不是前瞻确认、模型性能或训练授权。
