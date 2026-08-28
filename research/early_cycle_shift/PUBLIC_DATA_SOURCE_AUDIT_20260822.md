# 公开数据源元数据补充审计｜2026-08-22

状态：**发现新的 LFP 条件候选；数据门与训练门仍未通过**  
审计范围：官方公开页面、论文元数据、许可证与文件级公开清单；未读取逐电芯曲线或结局。

> 后续状态（2026-08-23）：本文件下方的 `0 qualified / 3 conditional` 是公开元数据审计
> 当时的截面。MATR、ISU-ILCC 与 Tongji 随后分别通过冻结的真实 p50/p100、L80/删失门；
> 项目当前为 `3 qualified campaigns / 3 qualified development families / 1 qualified LFP family /
> training false`。HUST 官方原始与处理快照
> 均因观察 L80 为 0 而失败，SNL 原始与处理路径也分别因 7 个观察事件和 18 个 LFP
> 命名条目而失败，当前条件路径只剩 UConn/ISU/ILCC。ISU-ILCC v2 后续已冻结官方
> 7 文件/11.186 GB 元数据、251 个不重复 ID、两个 raw ZIP、raw schema 与结果前资格
> 规则；两次独立地标读取各得到 203 个观察 L80，共同 203，单来源计数门通过。它是 NMC、
> 与 UConn 共同 family，所以不增加 LFP family。Tongji 三个 raw chemistry 档案也已
> 完成双遍审计，p50/p100 观察 L80 为 85/63、共同 63，计为一个非 LFP family。来源数量
> 门虽通过，但多化学协议、过程封存和标签发布未冻结，仍不授权训练。详见
> [`MATR_QUALIFICATION_RESULT_V0.md`](MATR_QUALIFICATION_RESULT_V0.md) 与
> [`ISU_ILCC_QUALIFICATION_RESULT_V0.md`](ISU_ILCC_QUALIFICATION_RESULT_V0.md)、
> [`TONGJI_QUALIFICATION_RESULT_V0.md`](TONGJI_QUALIFICATION_RESULT_V0.md)。

## 1. 结论

本轮在原有 MATR、HUST、SNL 路径之外发现了 UConn 发布的 64 节商业 LFP/石墨电芯
老化活动。它使当前 LFP 路线形成 3 个**条件** source families：MATR、HUST、
UConn/ISU/ILCC；但没有任何 campaign 已同时通过版本、物理身份、固定前缀、地标后在险、
真实观察 L80/删失和保管门。

```text
fully_qualified_original_campaigns = 0
conditional_lfp_source_families = 3
locked_confirmation_ready = 0
algorithm_training_authorized = false
```

UConn 64-cell 活动只被登记为
`reserved_process_blinded_confirmation_candidate_primary`。公开页面已经暴露总样本数和
“至 80% 剩余容量 EOL”的总体设计，因此未来最多称为**角色预锁定、过程盲**确认，不能称
完全盲测。正式角色仍须等文件清单、snapshot、跨活动重复、p=50/100 和标签保管审计。

## 2. 新的 LFP 路径

