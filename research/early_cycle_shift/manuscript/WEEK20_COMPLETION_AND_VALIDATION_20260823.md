# Week 20 完成与验证记录

日期：2026-08-23  
状态：**阶段产物完成；JCR Q1 科学门未通过**  
Tongji：input=false、truth=false、scored=false  
外部动作：未提交、未推送、未上传、未发布、无 DOI

## 1. 必须分开的两种“完成”

| 维度 | 当前状态 | 含义 |
|---|---|---|
| 第 1–20 周阶段产物 | **完成** | 协议、代码、正式开发实验、负结果、图、论文、复现候选和教学报告已形成 |
| H1/H2 科学假设 | **未成功确认** | H1 20/20 单元不可估；H2 开发证据不支持联合分数 |
| JCR Q1 科学 P0 | **未关闭** | 缺新增独立来源、来源级嵌套、删失感知主任务和公平强基线 |
| Tongji 确认 | **未执行** | 输入、真值、评分均未打开；旧路径科学停止 |

## 2. 本轮最终整改

1. 修正模型事实为七类：source median、Ridge、Elastic Net、Random Forest、HGB、Gaussian
   Process、log-normal AFT；没有把 Weibull AFT 写进正式 V1；
2. 修正 ISU chemistry 为 NMC/graphite，并保留 source/chemistry/lab/endpoint 完全混杂边界；
3. 生成六图 V4 A1：Fig. 1/6 版式修复，六张图原尺寸人工查看，独立重建 27/27 哈希一致；
4. 形成英文全文 V3：六图按首次出现顺序各调用一次，图注可独立解释 cohort、family、
   seed、complete-case 和 post-result 边界；
5. 稿件证据审计由 14/14 提升为 16/16，新增图调用/图注/顺序检查和“删除 Fig. 1 图注
   必须失败”的负对照；
6. 发布政策 V2 取消漂移的 `manuscript/*.md`，改成精确成员和数量+路径集合哈希；171 个
   候选成员中 48 个执行内容级扫描，违规 0；
7. 建立来源级 estimand 与精度敏感性：60 个假设情景说明两个 holdout family 往往给出
   很宽的来源级区间；A1/A2 失败保留，A3 6/6 文件可逐字节重建；
8. 把新手报告升级为 V3.0，增加“阶段完成≠科学通过”、图注、发布合同、source-level
   Student-t 区间和 A1/A2/A3 血缘教程；
9. 生成新的 DOCX V3，旧 Word 文件未覆盖；
10. 重新运行早周期/选择性测试：209 passed、1 个 Gaussian Process 收敛 warning。

## 3. 主要产物与指纹

| 产物 | 字节 | SHA-256 |
|---|---:|---|
| `LIFETWIN_FULL_MANUSCRIPT_V3_20260823.md` | 63,719 | `3D1C6DCE319766E9242DF031B3FDB9F035B356C68F7CBF06755BA414D6CA750D` |
| `manuscript_audit_v2_a1.json` | 14,637 | `344D7EA39A501EDF3FAA08BFF6761F04BFC61D968149404836243BC7D68707A6` |
| `core_figures_v4_a1/figure_manifest.json` | 7,948 | `9409788AFC96EBE21E7C3A0EF50E9A21FDF338A1B6FC15EE10435F999C541238` |
| `DIRECT_COMPETITOR_MATRIX_V1_20260823.csv` | 12,693 | `03511CA6427BA6742D328965F582ADD3AC7A6BF36C9621DD7D3E226FA99C12C7` |
| `WEEK20_Q1_SUBMISSION_READINESS_20260823.md` | 18,923 | `84E998C2C2BD8E1241952D67980E546F6EA8101EE223B0A092693F061E7FC04A` |
| `PAPER_RELEASE_POLICY_V2_20260823.json` | 21,905 | `7147F10FEBCF0E78A6B59B7FDE11CD34CA942540D14CD3FB0FB7BE9125468D17` |
| `paper_release_candidate_manifest.json` | 11,598 | `9AD5E75C308B4648454FB2DDA74EDB95089BE1C39399B4D3B7DBB635A717335B` |
| `paper_release_candidate_inventory.csv` | 45,690 | `3F31A1F8C325CF93ECE90085E1B9923D4384C6B0FC4B4DB9115AD3069E319415` |
| `source_level_precision_manifest.json` | 1,267 | `F047280A279B049D529DC14B7BB4272DDB80E43985F6BBCD3FFC780A180D6C6B` |
| `LIFETWIN_20_WEEK_BEGINNER_LEARNING_REPORT_20260823.md` | 98,777 | `3F56F775BE495D7EB6EDBB6D6593E11C59BA0A59BAF7749982E7F5C63D0C51A5` |
| `LifeTwin_20周科研项目结题与学习报告_V3_20260823.docx` | 72,954 | `7A193989C9C936D1753D8FFBAD2FD98A9C8F24DB1B5AD42F2AB6FBF98364E9C4` |

