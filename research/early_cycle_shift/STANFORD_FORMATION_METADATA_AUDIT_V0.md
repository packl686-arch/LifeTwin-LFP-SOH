# Stanford formation 官方元数据初审 V0

日期：2026-08-23（中国标准时间）  
状态：**官方活动、权利和两个运输对象已识别；版本/身份/地标资格仍未关闭。**

## 已核验事实

- Stanford Chueh Lab 把 Cui et al. formation 数据指向官方 `data.matr.io/8`；页面许可为
  **CC BY-NC 4.0**，不是可无限制商用的 CC BY；
- 当前版 `data_03032025.tgz` 为 15,639,357,254 bytes，上传于 2025-03-03；原始版
  `data.tar.gz` 为 3,254,154,716 bytes，上传于 2024-07-31；本轮 HEAD 只读获得的
  multipart ETag 不是文件 MD5，不能替代下载后的 SHA-256；
- 论文报告 186 个 0.24 Ah、SC-NMC532/人工石墨单层软包电芯，62 个 formation 协议、
  每协议 3 个重复，formation 后使用相同 aging 工况；公开的寿命范围约 400–1,300
  循环只是聚合暴露；
- 官方数据包含 raw formation 和 BEEP structured aging；是否有足以重新推导 L80 的原始
  aging 容量、以及 current/original 的成员差异，仍须在字节冻结后审计。

## 当前保守判定

论文 186、后续处理版 181、BatteryLife v7 41 三个计数尚未建立成员映射。它们都是同一
formation/aging 活动的不同版本或子集，绝不能拆成独立 campaign/family。当前没有下载
任何一个 archive，也没有读取成员、逐电芯容量、L80 或寿命。

15.64 GB 当前版不是默认立即下载项：先完成正在进行的 ISU 资格和 Tongji 取舍；若仍需
Stanford，先明确 current/original 的选择、剩余空间和 CC BY-NC 发布边界，再冻结字节、
186/181/41 身份映射、p50/p100、Q_ref、观察 L80 与删失。它是 NMC，不增加 LFP family。