| 官方来源 | 官方公开事实 | 当前判断 | 未关闭问题 |
|---|---|---|---|
| [UConn-ISU-ILCC LFP/Gr Battery Aging Dataset](https://digitalcommons.lib.uconn.edu/reil_datasets/1/) | 64 节商业 LithiumWerks APR18650M1B；11 种条件；约每 100 循环 RPT；1 Hz；38 周；至 80% 剩余容量 EOL；CC BY 4.0 | 第三个 LFP 条件 family；首选过程盲确认候选 | 文件级物理 ID、固定 snapshot/hash、p=50/100 连续前缀、真实 L80/删失、与其他 UConn/ISU/ILCC 活动的重复关系 |
| [UConn-MathWorks LFP/Gr Second-Life Battery Aging Dataset](https://digitalcommons.lib.uconn.edu/reil_datasets/3/) | 108 节商业 LithiumWerks 18650 LFP/Gr；一生阶段快充后进入二生阶段；约每 5 天 RPT；CC BY 4.0 | 同 family 备用，不是新增独立证据 | 必须把一生 L80 与二生未来信息隔离；与 64-cell 活动的电芯/设备/项目血缘未冻结 |
| [UConn LFP coin-cell dataset](https://digitalcommons.lib.uconn.edu/reil_datasets/6/) | 50 个实验 coin cells，其中 35 个 full cells；LFP/石墨；C/20；CC BY 4.0 | 不进入商业 18650 主确认路线 | 非商业主目标；公开元数据不足以建立主任务 EOL 和固定前缀资格 |

64-cell 与 108-cell 活动共享 UConn/REIL 环境并使用同类 LithiumWerks 18650 LFP/Gr 电芯；
在权威 crosswalk 证明独立前，登记表将其保守归入同一 `source_family_id` 并共同留出。
108-cell 活动不能用来把 UConn 计成两个独立 source families。

## 3. 多化学备用来源的一手核验

| 来源 | 核验到的官方信息 | 当前阻塞 |
|---|---|---|
| [ISU-ILCC Figshare v2](https://iastate.figshare.com/articles/dataset/_b_ISU-ILCC_Battery_Aging_Dataset_b_/22582234)（DOI `10.25380/IASTATE.22582234.V2`） | NMC/石墨；CC BY 4.0；官方 API 7 文件共 11,186,085,527 bytes；README v2 与单字段身份表均支持 251 fully released IDs | 后续两个 raw ZIP 完成哈希与 251-ID 守恒；p50/p100 独立全量读取各有 203 个观察 L80、共同 203，冻结计数门 Pass。API 的 238+12 旧句保留为矛盾元数据；与 UConn family 共同留出，非 LFP，训练仍 No-Go |
| [RWTH one-shot degradation dataset](https://publications.rwth-aachen.de/record/818642/)（DOI `10.18154/RWTH-2021-04545`） | 48 节同批商业 NMC/carbon UR18650E；CC BY 4.0；常规循环约 20%–80% SOC，定期 2 A RPT 才是完整容量 | 官方列出 5.07 GB raw，但直链当前返回 248-byte HTML；文件 ID、p=50/100、1.85 Ah/初始 RPT Q_ref 选择和 RPT L80/删失未审计；非 LFP |
| [Tongji v2](https://zenodo.org/records/6405084)（DOI `10.5281/zenodo.6405084`）及[论文](https://www.nature.com/articles/s41467-022-29837-w) | 官方 API revision 2 明确 CC BY 4.0；三个 cycling ZIP 覆盖 NCA、NCM、NCM+NCA，总 1,672,743,341 bytes；论文为一个 130-cell 活动并随访到 71% | 后续 raw 快照与 66/55/9 共 130-ID 已冻结；p50/p100 观察 L80 为 85/63、共同 63，单来源门 Pass。三个 chemistry ZIP 共同计一个 family；108-wrapper 映射仍未闭合且不得另计；非 LFP、非确认、训练 No-Go |
| [Stanford formation data](https://data.matr.io/8/) 及[论文](https://www.sciencedirect.com/science/article/pii/S2542435124003532) | 论文报告 186 节 0.24 Ah NMC532/人工石墨电芯、62 种 formation protocols；官方页为 CC BY-NC 4.0；当前版 15,639,357,254 bytes、原版 3,254,154,716 bytes | 两版均未下载；186（论文）、181（后续处理包）、41（BatteryLife v7）之间的成员/排除和 raw-aging/structured-aging 角色未闭合；非 LFP 且有非商业限制 |

本文件最初的元数据核验只改善来源、许可和公开计数登记；其后 ISU-ILCC 与 Tongji 另经
结果前冻结的 raw 资格流程升级为合格开发 folds。当前 3-family 来源数量门已关闭，RWTH
与 Stanford 暂停在元数据层，不为凑数继续下载；ISU-ILCC 与 UConn family 的共同留出、
Tongji 三档案同 family 约束必须保留。

## 4. 访问与保管纪律

- 本文件最初的元数据审计未下载或读取上述来源的逐电芯曲线、最终容量、L80、寿命排序
  或删失结局；后续 ISU/Tongji 数值访问另由结果前规则和访问日志约束。
- 尝试从 UConn 官方文件端点获取小型 README、参数表和许可证文件时返回 HTTP 403；
  没有生成本地文件，也未改用非官方镜像绕过。
- 官方页列出的 16 个文件名与页面标注 kB 大小已写入
  [`UCONN_PUBLIC_FILE_INVENTORY_20260822.csv`](UCONN_PUBLIC_FILE_INVENTORY_20260822.csv)；
  其中 `exact_bytes_verified=false`、`content_hash_status=missing`，该表不是冻结 snapshot。
- 64-cell 页面公开的总数与 80% EOL 设计已记为 `public_aggregate_outcome_exposure`。
- UConn 的大体积 cycling/RPT 压缩包尚未下载；在角色、snapshot 和保管方案冻结前不应下载。
- 2026-08-23 又用官方页面、可见浏览器和带 Referer 的 GET 复核 UConn README；端点仍
  返回 403，未取得任何文件，也未尝试总下载或非官方镜像。
- ISU-ILCC 已取得官方 API、README、静态处理代码、身份列表和两个 raw archive。快照与
  中央目录阶段没有打开成员；随后按冻结流式规则两次独立读取全部 251 对成员，只导出
  聚合资格计数。处理代码和 `.m` 从未执行，个体身份、容量、L80 和随访从未导出。
- Tongji 后续下载三个官方 cycling ZIP，并按结果前冻结规则分别为 p50/p100 全量重读
  130 个 CSV；仅导出聚合资格计数，未导出个体身份、容量、L80 或随访。RWTH 和 Stanford
  仍只读取官方页面、协议/论文公共文本与 HEAD 元数据，没有下载大 archive。
- 详细访问事件见 [`DATA_ACCESS_LOG_20260822.csv`](DATA_ACCESS_LOG_20260822.csv)。

## 5. 下一步允许动作

1. 在现有公开文件清单基础上取得 UConn 64-cell 活动的官方可访问文件或 manifest，固定
   版本、精确字节数和哈希；
2. 在不读取结局的前提下冻结 64/108/ISU-ILCC 的物理 ID 与 family crosswalk；
3. UConn 精确文件端点当前为外部 403 阻塞；不绕过。ISU-ILCC 已完成 raw 快照、
   central-directory-only 身份门、有界流式解析和只返回汇总的双地标资格；不重复运行或
   改门槛；
4. MATR、ISU 与 Tongji 已使三个开发 source families 过门；下一步是结果前冻结多化学
   协议、source-family LODO、过程封存留出与 development-label release，不能直接训练；
5. 队员互审、双签和队员 B 保管已按用户指令取消；访问暴露日志、结果前哈希和数据资格
   门继续保留。没有非队员外部保管方时，UConn 最多用于过程封存的回顾性留出评价。
