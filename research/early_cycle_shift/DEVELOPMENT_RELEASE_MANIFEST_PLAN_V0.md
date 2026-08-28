# MATR / ISU 开发数据发布计划 V0

冻结时间：2026-08-23。状态：**生成器与发布清单已冻结，真实发布未执行，训练仍为 No-Go**。

## 1. 本次完成的边界

本计划把第 5–6 周开发数据发布路径固定为两个相互独立的来源包：

- `MATR_SEVERSON_FASTCHARGE_2019`；
- `ISU_ILCC_2024`。

每个包必须同时包含 p=50 与 p=100 两次独立原始源读取的前缀表和标签表。前缀表不得含 L80、随访、删失、总寿命或任何未来字段；标签表与前缀表物理分离。右删失样本保留，`outcome_missing` 样本不发布。

机器计划：[`DEVELOPMENT_RELEASE_MANIFEST_PLAN_V0.json`](DEVELOPMENT_RELEASE_MANIFEST_PLAN_V0.json)

- 文件 SHA-256：`c9ef4f5e66c6a48285045ba23be77a05b41363116a423f8318b99f21232a8ed6`
- 内容 SHA-256：`d09898f51159ca22cd6b88120d24bbab8be02d3f5e74bc79a8def463e3468720`

## 2. 预先冻结的发布计数

| 来源 | 前缀 | 发布电芯 | 前缀行 | 观测 L80 | 右删失 |
|---|---:|---:|---:|---:|---:|
| MATR | 50 | 134 | 6,700 | 83 | 51 |
| MATR | 100 | 134 | 13,400 | 83 | 51 |
| ISU-ILCC | 50 | 249 | 12,450 | 203 | 46 |
| ISU-ILCC | 100 | 243 | 24,300 | 203 | 40 |

这些数字来自已冻结的资格汇总，只用于发布前的计数守恒检查，不能被发布生成器重新调阈值或改写。

## 3. 授权顺序

生成器必须依次完成：

1. 校验本计划内容、文件哈希和生成器代码束；
2. 校验独立存在且字段完全匹配的 `TRAIN_AUTHORIZATION.json`；
3. 只有前两步通过后，才可检查原始数据目录、读取资格汇总或打开原始 ZIP / JSON；
4. 两个前缀分别重读原始源，核对冻结计数后写入新目录；
5. 包验证器只证明字节和结构有效，不能自行授权训练或打开 Tongji 过程密封留出。

当前尚无 `TRAIN_AUTHORIZATION.json`，也尚无协议冻结记录。因此：

- `development_label_release_authorized = false`；
- `model_training_authorized = false`；
- `formal_lodo_authorized = false`；
- `holdout_input_open_authorized = false`；
- `holdout_truth_release_authorized = false`；
- `holdout_scoring_authorized = false`。

## 4. 当前验证

- 通用包契约、MATR 转换、ISU 流式转换与授权先行防线：10 项测试通过；
- 相关 Python 文件 Ruff 检查通过；
- 测试明确证明：授权缺失时，原始目录校验器、MATR 源收集器、ISU 压缩包校验器和源收集器均未被调用；
- 未释放任何真实逐电芯标签，未生成开发包，未训练、调参或评分；
- 按用户要求，队员互审和人工互审门已从该执行路径移除。

下一门是先冻结指标、seed、模型网格和协议冻结记录；只有这些都完成后，才有资格讨论是否签发独立的 `TRAIN_AUTHORIZATION.json`。
