# LifeTwin SCI/JCR-Q1 效能论文目标 R2（2026-08-28）

## 目标重定向

最终目标明确为一篇有正向实证结果的 SCI/JCR-Q1 效能论文，而不是把失败审计包装成论文主贡献。现有审计、失败链和数据治理产物继续保留，作用是证明研究边界、保护未见数据和支撑复现；主文转向“早期信息是否能在来源变化下产生可用排序，以及拒绝机制是否能避免无依据签发”。

## 当前正向主张（已由 A72R2 支持）

在四个来源家族上用前五个有效容量检查构建的、按来源家族等权的 pairwise logistic 模型，在未参与开发的 RWTH 过程封存内部留出上，对 603 个可识别配对取得 accuracy=0.9536、AUC=0.9872；它与直接第五次容量排序基线准确率相同，但 AUC 高 0.0023，并略高于随机森林基线的 AUC 0.9798。该主张限定为来源特异 observation-ordinal ranking；不能改写为物理 cycle-100 或跨来源绝对 L80 预测。

## 仍需完成的 Q1 证据

1. 用最高可识别的 campaign/protocol/batch 簇完成 group-aware nested CV 和不确定性区间。
2. 在同一前缀、端点、预算和折分下公平运行 Severson ΔQ(V)、AFT/区间生存和可执行的 BatteryLife/CyclePatch、BatLiNet 基线。
3. 逐项预声明消融：去掉 family-equal、去掉 trajectory features、去掉 support/reject gate、去掉 pairwise interval truth。
4. 冻结风险—覆盖、拒绝成本、校准和多重性方案；A51R5 仅作为 fixed-OOF conditional bootstrap 补充，不能充当算法级 CI。
   A73 已对 A72R2 进行了 48-cell conditional cluster bootstrap；它用于补充展示，不改变 A72R2 的一次性留出身份，也不提供算法级显著性结论。
5. 获得第二个真正未触碰来源，或明确将论文结论限定为单个过程封存内部留出。Tongji 已消耗且不得重用。
6. 形成 clean-clone/clean-archive 最小复现包，并将当前稿、模型、预测承诺、RWTH 评分和语义校验器闭合绑定。

## 论文定位

建议标题方向：**Selective early-life ranking under source shift: a four-family battery benchmark with a prospective process-sealed holdout**。

主创新必须由可证伪实证支持：来源家族隔离的前缀排序、显式拒绝/支持门、预真值预测承诺和同配对强基线。哈希、协议版本数量、失败次数和下载工程不是创新效果，也不是 JCR-Q1 的通行门槛。

## D 盘数据口径

FastCharge/MATR 与 ISU 历史上确实进入过 V1 训练/LODO；这不等于当前 V2 已把 D 盘约 40GB 整体一次性投入训练。新增对象仍按 source-family、化学、测量构念、坐标、许可和角色逐项接入。RWTH 目前是正向过程封存内部留出；Stanford、NASA、Farasis、CALCE 等没有被冒充为新的可比训练家族。每个新来源必须先经过 outcome-free 资格和测量构念门，再进入新的当前训练。

## 时间顺序

先完成 source/campaign 去重、端点可构造性和测量/坐标比较；再冻结输入、特征、折分、基线、拒绝和推断；再生成 release；最后才训练或打开新的未见数据。任何失败都保留并切换到预排候选，不改写旧结果或放宽门槛。
