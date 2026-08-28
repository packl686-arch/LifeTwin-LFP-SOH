# Tongji 过程封存前缀包运行计划 V1

冻结时间：2026-08-23 07:59:12（Asia/Shanghai）  
状态：**V1 真实读取前已冻结；训练与评分 No-Go**

V1 保留并取代失败的 V0 运行计划，不覆盖 V0 package ID。修订依据仅是 V0 在确定性序号
15 暴露的行顺序结构反例；没有查看身份、结局、预测或模型误差。MATR/ISU development
角色和 Tongji process-sealed holdout 角色不变。

执行顺序：

1. p50 前完整重验三个 ZIP 的字节数与 SHA-256；逐成员扫描到 EOF/CRC，只解析全部合法
   行的 `cycle number`，仅对 `cycle<=50` 的行数值化容量。
2. 清空该遍内存后，p100 前再次完整重验三个 ZIP；从源文件重新扫描，只对
   `cycle<=100` 的行数值化容量。
3. 每循环仍取正有限 `Q discharge` 最大值；不重编号、不插补、不外推。p 后容量和其他
   数值字段不得解析、聚合、缓存或导出，也不导出 p 后行数、最大循环或随访。
4. 纯前缀在险计数必须复现 p50=100、p100=78，p100 opaque-ID 集必须是 p50 子集，共同
   队列不得低于 25。
5. package schema 为 `confirmation-prefix-v0.4`；包只含规范 5 文件。随机 key 和 130 项
   raw-to-opaque 映射只保存到 D 盘 V1 封存目录，映射无结局。

规范机器计划：
[`TONGJI_PREFIX_PACKAGE_RUN_PLAN_V1.json`](TONGJI_PREFIX_PACKAGE_RUN_PLAN_V1.json)

- 规范内容 SHA-256：
  `cd345dbe9391dd598912d42b016f3c67282d9f95054cf58aa4a907617588881b`
- 文件 SHA-256：
  `aa14123782802b809f97f10706b394605f245fc9d48199d4795ed41e4be881a2`

任一哈希、schema、投影、计数、子集或包校验失败即终止，且同一 V1 package ID 不重试。
