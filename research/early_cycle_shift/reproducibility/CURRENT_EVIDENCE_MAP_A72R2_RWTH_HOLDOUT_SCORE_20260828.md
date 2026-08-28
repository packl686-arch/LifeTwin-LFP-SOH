# Current evidence map | A72R2 RWTH positive internal holdout

状态时间：`2026-08-28T11:43:27.091358+08:00`

A67 四来源 source-specific pairwise model 在 RWTH 真值访问前完成锁定；A71R3 先形成预测承诺，A72R2 随后评分。

RWTH 结果：48 total → 48 at risk → 48 interval events + 0 right-censored；603/818 对可识别；primary accuracy 0.9536、AUC 0.9872。该结果是正向的过程封存内部留出，不是 external/blinded validation，也不建立 physical-cycle L80。

当前 absolute-L80 cross-source comparable=0、corrected model-ready=0；四来源 pairwise development model 已存在。下一步转向新增可比开发来源、强基线、公平不确定性与稿件主结果。
