# D:\LFPData 数值接入路线图 V5｜A72R2 后事实态

V5 是对 V4 的前向事实勘误。V4 的 `A44R2`、`interval_holdout=0`、`tongji_truth_accessed=false` 仅代表 2026-08-27 生成时的历史快照，不能描述 A64/A72R2 后的状态。

## 当前事实

- 历史 V1 已训练：MATR/FastCharge 与 ISU raw 曾进入 complete-case 训练/LODO。
- 当前 V2 source-specific pairwise 开发模型：A67 使用 Farasis、MATR、Michigan、ISU 四个 family，共 25,943 个训练配对。
- Tongji：A64 已访问真值并失败；角色永久为“已消耗的失败内部留出”，永不转训练、永不重开。
- RWTH：A71R3 先提交预测承诺，A72R2 后访问真值并评分；角色永久为“已评分的过程封存内部留出”，不称 external/blinded。
- 现有 D 盘对象中没有未触碰 holdout。SNL、Oxford、CALCE、HUST、XJTU、Stanford、NASA 等只保留开发、诊断、重复/保管或失败角色，不得为补验证而升格。
- current absolute-L80 comparable=0、corrected absolute-L80 model-ready=0；source-specific pairwise model families=4；scored internal holdout families=1。

## 接下来的执行顺序

1. 校正一完成后暂停，不启动新 A 编号实验。
2. 仅在用户确认后进入校正三：对 A72R2 主模型与 `direct_pos5`、pooled logistic、random forest 做增值归因，并做 margin 敏感性和 Tongji 失败的开发侧归因。
3. 不再从现有 D 盘对象中寻找或改造 holdout；未来只有真正新接入、且在读取任何字节前预留角色的数据，才可能成为新 holdout。
4. 归因/消融完成后再按结果收窄论文主张和更新稿件。

不存在“把新增约 40GB 一次性投入训练”的科学合理方案；custody、wrapper 与重复归档不增加独立 family，保管对象也不自动获得训练资格。
