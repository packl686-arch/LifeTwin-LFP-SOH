# D:\\LFPData 数值接入路线图 V1（2026-08-27）

本路线图是追加式当前计划，不覆盖任何已冻结结果。它把“历史 V1
训练使用”“当前仅支持/诊断”“下一版候选”“真正未见留出”和“重复/排除”分开。
字节数来自 `D_LFPDATA_SOURCE_CANDIDATE_LEDGER_V0_20260826.json`；文件数、变量名和
归档大小都不被当作物理电芯数或事件数。`not established` 表示尚未有可审计的一手
证据，不能用推测填补。

| 分类 | D:\\LFPData 对象（字节） | source_family_id（去重后） | 化学/物理电芯 | L80/区间/右删失可构造性 | 坐标与测量 | 许可/访问 | 目标角色 | 完成门槛 |
|---|---|---|---|---|---|---|---|---|
| 已进入历史 V1 训练 | `FastCharge`（27,946,112,408） | `MATR_A123_FASTCHARGE`，唯一 1 family | A123/LFP；历史 V1 package 在 p100 有 134 个分析电芯 | 历史 V1 complete-case：83 observed、51 right-censored；不是当前 V2 endpoint | 拼接后的 cycle index；历史口径，尚未通过 A35R1 共同测量/巡检门 | 已有授权 development release；私有原始归档不发布 | 仅历史 V1 训练/LODO；当前 V2 不可直接复用 | 新 V2 nominal/reference、风险集、巡检过程和 source-level OOF 全部重认证 |
| 已进入历史 V1 训练 | `ISU_ILCC_Figshare_v2_raw`（11,137,495,369） | `UCONN_ISU_ILCC_AGING`，唯一 1 family | 化学/测量体系按 ISU source-specific 记录；p100 历史 V1 有 243 个分析电芯 | 历史 V1：203 observed、40 right-censored；A2R1 观测定义为 189/174/15；两代不可混写 | 稀疏 RPT/循环位置，延迟入组；区间宽度与 CAR/日程仍未建立 | 已有授权 development release；按 Figshare 条件访问 | 仅历史 V1 训练/LODO；当前 V2 需重新资格 | delayed-entry、巡检原因、共同日程、reference 和 endpoint manifest 通过 |
| 支持/结果后诊断 | `BatteryLife_v11_Michigan_processed`（127,508,758） | `MICHIGAN_BATTERY_LAB_NMC` | NMC；40 个 at-risk（支持计算） | A35R1 support：40 events、0 censor；不等于删失可比 | 稠密 observation-order，gap=1 不能证明计划日程 | processed wrapper；许可与原始血缘仍需核验 | source-specific sensitivity；不增加当前 comparable/model-ready | capacity-reason taxonomy、planned schedule/CAR、共同稀疏日程和测量构念通过 |
| 支持/结果后诊断 | `SDU_Zenodo_14859405_V1`（2,694,002,794） | `SDU_MULTI_STAGE_NMC` | NMC；86 cells（A8 operational flow） | A8 routine endpoint：66 at-risk/66 events/0 censor；RPT/常规构念未同构 | 16 protocols；routine/RPT 混合且 72.4% comparator unresolved | Zenodo 条件待核验；仅保留审计产物 | operational support/diagnostic，不进入当前模型 | 标准化 RPT 或明确 protocol-conditioned estimand、逐 protocol 流量、许可通过 |
| 结果后敏感性诊断 | `BatteryLife_v11_Stanford_processed` / `Stanford_2.zip`（处理快照 1,353,123,197；custody archive 实际 6,534,047,028 bytes） | `STANFORD_PROCESSED_SELECTED_181`，只计 1 family | 处理后 181 members；物理 cell identity 与 186→181 边界未闭合，chemistry 未作为 LFP 证明 | A50R1/A50R2：181/181 observation-defined interval events、0 censor；不是 physical-cycle L80 | processed discharge-observation index；不是 cycle 100 | 受限内置 pickle 访问；匿名 prefix/endpoint 已导出，raw ID/member path 未导出 | post-result development-only sensitivity；不增加 family | 先解决 identity crosswalk、测量同构、物理/处理坐标和选择性删失；新规则不得结果后择优 |
| 结构/结果后诊断 | `11. Randomized Battery Usage Data Set`（1,196,790,062）+ `5. Battery Data Set`（209,671,599） | `NASA_AMES_18650`（与 ordinary ageing 合并去重） | 18650 campaign；A43R2 仅 34 个 ordinary entries，chemistry/物理独立性需核验 | A43R2 diagnostic：34 total→8 observation-index at-risk；4 first-crossing+4 censor；不构成 physical L80 | raw operation/discharge index 与 official cycle 未建立 | 仅 metadata/已审计无结局访问；许可待一手核验 | source-specific observation diagnostic；scientific increment=0 | 逐电芯三坐标映射、reference 缺失原因、campaign/chemistry crosswalk；未通过则排除 |
| 结构/结果后诊断 | `Farasis_Discovery_Learning_Zenodo_17654407_v1`（11,210,402） | `FARASIS_COMMERCIAL_NMC` | 公开说明 123 cells，7 个 mission-profile 特殊单元；NMC/协议需一手确认 | A40 代表文件未建立可审计 p100；尚无 L80/删失支持 | throughput/step/time 不等于 cycle；当前 p100 路线排除 | Zenodo/原始成员访问需按协议；当前无数值主分析 | excluded from current p100 route；可另立 EFC/time 研究 | 官方坐标映射、RPT 口径、许可和 7-cell crosswalk 全部通过，不能静默换尺度 |
| 下一版候选（优先级 1） | `SNL LFP`（1,157,422,326）+ `SNL Metadata.xlsx`（13,996） | `SNL_COMMERCIAL_18650` | LFP；30 physical cells（既有筛查） | 既有辅助门：2 at-risk、0 observed L80、7 censor、21 outcome-missing；未过 25-event 支持门 | CSV cycle/容量字段需新协议复核 | 一手许可与 metadata 需绑定；不得因失败放宽门槛 | 下一版 development qualification candidate；非当前 model-ready | 先写 source-specific protocol + RUN_STARTED；identity/measurement/endpoint/巡检审计；不足 25 事件则保留失败并转下候选 |
| 下一版候选（小样本诊断） | `Oxford`（266,242,526） | `OXFORD_KOKAM_POUCH`（暂定，需 crosswalk） | 8 pouch cells；chemistry 是否 LFP 未确认 | 公开每约 100 cycles 检查；样本过小，无法预期 25-event gate | 稀疏周期检查；与当前三来源不等构念 | 一手许可/论文定位待核验 | pilot/measurement diagnostic，不作为主开发 family | chemistry、cell identity、capacity/RPT、区间删失和最小支持门通过，否则仅敏感性 |
| 下一版候选（小样本诊断） | `CALCE_A123`（268,683,400） | `CALCE_A123`（暂定） | 约 2 个物理 cell IDs；A123/LFP 需一手核验 | 当前仅 metadata-only A48；L80/区间/删失未构造 | Excel protocol/周期坐标待审计 | 许可、条款和原始 payload 需新锁 | 小样本候选；不补数量、不进模型 | 物理电芯 crosswalk、端点与坐标、至少 25-event 支持门；失败不得救援 |
| 历史失败/未来重审 | `HUST_Mendeley_v2_original`（1,454,647,343） | `HUST_LFP_DISCHARGE_PROTOCOLS` | LFP 标识来自历史记录；物理 cell 数与可比性需重审 | 历史 auxiliary event gate failed；当前无可用事件流 | discharge protocol 坐标尚未统一 | Mendeley 条款需核验 | 仅失败留痕/未来候选 | 新协议、一手 endpoint/许可和不放宽的支持门；失败保持 immutable |
| 真正未见内部留出 | `TONGJI_Zenodo_6405084_raw`（1,672,743,341）+ metadata（6,901） | `TONGJI_COMMERCIAL_18650` | 个体数量与 chemistry 保持 sealed，不能从文件数推断 | 个体 L80/删失未开放；仅允许资格 aggregate 在模型锁后执行 | 坐标/测量真值封存 | process-sealed internal holdout；个体 truth 不得进入训练 | 永远不转训练；模型锁后只做预声明资格与评分 | 第 4 个 development family 和完整 model/metric lock 后 sealed prediction commitment，再由 custodian 返回最小评分 |
| 历史失败/过程封存 | `XJTU_Zenodo_10963339_V1`（2,438,769,934）+ preprocess（4,426,380） | `XJTU_NMC` | physical count 未在当前失败证据中闭合 | A5 support/holdout path failed；不作为当前事件或外部验证 | 坐标/测量未完成统一 | Zenodo/processed wrapper；角色不可逆 | 失败留痕；不可借失败结果救援为 development | 若未来新版本重审，需全新协议与角色；不得覆盖 A5 |
| 重复/保管排除 | `_lifetwin_custody`（20,966,585,551） | 无 family（重复/保管集合） | 不适用 | 不适用 | 不适用 | 项目 custody/scratch，不是可发布数据 | duplicate/custody only；不计新增数据 | 只做 bytes/哈希保管；不得从中计 family/cell/event |
| 重复/保管排除 | `BatteryLife_code_3b17bb5`（75,127,629）及 `XJTU_preprocess_official`（4,426,380） | wrapper/provenance only | 不适用 | 不适用 | 第三方处理代码/身份元数据 | 代码许可待核验；不等于原始数据授权 | provenance only；不计 source family | 仅用于 lineage/crosswalk；BatteryLife train/val/test split 不得进特征、fold 或阈值 |
| 未评价根目录/候选 | `2018-02-20_batchdata...mat`（2,022,599,329）、`2018-04-03_varcharge...mat`（89,125,795）、`initialdata_all.mat`（12,611,247）、`finaldata_4.mat`（74,727）、`finaldata_6and8.mat`（150,568） | 未建立 | 物理电芯/chemistry 未建立 | 无端点/事件/删失证据 | MATLAB 结构仅可在新 metadata-only 协议中审计 | 许可与来源需一手核验 | 候选队列，不进入当前训练 | 先 identity/license/measurement/endpoint；不得仅凭变量名或文件大小接入 |

