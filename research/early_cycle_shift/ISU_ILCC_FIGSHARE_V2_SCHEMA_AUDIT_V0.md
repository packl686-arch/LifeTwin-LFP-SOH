# ISU-ILCC Figshare v2 身份与 schema 审计 V0

日期：2026-08-23（中国标准时间）  
状态：**元数据、251 个不透明身份与文档 schema 已通过；raw snapshot 和地标资格未完成。**

## 已关闭

- 官方 Figshare API 已冻结 v2、CC BY 4.0、7 文件、11,186,085,527 bytes 与逐文件 MD5；
- `Valid_cells.csv` 是单字段列表，包含 251 个不重复 ID；只导出总数，没有导出 ID；
- README v2 明确写“251 cells fully released”，因此 API 描述中的“238 current + 12 still
  testing”是保留的陈旧/矛盾元数据，不再用它猜测实际发布身份数；
- 电芯为 250 mAh、3.0–4.2 V、NMC/石墨软包，在 30 °C、63 种条件下循环；
- 每只电芯有独立 RPT JSON 与 cycling JSON，文件名使用 `G<group>C<index>`；
- cycling 文档从 Cycle 1 开始；RPT 每 7 天一次，20–64 组另有 3.5 天 RPT；容量衰减
  使用 C/5 全循环放电容量 `capacity_discharge_C_5`；
- 官方 `process_data.py` 只做静态 AST 检查，没有 import 或执行。

## 仍关闭

- `capacity_fade.zip` 是 time-on-test/remaining-capacity 的派生表，未打开；
- `Q_interpolated.zip` 是 3.0–4.2 V、1000 点插值 Q-V，未打开且禁止作为观察 L80；
- 929 MB RPT 与 10.2 GB cycling 原始归档均未下载；因此 p50/p100 是否存在、真实观察
  L80、删失、缺失和 count gate 都尚未运行；
- README 披露若干已知缺失：10 个组缺第 4 周 RPT，另有 5 只电芯缺 23/24 周 RPT 与
  第 24 周 cycling。本审计只保留聚合数，不授权插补。

## 项目含义

ISU-ILCC 是 NMC，不是第二个 LFP campaign；它与 UConn 路径共享 ISU/ILCC/UConn
研究血缘，继续归入 `UCONN_ISU_ILCC_AGING` 并共同留出，不能分别增加独立 family 数。
若多化学备用路线被正式启用，下一步应先检查 D 盘空间并冻结 raw-archive 下载/静态
inventory 方案，再决定是否取得 11 GB；数据门通过前仍不训练。
