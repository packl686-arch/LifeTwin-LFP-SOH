# 第 16 周决策稳定性补充分析｜A1 失败记录

日期：2026-08-23  
状态：`terminal_pre_output_path_length_failure`

## 发生了什么

脚本成功验证冻结输入 SHA-256、读取 152,000 行并在内存中完成比较单元计算；在写第一份 `decision_stability_units.csv` 时，Windows 传统 260 字符路径限制触发 `FileNotFoundError`。

## 结果暴露状态

- 没有 CSV/JSON 指标文件写出；
- 终端没有打印 Jaccard、翻转率或风险排序相关数值；
- 只留下一个空的长路径输出目录；
- 没有重训、重选阈值、读取 Tongji 或覆盖第 13 周文件。

## 机械修复

- 在创建目录和计算前先检查全部目标文件路径长度；
- 输出改到更短的新目录 `research/early_cycle_shift/week16_outputs/decision_stability_v1_a2`；
- 指标、输入哈希、比较单元、常数相关处理和汇总规则不变；
- A1 永久保留，不删除空目录或改写为成功。
