# CURRENT_EVIDENCE_MAP｜A35R1 三来源支持、可比性审计、Farasis 诊断与 D:/LFPData A41/A42R1/A43R2/R1/R2 证据

状态时间：`2026-08-26T08:15:36.864761+08:00`

这是当前唯一主张治理地图；它取代旧的 MATR-only map。支持合格来源按 `source_family_id` 去重后为 **4 个唯一家族**（MATR、ISU、Michigan、SDU）；A35R1 本代已完成支持计算的是 **3 个唯一家族**（MATR、ISU、Michigan），重认证次数不增加 family count。历史可比候选为 3 个，但 **当前 analysis-eligible comparable 来源为 0 个**；校正后 model-ready 来源为 0 个，区间内部留出为 0 个。

A44R1 来源级可比性审计仍未建立可合并的主模型条件：MATR 为 134/83/51、ISU 为 189/174/15、Michigan 为 40/40/0（at-risk/events/right-censored）。三者 measurement/coordinate classes 不可直接互换；planned inspection schedule 未建立，CAR/非信息性巡检未证明，共同日程敏感性均未执行。因此历史候选不进入当前 pooled/LODO 主分析；A44R1 的当前可比增量为 0，训练仍为 No-Go。A44 初版保留为工程中间产物并由 A44R1 取代。

Farasis A37R2/A38/A39 均为 source-specific 结构、语义或坐标诊断；A40 进一步作 metadata-only construct decision，排除当前 physical-cycle/p100 主路线，EFC/time 仅保留为未激活的独立路线。A41/A42R1 确认 D:/LFPData 的 NASA 随机步行与普通老化目录属于同一 `NASA_AMES_18650` prior-exposed development family，并把两种 campaign 的身份交叉表固定、保持分开。A43R2/A43R2R1 保留 observation-sequence 诊断边界：34 total → 8 risk-entry，4 any first-crossing（3 persistence-confirmed，其中 B0033 后续恢复；1 persistence-unconfirmed，B0054 无下一条有效观察）+ 4 right-censored；其余 26 个为 reference_incomplete=4、landmark_unavailable=20、already_failed_before_diagnostic_index=2；没有官方 cycle number，因此不声称 physical cycle 100/p100，未导出个体容量/端点行，科学增量仍为 0。A43R2R2 旧工程中间产物保留但已明确由 A43R2R2R1 取代，当前解析入口只使用 R2R1。

V1 H1/H2、旧图表、MATR A1 参考规则不一致和 ISU A1 执行失败均保留为 historical/superseded/immutable evidence，不得填充当前 V2 摘要、主结果或 Q1 判断。ISU A1 的访问边界由 FAILED 终态和 current source-gate access artifact 共同绑定：manifest/container metadata 已读取并哈希；原始压缩成员 payload 未打开；个体数值/结局未访问。Tongji 仍是 process-sealed internal holdout with aggregate qualification exposure，不称外部或盲法验证。

下一步：在 A44R1 已确认的测量/巡检可比性缺口上，先冻结可审计的 source-specific observation model 与模型锁；当前模型训练仍为 No-Go。