## 4. 验证结果

### 4.1 英文稿

```text
checks=16/16
all_passed=true
```

核对了开发计数、七类模型选择、H1 常数分数、H2 负结果、p50 并列、区间欠覆盖、700 单元
伪稳定、六图哈希、引文、摘要、Highlights、章节、边界措辞和图注。负对照会在删去 Fig. 1
图注后失败。

### 4.2 六图

- 6 图 × PNG/SVG/PDF + 8 份聚合 CSV + manifest = 27 文件；
- 六张 PNG 均按原始分辨率查看，无观察到叠压、截断或边框越界；
- 独立目录第二次生成：27 对 27，路径/哈希差异 0。

### 4.3 发布候选

- candidate members=171；content scanned=48；violations=0；
- locked membership checks=true；
- canonical 和第二构建的 inventory/manifest 2/2 哈希一致；
- content tree SHA-256=`17711B7540D1B02403451B1D76C577DDE69E2F88AC75E562E4D8B8674B43E527`；
- revision state=`uncommitted_workspace_hash_bound_only`；files published=false。

### 4.4 来源级设计敏感性

- 60 scenarios、20,000 replicates/scenario、seed=20260823；
- A1 Tk 后端失败；A2 SVG/PDF 元数据非确定；A3 固定元数据；
- A3 第二构建 6/6 文件哈希一致；
- individual battery rows read=false；Tongji input/truth/scored=false。

### 4.5 代码回归

```text
209 passed, 1 warning in 113.12s
```

warning 是 Gaussian Process 合成拟合中噪声核接近下界的 `ConvergenceWarning`，不是测试
失败。测试通过只证明代码与冻结契约一致，不证明模型准确。

### 4.6 Word V3

- .NET Release：0 compile errors，2 条 NuGet 漏洞索引网络 warning；
- OpenXML SDK：0 validation errors；
- docx-toolkit：`isValid=true`、0 errors、4 个已解释关系 warning；
- 结构：2 sections、189 headings、14 tables、1,495 paragraphs、1 header、1 footer；
- `merge-runs --dry-run` 为 1,791→1,791，随后工具自身临时文件清理异常已记录；
- 没有 Word GUI 逐页视觉 QA；打印/提交前仍需作者桌面抽检。

## 5. 当前论文结论

当前论文最准确的角色是：

> **泄漏受控的两来源探索性开发审计，报告选择性电池寿命预测在完整 family shift 下的
> 分数饱和、阈值退化、区间欠覆盖和并列驱动伪稳定。**

H1 为不可估计而非成功；H2 开发证据不支持；名义 90% 区间仅约 62.8%/52.6% 经验覆盖；
right-censored rows 仍未进入主 point-risk。当前不建议把稿件直接视为低风险 JES/Energy
and AI 投稿候选。

## 6. 来源级模拟能和不能说明什么

它能说明：若 family 间异质性不小，两个 holdout family 的 Student-t 区间会非常宽；
“至少 3 development + 2 holdout”只是一条工作流下限。

它不能说明：新方法有效、需要的 family 数已经最终算定、当前两来源结果可推广，或 Q1
P0 已关闭。真实样本量设计还需要在不看 holdout 结果的条件下估计来源间方差、冻结效应和
精度目标。

## 7. 最终 Go/No-Go

| 行动 | 判定 |
|---|---|
| 提交 V3 结题/学习报告给用户 | **Go** |
| 把阶段产物标记为第 20 周完成 | **Go** |
| 把 H1/H2 标记为成功 | **No-Go** |
| 把 171 文件/16 个审计门当模型精度证据 | **No-Go** |
| 在旧配置下打开 Tongji | **No-Go（科学决策）** |
| 现在称为已公开、已有 DOI | **No-Go** |
| 冻结新协议、扩来源、做删失感知主任务和公平强基线 | **Go** |

## 8. 期刊边界

Journal of Energy Storage 仍是更贴合储能测试、评价和管理叙事的首选；Energy and AI 对
AI 可靠性主题匹配，但官方当前索引页面列 ESCI。投稿当日仍需通过学校 JCR/WoS 和中科院
分区入口重新核验。期刊范围合适不等于当前科学证据已经达标。
