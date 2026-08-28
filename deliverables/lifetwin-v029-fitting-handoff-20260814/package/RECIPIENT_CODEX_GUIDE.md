# LifeTwin V2.9 拟合开发交接说明（给接收方 Codex）

> 建议模型：`gpt-5.6-sol`；推理强度：`high`。
>
> 本包用于结果盲的开发复现、拟合组件核验和后续诊断，不是一个可重复执行的正式实验包。

## 1. 先读结论

- 项目：LifeTwin，面向储能 LFP 电芯的证据优先型 SOH 寿命预测研究原型。
- 精确源码提交：`dea1dfe6f7b809db9bfa16dd91d5f3c3672ef880`。
- 原分支：`codex/v029-formalization-20260814`。
- 协议：`synthetic_long_horizon_identifiability_v2_9`。
- 历史唯一正式 attempt：`v029-formal-20260814-a1`，已经消耗，永久禁止重跑、续跑或创建 `a2`。
- 历史正式终态：`terminal_pre_prediction / unclassified_terminal_not_success / UNKNOWN_PRE_PREDICTION_EXCEPTION`。
- 拟合、校准掩码和 model-state commitment 已完成；prediction commitment 未形成，score 为空。
- 因此不能声称 V2.9 已产生预测、评分、模型优势或真实电芯精度。

本交接包的安全用途是：

1. 建立完全相同的 Python 开发环境；
2. 运行拟合、契约和确定性测试；
3. 阅读并审查拟合调用链；
4. 在全新、确定性的微型合成 fixture 上诊断代码；
5. 为新的结果盲版本准备修复，但不创建正式协议或 attempt。

## 2. 包内文件

- `LifeTwin-v029-source-dea1dfe6.zip`：精确提交的 tracked 源码快照，不含 `.git`。
- `LifeTwin-v029-repository.bundle`：该提交可达的 Git 历史，可离线克隆。
- `RECIPIENT_CODEX_GUIDE.md`：本说明。
- `PACKAGE_INVENTORY.json`：包身份、文件大小和 SHA-256。
- `SHA256SUMS.txt`：传输后校验清单。

明确排除：

- 正式 `artifacts/` 运行目录；
- sealed truth、raw/第三方原始数据；
- operator evidence、stdout/stderr、heartbeat；
- 已拟合大型 CSV、模型状态、预测或评分输出；
- `.venv`、pytest 临时目录、缓存和本机路径；
- 密钥、令牌、提示词、聊天记录和 Codex 元数据。

这些排除项不是拟合源码依赖。正式历史证据不得通过私人交接包传播。

## 3. 推荐解包方式

路径尽量短，例如 `D:\LTH`，避免 Windows 长路径和临时目录权限问题。

### 方式 A：从 Git bundle 克隆（推荐）

```powershell
git clone .\LifeTwin-v029-repository.bundle D:\LTH
Set-Location D:\LTH
git checkout dea1dfe6f7b809db9bfa16dd91d5f3c3672ef880
git status --short
git rev-parse HEAD
```

预期：

- `git status --short` 没有输出；
- `git rev-parse HEAD` 等于 `dea1dfe6f7b809db9bfa16dd91d5f3c3672ef880`。

若需要核对公开远端，只添加远端并读取，不要推送：

```powershell
git remote add origin https://github.com/packl686-arch/LifeTwin-LFP-SOH.git
git fetch origin codex/v029-formalization-20260814
git rev-parse origin/codex/v029-formalization-20260814
```

### 方式 B：只解压源码快照

适合阅读和普通测试，但没有 Git 身份，冻结环境 attester 可能按设计拒绝。

## 4. 环境要求

- Windows x64；
- CPython `3.12.13` 64-bit；
- 依赖锁：`requirements/v029-formal.txt`；
- `PYTHONHASHSEED=0`；
- 六个数值线程变量全部为 `1`。

当前实现使用 NumPy、SciPy、pandas 和 scikit-learn 的 CPU 路径，没有 CUDA/PyTorch GPU 拟合实现。RTX 4060 不会自动加速；不要为了这次交接临时移植 GPU 后端，因为这会改变数值路径和冻结证据。

推荐使用 `uv`：

```powershell
Set-Location D:\LTH
uv venv --python 3.12.13 .venv
uv pip install --python .\.venv\Scripts\python.exe -r requirements\v029-formal.txt
```

没有 `uv` 时：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements\v029-formal.txt
```

锁定线程与本地临时目录：

```powershell
New-Item -ItemType Directory -Force .tmp | Out-Null
$env:TEMP = (Resolve-Path .tmp).Path
$env:TMP = $env:TEMP
$env:PYTHONHASHSEED = "0"
$env:OMP_NUM_THREADS = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:BLIS_NUM_THREADS = "1"
$env:VECLIB_MAXIMUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = "1"
```

## 5. 先运行的最小验证

不要一上来启动重型拟合。先确认解释器和依赖：

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import duckdb,numpy,pandas,scipy,sklearn,jsonschema; print('imports-ok')"
```

