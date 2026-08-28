# SNL 本地 30 对 CSV 开发角色修订 V0

生效时间：2026-08-23 01:42:34（Asia/Shanghai）  
状态：**结果前角色修订；不授权训练。**

## 决定

固定 Zenodo 处理快照只能在不读内容时证明 18 个 LFP 命名条目，低于预先冻结的 25 例
确认门。该确认候选保持失败，不重开、不降门。

`D:\LFPData\SNL LFP\SNL LFP` 中另有 30 对本地 LFP `cycle_data/timeseries` CSV。
在尚未打开任何 CSV header、容量或逐电芯结局的时点，将这一**不同表示**预先改为
`development_qualification_candidate`。它与处理快照仍属于同一
`SNL_PREGER_MULTI_CHEM_2020` campaign 和 `SNL_COMMERCIAL_18650` source family，绝不
增加独立来源计数，也不再具备确认资格。

## 权利边界

[Battery Archive 官方数据使用说明](https://www.batteryarchive.org/study_summaries.html)
声明站内数据经生成机构许可上传，并要求用于发表时引用原实验论文和 Battery Archive；
[SNL study 页面](https://www.batteryarchive.org/snl_study.html)把该活动明确连接到 Preger
等人的论文（DOI `10.1149/1945-7111/abae37`）。官方页面没有给这批 CSV 一个标准 SPDX
许可证，因此本项目只认定：可在保留署名和来源引用的研究中分析并发表派生结果；不假定
原始 CSV 再分发权或商业复用权。原始文件继续留在 Git 外。

## 修订时已知与未知

已知的是文件名级 30 对/60 文件，以及公开页面“LFP 电芯循环到 80% 容量、试验仍可能
继续”的总体描述。未读取任何 CSV header、容量、L80、随访长度或逐电芯结局。25 例门
早于本修订冻结，所以 30 的粗计数不会改变门槛。

下一步只允许：先对 60 个文件做字节哈希和配对守恒，再做 header-only schema；只有
在周期索引、容量字段、Q_ref、L80、删失和异常规则全部生成结果前哈希后，才能执行数值
guardian。任一门失败即停，`training_authorized=false`。

机器记录：[`SNL_LOCAL_DEVELOPMENT_ROLE_AMENDMENT_V0.json`](SNL_LOCAL_DEVELOPMENT_ROLE_AMENDMENT_V0.json)。
