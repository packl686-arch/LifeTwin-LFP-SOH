# LifeTwin 交付索引 V35｜S3 本地复现闭合（2026-08-28）

## 当前交付状态

本索引是 S3 的当前交付入口：本地归档候选已构建，清洁解压重放已成功；候选仍未对外发布、未推送仓库、未注册 DOI。任何发布机制动作等待用户明确确认。

## 机器绑定入口

- 当前状态事务：`reproducibility/S3_CURRENT_STATE_TRANSACTION_A74R2_20260828.json`
- 当前复现/归档指针：`reproducibility/S3_CURRENT_REPLAY_AND_RELEASE_POINTER_20260828.json`
- 当前候选 manifest：`reproducibility/S3_PUBLIC_RELEASE_CANDIDATE_MANIFEST_A74R2_R1_20260828.json`（SHA-256 `533bfb989c3cb197547d9a90e284239c347d5665684f0ab5067254c7b5702e8d`）
- 候选归档：`reproducibility/LIFETWIN_S3_PUBLIC_RELEASE_CANDIDATE_A74R2_20260828.zip`（SHA-256 `e6a21ce4cb61f5337d2f3034f12d9ad3d0fc96ab120f3bc31f070d2ebc3ccef2`；3,609,587 bytes；86 members）
- 清洁解压重放收据：`reproducibility/S3_CLEAN_EXTRACT_REPLAY_A1_20260828/replay_receipt.json`（SHA-256 `938fb921630e64c99ec2210adfccdddc9b3250e32f816cd90f8b36099633bcda`）

## 重放与测试边界

- G4：Windows 本地 clean-extract replay 通过；A74 精确重算、S2 claim/evidence 校验、失败谱系和数据/许可边界均通过。
- G5：S3 targeted preflight 6/6 通过；Ruff 通过并显式列出 33 个历史字节绑定文件例外。全量 pytest 结果为 2,803 passed / 65 failed / 7 skipped / 1 warning，失败现场保存在 `reproducibility/S3_FULL_PYTEST_A1_FAILED_20260828.json`，因此全量套件不是绿色；Linux replay 未运行。
- 两次测试前置失败均保留：`S3_PREFLIGHT_A1_FAILED_WINDOWS_PATH_20260828.json`、`S3_PREFLIGHT_A2_FAILED_ASSERTION_SCOPE_20260828.json`。它们没有进入正式重放，也没有被静默覆盖。

## 科学与授权边界

- S3 不产生新的模型、预测、评分、来源资格或留出结果；科学增量为 0。
- 当前可引用科学事实仍来自 A74 来源翻转归因和 A72R2/A64 既有过程封存内部留出时间线；不写成外部/盲法验证或物理 cycle-100 L80 证明。
- 归档候选不包含原始/保管归档或 Tongji 个体真值；数据访问与许可边界见 `reproducibility/S3_DATA_ACCESS_AND_LICENSE_A74R2_20260828.md`。

## 版本谱系

- `S3_PUBLIC_RELEASE_CANDIDATE_MANIFEST_A74R2_20260828.json` 是已被 R1 supersede 的初始 manifest；R1 绑定正式 replay 证据。
- V34 及更早交付索引保留为历史快照；本 V35 只负责 S3 当前本地交付边界，不改写冻结实验产物。
