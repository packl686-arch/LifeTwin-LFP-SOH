# Tongji 双地标资格运行计划 V0

日期：2026-08-23（中国标准时间）  
状态：**已在首次 CSV 数值数据行访问前冻结；训练仍为 No-Go。**

## 固定执行顺序

1. p=50 前复核三个完整 ZIP 的大小、MD5 与 SHA-256；
2. 按“档案名 → Unicode NFC/casefold 后的 CSV basename”顺序打开全部 130 个 CSV，
   每个成员读至 EOF/CRC，只解析原始 `cycle number` 与 `Q discharge/mA.h`；
3. 同一原始周期只取正有限放电容量最大值；不重编号、不补点、不插值、不外推、不做
   单调修复；
4. 只写 p50 汇总检查点，不导出身份、轨迹、L80 或随访；
5. p=100 前再次独立复核三个 ZIP，再用新句柄全量重读；p100 不得从 p50 读取派生；
6. 两个观察 L80 身份集合只在内存求交，最终只写两个汇总行、审计和 fail-closed
   验证结果。

冻结身份数为 `66 + 55 + 9 = 130`。三个化学分层共同计为一个 Tongji campaign 和一个
source family；它们是 NCA、NCM 与 NCM+NCA 商用 18650 数据，不计为 LFP family，也不
具备确认集资格。

## 运行前验证

- Tongji 资格逻辑、两遍运行器、正式脚本、两份测试、统一汇总验证器和依赖锁文件均已
  写入 SHA-256 冻结清单；
- 合成档案测试为 `26 passed`，Ruff 为 `all checks passed`；
- 规则、快照、中央目录清单和 header probe 均按文件与内容哈希绑定；
- 截至本计划冻结，项目尚未读取任何 Tongji CSV 数值数据行。

任何哈希、身份数、CSV 结构、EOF/CRC 或计数守恒失败都会终止。资格计数即使通过，也
只会进入项目级训练政策门，不能单独授权训练、LODO 或确认评分；不需要队员互审。

机器计划：[`TONGJI_QUALIFICATION_RUN_PLAN_V0.json`](TONGJI_QUALIFICATION_RUN_PLAN_V0.json)  
文件 SHA-256：`1ba0968d18dc643f064323d15de01015d24193d852783ae31c495f5b40ce7284`
