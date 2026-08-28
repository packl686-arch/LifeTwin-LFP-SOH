# D:\LFPData 数值接入路线图 V2（2026-08-27）

最终目标是 SCI JCR Q1 **预测效能论文**，不是把数据审计写成终点。审计只决定哪些数据能合法、可比地进入效能实验。

## 已纠正的事实

- `FastCharge`/MATR 和 `ISU_ILCC_Figshare_v2_raw` 已进入历史 V1 complete-case 训练/LODO；它们尚未进入当前 V2 训练。
- 新增约 40 GB 不是一个独立数据集。`_lifetwin_custody` 是重复/保管集合，processed wrapper 不增加 family，Tongji 是封存留出。
- SNL 已完成且失败：`30 total → 28 at risk → 7 events + 21 right-censored`，不是 2/0/7/21，也不是下一优先候选。
- HUST 已完成且失败：`77 at risk → 0 events + 77 right-censored`；不得重跑、降门或导入作者寿命标签补数。
- D 盘根目录五个 MATLAB 文件是 MATR 同家族表示，不是新来源。
- Farasis A56R6 已成为当前最有希望的新增 development candidate：`123 total → 117 at risk → 58 interval events + 59 right-censored`。它通过数量支持门，但仍是 RPT observation estimand，不是 p100/physical cycle/EFC。

## 去重后的接入表

| 类别 | 对象 / family | 化学与物理样本 | 当前端点证据 | 坐标/测量 | 目标角色与完成门槛 |
|---|---|---|---|---|---|
| 历史 V1 已训练 | FastCharge + 根 MATLAB / `MATR_A123_FASTCHARGE` | A123 LFP；135 cells | A35R1 nominal：134/83/51 | observation position，计划日程未证 | 通过物理坐标、巡检与共同 estimand 门后才进入 V2 |
| 历史 V1 已训练 | ISU raw / `UCONN_ISU_ILCC_AGING` | NMC；251 cells | A2R1：189/174/15，delayed entry | 稀疏 C/5 RPT；宽区间 | 建立 RPT 日程/CAR 敏感性和共同支持 |
| 当前支持候选 | Michigan processed / `MICHIGAN_BATTERY_LAB_NMC` | NMC；40 cells | 40/40/0 | 稠密 observation order | campaign/protocol 分组、共同稀疏化与构念门 |
| 测量诊断 | SDU / `SDU_MULTI_STAGE_NMC` | NMC；86 cells | routine endpoint 66/66/0 | 16 protocols，routine/RPT 混合 | 建立 standardized RPT 或协议条件估计对象 |
| **下一版优先候选** | Farasis / `FARASIS_COMMERCIAL_NMC` | 123 cells | **A56R6 117/58/59；79/81=55/63；persistence=48** | grouped C/3 RPT ordinal；非 p100/物理 cycle/EFC | 完成物理 cycle/EFC、planned-vs-realized RPT schedule 与跨源构念门 |
| 结果后敏感性 | Stanford processed selected 181 | chemistry/186→181 未闭合 | 181 events/0 censor | discharge-observation index | 只作敏感性，先解决身份、选择和物理坐标 |
| 诊断 | NASA ordinary/randomized | chemistry unknown；ordinary 34 entries | 34→8 at risk→4 crossing+4 censor | operation/discharge index | campaign/chemistry/official cycle crosswalk |
| 已失败，不重跑 | SNL LFP | LFP；30 cells | 28/7/21 | raw cycle index | 保留冻结失败；不得降 25-event 门 |
| 已失败，不重跑 | HUST original+wrapper | LFP；77 cells | 77/0/77 | sequence positions | 保留冻结失败；不得使用 imported RUL |
| 小样本诊断 | Oxford / CALCE | 8 / 2 cells | 不足 25-event 门 | 稀疏/Excel 坐标 | 仅 mechanism pilot，不顶 source family 数 |
| 真正未见留出 | Tongji | sealed | sealed | sealed | 永不训练；模型和预测 commitment 后才最小评分 |
| 失败/角色锁定 | XJTU | NMC | A5 failed | 未统一 | 不救援、不换角色 |
| 重复/保管 | `_lifetwin_custody`、BatteryLife/XJTU wrapper | 不适用 | 不适用 | 不适用 | 只作 custody/provenance，family 增量 0 |

各行字节数、许可、详细 gate 和完整角色字段见同名 JSON。

## 日期化但不虚假的执行顺序

1. **2026-08-27 已完成：**Farasis A56R6 首次数值资格，117/58/59；训练仍未启动。
2. **2026-08-28 计划：**在解释更多坐标前冻结 Farasis physical-cycle/EFC 与 planned-vs-realized RPT schedule 审计。若失败，保留失败并转向预排的测量/坐标候选，绝不为凑 family 改阈值。
3. **门通过后：**生成 source-specific Farasis prefix/endpoint release，与 MATR、ISU、Michigan 共同执行 measurement/observation-process gate。
4. **release 与模型锁后：**才运行 group-aware nested censor-aware 模型、强基线、校准和风险—覆盖；Tongji 始终在最后的 sealed prediction commitment 之后评分。

不存在“40 GB 整体一次性投入模型”的科学方案。接入单位是去重后的 source family 与共同估计对象，不是硬盘字节数。