## 选择与日期化执行顺序（不虚构完成状态）

目前没有“约 40 GB 一次性投入训练”的科学方案。约 40 GB 混合了历史已用对象、重复保管、处理 wrapper、不同 source family、不同化学和不同角色；只能按 family、表示、许可和估计对象去重。

1. **2026-08-27：已完成路线图与边界修正。** 明确 FastCharge/MATR 与 ISU raw 曾进入历史 V1 训练/LODO；当前 V2 仍 `comparable=0, model-ready=0, holdout=0`。不启动模型训练。
2. **2026-08-28：预定先审 SNL LFP。** 在读取任何容量/标签前，新建 source-specific protocol、实现锁、输入哈希和 `RUN_STARTED`；先做 identity、license、measurement、coordinate、reference、巡检过程和端点可构造性审计。已有 2 at-risk/0 event 的历史门槛不变，不能为凑数量放宽。
3. **2026-08-29：若 SNL 失败，保留失败并按预排序转 Oxford→CALCE。** 小样本只作 pilot/诊断；任何结果后换角色、换阈值或把 wrapper 计为新 family 均禁止。Farasis 只在官方坐标成立时另开 EFC/time 路线，不强行改名为 p100。
4. **2026-08-30 起：只有出现第 4 个共同 estimand、测量与巡检过程均可辩护的 development family，才生成新的 current release；随后才锁定 V2 特征、来源级 nested CV、区间删失模型、强/生存基线和不确定性评价。** 训练必须发生在资格、发布和模型锁之后。
5. **任何时点：Tongji 保持真正未见内部留出。** 它不进入训练；模型/预测 commitment 早于任何个体真值或评分返回。若没有可比开发来源，继续收窄研究，不把失败诊断包装成泛化证据。

以上日期是执行顺序而非已完成承诺；每一候选的终态必须由新 run 的 `RUN_STARTED`、输入哈希、逐文件流量、COMPLETE/FAILED 和 payload manifest 证明。
