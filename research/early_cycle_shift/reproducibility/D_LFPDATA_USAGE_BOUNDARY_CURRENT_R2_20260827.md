# D:\\LFPData current usage boundary R2 (2026-08-27)

这是当前边界的追加式修正；R1、各次运行和失败文件均保留。先前“D 盘对象未进入训练”的笼统说法已更正：

- `FastCharge`（27,946,112,408 bytes，`MATR_A123_FASTCHARGE`）和
  `ISU_ILCC_Figshare_v2_raw`（11,137,495,369 bytes，`UCONN_ISU_ILCC_AGING`）
  确实随已授权 development release 进入过历史 V1 的 MATR+ISU
  complete-case 训练/LODO。对应历史 package manifest 分别报告 p100
  分析行 134（83 event/51 right-censored）和 243（203/40）。这些是
  历史证据，不是当前 V2 模型结果。
- 当前 V2 没有任何 D 盘来源被重新晋升为 model-ready：当前科学指针仍为
  A44R2，current comparable=0、model-ready=0、interval holdout=0，训练、
  LODO 和留出评分均为 No-Go。
- 新增约 40 GB 不是一个独立队列。约 20.97 GB 的 `_lifetwin_custody`
  是重复归档/保管；BatteryLife wrapper、同一 family 的 raw/processed
  镜像、不同化学和不同测量制度必须按 source_family_id 与身份交叉表去重。
  Tongji 仍是 process-sealed internal holdout，不能转为训练；Stanford、
  NASA、Farasis 等本轮只形成结果后或结构诊断，不能自动增加 family。

完整逐对象路线、字节数、角色和门槛见：
`D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827.{md,json}`。

## 使用边界

历史 V1 的 FastCharge/MATR 与 ISU raw 使用必须标为 `historical_v1_training`；
任何 A50/A53/A43 等后续 D 盘访问都必须标注具体版本、读取层级和证据角色。文件大小、MAT 变量名、处理成员数和 header shape 不是物理电芯数、L80 事件或预测特征。新数值接入必须先写新协议、输入/代码哈希和预读 `RUN_STARTED`，再读容量/标签；失败只能追加 FAILED/partial 记录，不能换阈值或换角色救援。

截至本文件日期，没有“把约 40 GB 整体一次性投入当前模型”的科学合理方案。下一顺序是 SNL LFP→Oxford→CALCE（均先资格审计，预计可能失败），Farasis 仅在官方坐标成立时另开 EFC/time estimand；只有新增 family 同时通过身份、测量构念、坐标、巡检和区间删失门，才可在新 release 后讨论当前 V2 训练。Tongji 的模型锁、预测 commitment 和个体真值封存顺序不可改变。
