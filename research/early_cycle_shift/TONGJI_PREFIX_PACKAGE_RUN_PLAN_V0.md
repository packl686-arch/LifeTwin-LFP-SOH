# Tongji 过程封存前缀包运行计划 V0

冻结时间：2026-08-23 07:47:39（Asia/Shanghai）  
状态：**真实前缀读取前已冻结；仅授权 outcome-free 包生成，不授权训练或评分**

## 冻结角色

Tongji 三个化学档案共同属于 `TONGJI_COMMERCIAL_18650`，本次只作为
`process_sealed_same_path_holdout`。MATR 与 ISU 是 development families。Tongji 的任何
前缀、批次统计或真值不得用于表示、scaler、模型、阈值、选择器或 few-shot 校准。

资格阶段已经在受限 guardian 内物化过逐电芯 L80，并公开 85/63/63 的聚合计数；未导出
个体身份或结局。本包不能称完全盲，只能建立同路径过程封存边界。

## 两个独立读取

1. p50 前先对三个 ZIP 做完整 SHA-256 重验，然后逐成员只读到首个正整数原始循环号
   `>50` 的停止哨兵。
2. p100 前再次独立重验完整 snapshot，然后从源 ZIP 重新开始，只读到首个循环号
   `>100` 的停止哨兵；禁止从 p100 回切 p50。
3. 哨兵行只解释 `cycle number`，不解析该行容量或其他数值；成员不要求继续读到 EOF。
4. `1..p` 每个循环用当循环正有限 `Q discharge` 最大值；不重编号、不插补、不外推。
5. 只有完整 `1..p` 且所有前缀容量严格高于该化学分层 80% Q_ref 的电芯进入包。
   结果必须复现已冻结的纯前缀在险计数 p50=100、p100=78，且 p100 ID 集是 p50 子集。

## 输出与封存

仓库包目录只允许规范规定的 5 个文件。CSV 列固定为：

```text
opaque_cell_id, cycle_index, prefix_p, discharge_capacity_ah,
q_ref_ah, soh, chemistry_domain
```

包中不允许 raw ID、原始成员名、L80、事件、删失、随访、总长度或任何 p 后特征。每个
opaque ID 使用本次随机 32-byte key 的 HMAC-SHA256 生成。key 与 130 项 raw-to-opaque
映射只写入
`D:/LFPData/LifeTwin_process_custody/TONGJI_2022_PREFIX_V0_20260823`，不进入包或仓库；
映射不含结局。该目录仍由同一路径控制，不是外部保管。

## 失败规则

任一文件哈希、schema、身份、顺序、计数、子集关系或最终包校验失败即 fail closed，并
保留本次尝试；不得覆盖同一 package ID。角色或 snapshot 变化必须新开修订。预测承诺后
若再失败，本次留出尝试终止，不得换目标或改方法。

规范机器计划：
[`TONGJI_PREFIX_PACKAGE_RUN_PLAN_V0.json`](TONGJI_PREFIX_PACKAGE_RUN_PLAN_V0.json)

- 规范内容 SHA-256：
  `06b37c98b21b265c77dadb709757a2c9d1c09143167475b06ab9db91e54e6ef8`
- 文件 SHA-256：
  `2315d9e644b4462e8c5d4d61890f561e51653bc74a3065287372e40fcfc1d0bf`

生成器、启动脚本、测试、通用校验器、路线锁、snapshot、资格 summary、访问日志和环境
哈希均已写入机器计划。合成验证为 11 passed，Ruff 通过。
