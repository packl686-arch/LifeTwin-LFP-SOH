# TRAIN_AUTHORIZATION V0 说明

`TRAIN_AUTHORIZATION.json` 是开发标签发布、正式 family-LODO 与模型训练共用的唯一机器开关。文件名、字段集合、计划哈希、生成器哈希和布尔值任一不匹配，发布生成器都必须在打开原始数据前失败关闭。

当前仓库**没有**已签发的 `TRAIN_AUTHORIZATION.json`。只有一个明确不可执行的阻断模板：[`TRAIN_AUTHORIZATION_BLOCKED_TEMPLATE_V0.json`](TRAIN_AUTHORIZATION_BLOCKED_TEMPLATE_V0.json)。模板的 `status` 为 `blocked`、授权来源列表为空、六个开关均为 `false`，不能改名后直接使用。

协议冻结记录现已存在并通过机器校验：
[`PROTOCOL_FREEZE_RECORD_V1_20260823.json`](PROTOCOL_FREEZE_RECORD_V1_20260823.json)，
文件 SHA-256 为
`aa96bd817a2419fe69908b60d712ccddb0e6e59f6a8948163e212012faac829f`。该记录只关闭
“协议尚未冻结”这一前置项，不自动授权真实发布、训练或任何 Tongji 访问。

## 签发前置条件

必须全部满足：

1. [`DEVELOPMENT_RELEASE_MANIFEST_PLAN_V0.json`](DEVELOPMENT_RELEASE_MANIFEST_PLAN_V0.json) 的文件 SHA-256 仍为 `c9ef4f5e66c6a48285045ba23be77a05b41363116a423f8318b99f21232a8ed6`；
2. 指标、seed、模型候选网格、family-LODO 细节、不确定性/拒绝规则和失败停止条件均已预注册；
3. `protocol_freeze_record_sha256` 必须精确等于上述冻结记录文件 SHA-256
   `aa96bd817a2419fe69908b60d712ccddb0e6e59f6a8948163e212012faac829f`；
4. MATR 与 ISU 的生成器代码束分别仍为 `a3314002b8522bca72cd74af14f92d9f3c236d705b7be39b4473a2cc7fb3caab` 和 `14791213639dc832727bd9d863e57a1ef6c3bcefb348c0a04c85066ec407d540`；
5. Tongji 的输入、真值和评分继续保持关闭，不能被开发训练授权顺带打开。

## 已授权文件的固定语义

真正签发时必须使用 `lifetwin.train_authorization.v0.1`，并同时满足：

- `status = authorized`；
- `development_label_release_authorized = true`；
- `model_training_authorized = true`；
- `formal_lodo_authorized = true`；
- `holdout_input_open_authorized = false`；
- `holdout_truth_release_authorized = false`；
- `holdout_scoring_authorized = false`；
- `authorization_content_sha256` 等于移除该字段后对象的规范 JSON SHA-256。

发布包验证通过只表示结构和字节有效，不能反向生成授权，也不能授权训练、Tongji 输入开启或真值评分。
