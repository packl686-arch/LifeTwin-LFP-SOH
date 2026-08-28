# LifeTwin 早周期论文复现候选包说明 V0

## 1. 当前状态

本目录描述的是 **Week 20 V2 公开复现候选包**，不是已经发布的仓库版本，也没有 DOI。
候选包采用“默认不纳入、只有明确白名单才纳入”的规则。2026-08-23 的工作只生成
文件清单、字节数和 SHA-256 哈希；没有复制、上传、提交、推送或公开任何文件。

本复现包服务于一篇“两来源探索性开发审计”论文。它能复核论文中的聚合数字、图件、
协议时间线和失败留痕，但不能把两来源结果升级成跨来源总体证据，也不能把 Tongji
过程封存包变成外部独立验证。

## 2. 三层复现能力

### A 层：稿件数字和图表审计

公开候选内容包含：

- 完整稿件、补充材料、当前状态和声明边界；
- MATR 与 ISU-ILCC 的聚合资格计数；
- 模型选择、H1、H2、区间与稳健性聚合报告；
- 六张核心图的 PNG、SVG、PDF 和绘图级聚合 CSV；
- 每个纳入文件的 SHA-256 哈希；
- 稿件—图表—机器证据映射和自动一致性审计。

这一层允许读者回答“论文中的数是否来自所指的冻结文件”“图背后的聚合数据是否
可见”“文件是否被悄悄替换”等问题。

### B 层：代码和协议审计

候选内容还包含早周期特征、数据完整性、LODO、选择性评价、稳健性、图件生成和稿件
校验所需的源代码与测试，以及环境锁定文件。读者可以检查：

- 物理电芯而不是周期行是否作为独立单位；
- 特征是否只用地标以前的周期；
- 右删失样本是否被伪造成已知寿命；
- 源家族是否完整留出；
- 未定义相关是否被强行填成 0；
- 风险分数并列是否用固定规则处理；
- 失败尝试和修订是否保留。

### C 层：从原始公开数据端到端重算

当前候选包 **尚不提供一键端到端公开重算承诺**。原因是原始公开数据需由使用者根据
原提供方许可自行获取；个体前缀、逐电芯结局、逐折预测和大型中间模型也暂未进入轻量
论文包。完成端到端重算还需要：

1. 从原提供方获取与冻结血缘一致的 MATR 和 ISU-ILCC 数据；
2. 运行源特异的资格与标签构造；
3. 通过数据许可、身份去重和快照哈希核验；
4. 在锁定环境中重跑 development LODO、H1/H2、区间和稳健性流程；
5. 比较新生成机器结果与候选清单中的哈希和聚合数字。

因此，A/B 层是当前可交付的审计复现；C 层仍是正式公开发布前的工程任务。不能把 A/B
层描述为“任何人已能从干净克隆完全重算全部结果”。

## 3. 明确排除的内容

候选包不纳入：

- Tongji 的任何输入、真值或评分包；
- 个体级前缀、标签、结局、逐折预测和风险分数表；
- 152,000 行稳健性预测表、拟合模型和其他大体积中间文件；
- 比赛材料、个人交付件、虚拟环境、pytest 临时目录和无关工作区内容。

排除并不表示这些文件被删除。它只表示它们没有进入本次轻量论文复现候选范围。
Tongji 仍是项目内部过程封存的候选留出；尚未打开输入、真值或评分，也不是第三方保管
的外部盲法验证。

## 4. 在当前工作区执行机器审计

以下命令均为只读核验或生成新的审计输出，不训练模型、不读取 Tongji、不发布文件。
在仓库根目录使用锁定的 Python 环境运行：

```powershell
.\.venv\Scripts\python.exe -m ruff check `
  scripts\assemble_early_cycle_manuscript.py `
  scripts\revise_week19_manuscript.py `
  scripts\revise_week20_manuscript.py `
  scripts\validate_early_cycle_manuscript.py `
  scripts\build_week20_reproducibility_manifest.py `
  scripts\simulate_source_level_precision.py
```

校验完整稿件与冻结机器证据：

```powershell
.\.venv\Scripts\python.exe scripts\validate_early_cycle_manuscript.py `
  --workspace . `
  --manuscript research\early_cycle_shift\manuscript\LIFETWIN_FULL_MANUSCRIPT_V3_20260823.md `
  --bibliography research\early_cycle_shift\literature\references.bib `
  --output research\early_cycle_shift\week20_outputs\manuscript_audit_v2_a1.json
```

生成失败关闭的候选发布清单：

```powershell
.\.venv\Scripts\python.exe scripts\build_week20_reproducibility_manifest.py `
  --workspace . `
  --policy research\early_cycle_shift\reproducibility\PAPER_RELEASE_POLICY_V2_20260823.json `
  --output-dir research\early_cycle_shift\week20_outputs\reproducibility_manifest_v2_a6
```

V2 不再使用 `manuscript/*.md` 这种会随目录新增草稿而漂移的规则。正文、补充材料、竞品
矩阵和审计文件逐个指定；图件、协议、代码和测试集合同时锁定预期文件数与路径集合哈希。
生成器还对聚合 CSV/JSON、竞品矩阵和正文图注执行内容/模式检查，把路径检查和内容断言
分开报告。输出只包含相对路径、字节数、文件类型和哈希，不写入本机绝对路径。

## 5. 如何理解哈希

SHA-256 可以看成文件的“数字指纹”。只要文件中的任意一个字节改变，指纹几乎必然
改变。它能证明“现在拿到的文件和清单登记的文件逐字节一致”，却不能证明：

- 研究设计合理；
- 数据没有系统偏差；
- 统计推断能推广到新来源；
- 模型准确或可靠；
- 文件最初的内容是真实世界的完整描述。

所以本项目把哈希当作审计工具，而不是科学正确性的替代品。

## 6. 环境和版本边界

环境声明由 `ENVIRONMENT_LOCK_V1_20260823` 记录。正式发布前仍需完成独立干净
环境重建测试，并把可引用的代码修订号与归档 DOI 写入最终 Data and code availability
statement。在这两项完成前，稿件中的可用性段落必须保留“candidate / draft”措辞。

## 7. 科学边界

当前投稿候选图位于 `week16_outputs/core_figures_v4_a1/`。图生成器固定了 SVG/PDF 元数据
和 SVG 哈希盐；在同一锁定环境的第二个临时目录中重建后，27/27 个文件哈希完全一致。
这证明当前图件生成的字节级确定性，不证明其科学结论可以推广。

当前结果来自两个开发 source families；每一折实际上只从一个来源训练并在另一个来源
描述。五个随机种子不是五个独立数据域。p100 的 bootstrap 区间是在这两个已观察
campaign 内按电芯条件重采样，不能解释为对“未来来源总体”的置信区间。主点风险只在
observed-\(L_{80}\) 完整案例上计算；右删失问题没有因为加入 AFT 候选而解决。

`source_level_precision_v1_a3` 是下一协议的前瞻性设计敏感性，不是新电池实验。它用
60 个假设情景说明两个 holdout family 往往只能给出很宽的来源级区间，因此“至少五个总
family”只是工作流下限。A3 的 6/6 文件可逐字节重建，但这不增加现有两来源结果的证据等级。

本候选包最可复现的发现是失败模式：联合风险分数饱和、阈值跨来源退化、区间欠覆盖，
以及固定并列规则制造的伪稳定。它不是一个经外部验证的高精度寿命预测产品。
