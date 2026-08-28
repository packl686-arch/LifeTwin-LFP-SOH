# D:\LFPData 当前使用边界 R7（2026-08-28）

这份文件回答一个容易被误解的问题：D 盘数据并不是“从未进入训练”，但也绝不是“约 40GB 整体一次性进入当前模型”。必须按协议代际、source family 和数据角色区分。

## 已经进入历史 V1 训练

- `FastCharge`（27,946,112,408 bytes，`MATR_A123_FASTCHARGE`）进入过历史 V1 complete-case 训练/LODO。
- `ISU_ILCC_Figshare_v2_raw`（11,137,495,369 bytes，`UCONN_ISU_ILCC_AGING`）进入过历史 V1 complete-case 训练/LODO。

这两项历史使用事实不等于当前 V2 的绝对 L80 可比证据；V1 文件保留为历史协议代际。

## 已进入当前 V2 的开发模型

A67 在 RWTH 真值访问前锁定并训练了四来源 source-specific pairwise 模型：Farasis、MATR、Michigan、ISU，共 25,943 个训练配对。它使用前五个有效容量检查构造九个前缀特征，按 source family 等权，主模型为逻辑排序器，随机森林为固定比较器。该模型支持当前正向排序论文路线，但不自动把异质来源变成共同 physical-cycle L80 estimand；因此 current absolute-L80 model-ready 仍为 0。

## 已用于真正的当前验证，但没有进入训练

RWTH（`RWTH_NMC`）保持不可逆的过程封存内部留出。A71R3 先生成 48 个电芯的预测承诺，A72R2 后打开允许的后续 CU/CUv2 2-A 容量检查并评分：48/48 at risk、48/48 interval events、0 right-censored，818 个接受配对中 603 个可识别。主模型 accuracy=0.9536、AUC=0.9872。该结果是 positive prospective internal holdout score，不是 external、blinded 或 physical-cycle L80 validation。

## 仅做结构/结果后诊断或保持排除

Stanford-181、NASA、CALCE、SNL、HUST 等没有被冒充为新的可比训练 family；Tongji 已消耗且永不转训练。Farasis 的 raw 坐标诊断与 A67 的 source-specific pairwise 使用是两个层次：前者没有建立 absolute-L80 坐标，后者是当前正向排序模型的开发输入。custody/wrapper 重复归档也不增加 family 数。

## 接入原则

未来新来源仍按固定顺序接入：去重与 source/campaign crosswalk → 许可与测量构念 → 坐标、参考容量和区间/删失端点 → outcome-free prefix firewall → 先生成 release 和 `RUN_STARTED` → 再训练或打开未见数据。任何来源失败都保留失败并切换到预排候选，不通过放宽门槛制造正结果。

机器可读对应：`D_LFPDATA_USAGE_BOUNDARY_CURRENT_R7_20260828.json`；主论文草稿：`manuscript/LIFETWIN_CURRENT_EFFICACY_MANUSCRIPT_A72R2_20260828.md`。
