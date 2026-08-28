# 第 3–4 周任务板｜数据资格门

> **HISTORICAL / SUPERSEDED TASK VIEW.** 本表保留第 3–4 周当时记录；当前有效协议、最近完成执行和
> 科学来源计数统一见 `q1_v2_outputs/CURRENT_RESEARCH_STATE_POINTER.json` 与 `CURRENT_STATUS.md`。
> 旧任务的“完成”不等于 A16 科学门通过或 JCR Q1 就绪。

计划周期：2026-09-07 至 2026-09-20  
提前审计：2026-08-22  
目标：判定是否存在至少 3 个合格原始 campaign、来自 3 个独立 source families，并有
1 个可锁定确认集。**不训练模型。**

## 任务与执行证据

| 截止日 | 任务 | 执行机制 | 完成门槛 | 当前状态 |
|---|---|---|---|---|
| 2026-08-30 | 关闭协议 6 个 P0 | Codex + schema/claims 检查 | V1 仍可被证伪，历史 P0 均有处理记录 | 设计层已修订；待数据特定规则 |
| 2026-08-30 | 补齐四篇直接近邻文献 | 官方来源与可复现检索日志 | 元数据入 CSV/Bib；创新和禁用主张同步 | 已完成底稿 |
| 2026-09-06 | 两人 30 分钟口头互审 | 不适用 | 已从关键路径删除 | `cancelled_by_user` |
| 2026-09-09 | 权利询问发出并归档 | 不发送；许可不明即排除 | 只使用有可归档明确条款的版本 | 原队员任务取消；来源按许可门处理 |
| 2026-09-11 | 冻结聚合器—原始 campaign 血缘表 | Codex + crosswalk 一致性测试 | 所有候选 campaign 有映射，同 family 共同留出 | 12/12 已有机器映射；MATR 本地 135 个已关闭活动归属，其余来源仍待文件级证据 |
| 2026-09-12 | MATR 快照、身份与地标资格 | 字节哈希 + identity-only + summary guardian | 140 文件、135 barcode、活动/许可、p50/p100、L80/删失与直接前缀回执 | 已完成并通过单来源门：两个 p 均 134 在险、83 观察事件、51 右删失、1 前缀不足；论文 124 子集条码不影响项目自有资格但仍待严格复现 |
| 2026-09-13 | HUST 身份/schema/资格 | 受限 guardian + 直接前缀读取回执 | snapshot、77 ID、独立 p50/p100、Q_ref/L80/删失汇总 | 已完成并按冻结门失败：官方 Mendeley v2 原始与 Zenodo 处理快照分别运行，两个表示的 p50/p100 都是 77/77 完整、0 个观察 L80、77 个右删失；不降门、不导入外推标签 |
| 2026-09-14 | UConn LFP 身份/schema 清单 | 官方目录 + 受限 manifest 工具 | 64-cell snapshot/hash、family crosswalk、无结局前缀 schema | 16 行页面清单完成；精确字节/hash 阻塞 |
| 2026-09-15 | SNL 原始本地表示身份/schema/资格 | 精确快照 + 原始循环号 guardian + 直接前缀回执 | 30 对文件、权利边界、独立 p50/p100、Q_ref/L80/删失与不插补证明 | 已完成并按冻结门失败：两个 p 均 28 在险、7 个观察 L80、21 个右删失、2 个前缀不合格，共同事件 7；V0 结构失败保留，V1R1 validator 为 `blocked_as_designed` 且 issues 为 0 |
| 2026-09-16 | 四家 LFP 地标资格汇总 | 只输出汇总的受限执行器 | MATR、HUST、SNL、UConn 返回冻结 p=50/100 schema | MATR真实汇总 Pass；HUST 两个表示与 SNL 原始表示均 Fail；UConn 仍阻塞 |
| 2026-09-17 | 留出候选判定 | 自动数据门 | SNL 处理表示 18<25，原始表示只有 7 个观察事件；UConn 须通过 snapshot/family/prefix/L80 全门 | SNL 两条表示均退出确认路径；UConn 仅为过程封存候选，未锁定 |
| 2026-09-17 | 确认前缀包机器门 | fail-closed 校验器 | 禁用字段、p 后循环、完整网格、计数、文件库存与 SHA-256 | Tongji V0 因行顺序假设 fail closed 并保留；结果无关 V1 规则先冻后运行，p50 100 cells/5,000 rows、p100 78 cells/7,800 rows、共同 78，V0.4 validator issues=[]。包与同路径 custody 就绪，但模型输入打开/真值/评分未授权。 |
| 2026-09-19 | 多化学备用初审与逐源资格 | 官方来源、受限流式 guardian 与 registry 测试 | 逐 campaign 核验，不把聚合器当数据集 | ISU-ILCC 已完成 raw 快照、251-ID 和双地标资格：两个 p 各 203 观察 L80。Tongji 也已完成三 raw ZIP、66/55/9 共 130-ID、header 和双遍 EOF 资格：p50/p100 观察 85/63、共同 63，单来源门 Pass；三个 chemistry 档案只计一个 family。RWTH 与 Stanford 保留为未启用备用，不为凑数继续下载。 |
| 2026-09-20 | 数据门决策 | 机器记录 | `authorize / multi-chem revise / question revise / stop` 四选一并哈希 | A4 已冻结：3/3 来源数量门 Pass，多化学协议与角色锁定，Tongji outcome-free 包和 custody 就绪；目标输入仍不可打开，MATR/ISU 开发包、指标/seed/模型网格、环境和授权尚未齐，训练仍 No-Go。 |