再运行 V2.9 身份、pair-registry 和终态契约：

```powershell
.\.venv\Scripts\python.exe -m pytest `
  tests\test_v029_formal_profile.py `
  tests\test_v019_pair_registry_row_contract.py `
  tests\test_v019_terminal_contract.py
```

拟合组件与原子提交回归：

```powershell
.\.venv\Scripts\python.exe -m pytest `
  tests\test_v016_training.py `
  tests\test_v019_fit_commitment_atomicity.py
```

质量检查：

```powershell
.\.venv\Scripts\ruff.exe check src scripts tests
.\.venv\Scripts\ruff.exe format --check src scripts tests
git diff --check
```

任何失败都应原样保留并报告；不要修改阈值、seed、分区、容差或成功条件来追求通过。

## 6. 哪些命令禁止执行

不要运行以下正式入口：

```text
scripts/run_calendar_long_horizon_v024.py --internal-stage generation ...
scripts/run_calendar_long_horizon_v024.py --internal-stage prediction ...
scripts/run_calendar_long_horizon_v024.py --attempt-id v029-formal-20260814-a1 ...
```

原因：`v029-formal-20260814-a1` 已经是唯一、不可重复的历史正式 attempt。换电脑、换目录或只运行其中一个阶段，也不产生新的合法正式实验。

同样禁止：

- 创建 `v029-...-a2`；
- 读取、索取或复制原机器的 sealed truth；
- 从原机器复制正式大型拟合输出继续预测；
- 把本包测试结果称为正式评分；
- 因测试结果修改冻结协议；
- 推送 main、创建 Release 或上传大型输出。

## 7. 接收方可以做什么

### 任务 A：环境与拟合组件核验

按第 4、5 节建立环境并运行定向测试。输出：

- Python 和依赖版本；
- 精确 commit；
- 测试选择、passed/failed/error；
- CPU、内存和耗时；
- 未修改 tracked 文件的证明。

### 任务 B：结果盲代码审查

重点追踪：

```text
calendar_long_horizon_v024_runner
  -> calendar_long_horizon_v019_runner
  -> fit_structure_library / fit_structure_library_parallel
  -> calibration/model-state
  -> prediction subprocess
```

只审查源码和全新微型 fixture，不读取任何历史正式数值输出。

### 任务 C：提出新版本候选修复

修复必须：

- 新分支、普通前向提交；
- 最小源码改动和对应回归测试；
- 不复制 lifecycle；
- 不放宽完整性门；
- 不创建新 protocol/seed/attempt；
- 审查通过后再由项目负责人决定是否进入新版本预注册。

## 8. 给接收方 Codex 的可直接复制提示词

```text
你正在接手 LifeTwin V2.9 的结果盲开发复现包。先完整阅读
RECIPIENT_CODEX_GUIDE.md，再执行任何命令。

基线提交必须是 dea1dfe6f7b809db9bfa16dd91d5f3c3672ef880。
历史唯一正式 attempt v029-formal-20260814-a1 已永久终止，禁止重跑、续跑、
创建 a2、读取 sealed/raw 或复制原正式输出。它没有 prediction commitment，score 为空，
不能声称成功、评分或模型优势。

你的当前任务只有：
1. 用 CPython 3.12.13 和 requirements/v029-formal.txt 建立隔离环境；
2. 把 PYTHONHASHSEED 和六个数值线程变量锁定为说明中的值；
3. 运行说明中的最小身份/契约/拟合组件测试；
4. 记录精确命令、版本、测试结果和资源，不修改科学规则；
5. 若测试失败，先只读定位并区分环境、工程和科学契约问题，不重型重跑；
6. 不调用正式 generator、prediction 或 full formal runner；
7. 不提交 operator 日志、工程过程叙述、本机路径或大型文件。

先返回：Git/环境核对、拟合调用链摘要、拟运行的最小测试清单。未经负责人确认，
不要开始新的协议、正式 attempt、重型拟合或 GitHub 发布。

模型建议：gpt-5.6-sol；推理强度 high。采用最小实现原则，优先复用现有代码和标准库。
```

## 9. 证据边界

LifeTwin 当前是公开 LFP 日历老化数据和合成压力测试上的研究原型。不得把开发测试描述成：

- 海辰产品验证；
- 储能电站在线验证；
- 单电芯 15–25 年真实寿命精度；
- 企业级准确率；
- 与 Model B 的同口径胜负结论。

正确表述：本包用于复现开发环境、核验拟合代码和结果盲诊断；历史 V2.9 没有形成预测评分。

## 10. 交接结果模板

```markdown
# 接收方核验结果

- Commit：
- Python：
- Requirements SHA-256：
- 操作系统：
- 测试选择：
- Passed / Failed / Error：
- 最大内存与耗时：
- Tracked diff：
- 已核验：
- 未核验：
- 风险：
- 唯一建议下一步：

边界确认：未运行正式 attempt；未读取 sealed/raw；未修改科学规则；未上传大型输出。
```
