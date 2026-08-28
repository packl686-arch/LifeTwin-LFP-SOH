# ISU-ILCC 双地标资格运行计划 V0

日期：2026-08-23（中国标准时间）  
状态：**在 251 对全量资格读取前冻结；训练仍 No-Go。**

## 将执行什么

1. p=50 前重新校验两个完整 ZIP 的大小、MD5 与 SHA-256；
2. 用新 ZIP 句柄依次读取全部 251 对 JSON，所有成员读到 EOF/CRC，只在内存保留资格所需
   顶层字段；
3. 只写 p50 汇总检查点，不写身份、轨迹或结局；
4. p=100 前再次独立校验两个完整 ZIP，再用新句柄重读全部 251 对；
5. 两次观察 L80 身份集合只在内存求交，最终写两个汇总行和 fail-closed validator 结果。

p100 不从 p50 读取派生；每个成员的选定字段投影上限固定为 64 MiB。任何 snapshot/代码
哈希变化、身份不守恒、CRC/schema 错误、投影超限或汇总计数不守恒都会终止。

## 不会执行什么

- 不打开或执行 238-byte `.m` 补充文件；
- 不物化 QV 或数值时序，不读取 `capacity_fade` / `Q_interpolated`；
- 不导出逐电芯 ID、前缀、容量、L80 或随访；
- 不训练、调参、运行正式 LODO 或确认评分；
- 不需要队员互审或签字。

机器计划：[`ISU_ILCC_QUALIFICATION_RUN_PLAN_V0.json`](ISU_ILCC_QUALIFICATION_RUN_PLAN_V0.json)，
文件 SHA-256 为
`cdded9b2530996b9d26b81704d84eeb7b5ddfe4cc18aad0f67084e05441405b7`。

即使 ISU 通过，它也是 NMC 且与 UConn 保守共同 family；项目最多从 1 个合格 family 增至
2 个，仍不足训练所需的 3 个独立 families，也不能成为 LFP 确认集。