## 数据门检查表

每个候选必须同时回答“是”，才计入合格 campaign：

- [ ] 原始实验活动和 source family 已识别，且同 family 相关 campaign 共同留出；
- [ ] 物理电芯 ID 可去重，聚合平台副本不会跨折；
- [ ] 原始数据使用、派生结果发布和再分发边界有可归档依据；
- [ ] 文件版本、字节数和 SHA-256 已冻结；
- [ ] p=50 和 p=100 的输入前缀只包含地标前信息；
- [ ] 每个前缀分别满足 `SOH(p)>80%`，观察标签满足 `L80>p`；
- [ ] 右删失、随访截止、异常恢复、Q_ref 和排除理由已汇总；
- [ ] 没有使用完整轨迹长度、预计算 life label 或结局暗示字段做筛选；
- [ ] 角色明确为 development、few-shot、process-sealed holdout 或可选 external confirmation；
- [ ] 若为留出/确认，访问日志、预测先哈希和一次性评分流程已就绪。

## AI-only 连续执行说明

按 2026-08-22 用户安排，队员互审、双签和队员 B 保管已取消。AI 可以连续完成公开
元数据、机器可读登记、协议、纯合成流水线和后续数据门内任务；训练授权改由数据门与
机器冻结记录共同触发。完整边界见
[`AI_ONLY_INTERIM_EXECUTION_20260822.md`](AI_ONLY_INTERIM_EXECUTION_20260822.md)。

## 当日硬停条件

出现以下任一情况，停止该来源处理并登记：

- 权利不清且需要打开或再分发原始数据才能继续；
- 无法建立物理电芯 crosswalk；
- p=50/100 的在险资格需要查看目标误差后才能决定；
- 预计算寿命与原始容量阈值无法区分；
- 确认候选已被建模方查看逐电芯真值；
- 合格样本或事件数不足以支持预注册比较。

## 产出

1. 更新 `DATASET_ELIGIBILITY_REGISTRY_V0.csv`；
2. 每库身份/schema manifest 与哈希；
3. 仅汇总的 landmark/censoring 资格表；
4. 明确许可证据或排除记录；
5. `TRAIN_AUTHORIZATION_<date>.json` 或新的暂停/改题决策记录。

## 2026-08-22 本地外部根目录复核

用户声明的完整本地数据根目录已确认存在于工作区之外；仓库没有原始数据副本或目录链接。
当时整库为 373 文件，不能继续冒充 2026-08-06 的 261 文件冻结快照，差异来自 NASA ZIP
与解压表示切换。LFP 聚焦复核和 MATR 家族清单见
[`LOCAL_LFP_ASSET_AUDIT_20260822.md`](LOCAL_LFP_ASSET_AUDIT_20260822.md)；这关闭了本地存在性、
MATR 字节和身份问题。后续又用官方项目页与复现 notebook 关闭了本地 campaign 归属和
CC BY 4 权利字段，并按预冻结规则完成 p50/p100、Q_ref、观察 L80、删失和隔离前缀回执。
当前项目已有 3 个合格 campaign：MATR Severson（LFP）、ISU-ILCC（NMC）和 Tongji
（NCA/NCM/NCM+NCA），分别属于 3 个保守独立开发 families；论文 124 子集条码只影响
严格论文复现，不改变 MATR 的
135 原始候选资格结果。HUST 官方 Mendeley v2 原始归档随后也完成完整哈希、
静态 Pickle 审计、精确白名单重建、规则先冻与双地标 guardian，结果与处理快照一致地
失败。SNL 本地 30 对原始 CSV 随后完成权利分级、60 文件哈希、header/循环号结构审计、
V0 永久失败记录和 V1 双地标 guardian；两个地标虽各有 28 个在险，但只有 7 个观察
L80，仍按 25 事件门失败。其处理表示只有 18 个 LFP 命名条目，也不能作确认。ISU 随后
在结果前冻结规则下完成两次独立 251 对读取，两个地标各有 203 个观察 L80，单来源门
通过；但它是 NMC，且与 UConn 保守共同 family。Tongji 随后按结果前冻结规则完成三个
官方 ZIP 的双遍审计，p50/p100 观察 L80 为 85/63，共同 63，成为第 3 个开发 family。
当前合格 LFP family 仍只有 MATR，也没有外部确认集。多化学协议、family-LODO、
MATR/ISU development 角色和 Tongji 同路径过程封存角色已冻结；Tongji outcome-free 包及
仓库外映射 custody 已通过 A4 准备门，但目标输入仍不可打开。开发包生成器、指标/seed/
模型网格、环境与授权记录尚未齐全，因此训练仍为 No-Go。
