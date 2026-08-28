# Tongji 过程封存前缀包结果 V1

完成时间：2026-08-23 08:18:36（Asia/Shanghai）  
结论：**包已生成并通过机器校验；仅作为冻结的未来留出输入，训练、打开目标输入和评分
仍未授权。**

## 结果

| 项目 | p50 | p100 |
|---|---:|---:|
| 源物理电芯 | 130 | 130 |
| 前缀完整 | 118 | 117 |
| 纯前缀在险并进入包 | 100 | 78 |
| 未在险 | 18 | 39 |
| 输出行数 | 5,000 | 7,800 |
| 全成员到 EOF/CRC | 130/130 | 130/130 |

p100 的 78 个 opaque ID 全部属于 p50 队列，因此共同队列为 78，超过冻结的 25 例门。
这些计数完全由 `1..p` 前缀决定；没有用 L80、删失、随访或模型结果筛选。

机器校验为 `valid_pending_release_policy_gate`，issues 为空。包的 5 个文件为：

| 文件 | bytes | SHA-256 |
|---|---:|---|
| `feature_schema.json` | 1,508 | `b0bf507c397b2adff42fc329ada94cc1f816b3ea88aac994dc613692f7a0521c` |
| `hashes.sha256` | 342 | `43574072a92bbe235d06ff5d7497768ac5cff6359beee37381561ca4e26f8a57` |
| `package_manifest.json` | 2,879 | `0db51c07887a51497a914dfbfdcf553c216a8ecae089ee62f390adf04d7bb0bf` |
| `prefix_p050.csv` | 557,527 | `8a9ee2cd0bc6cc65a594f079ab2d4fcd01cdc44c63e0bfe323a9df160e92599a` |
| `prefix_p100.csv` | 880,236 | `c1937b18a7596b95e63d69d75ab9e8b2e9ac5c2494511fa36d370f4c610624c2` |

包目录：
[`confirmation_prefix_tongji_2022_process_sealed_v1_20260823`](confirmation_prefix_tongji_2022_process_sealed_v1_20260823)

## 封存边界

随机 32-byte HMAC key 和 130 项 raw-to-opaque 映射位于仓库外的 D 盘封存目录，三个文件
均已标记只读。映射不含任何结局；包内不含原始身份。登记哈希为：

- opaque map：
  `1c4d67e84903fbebe211368d630c8d8477e62d950c044e1b4d0958078940e8e0`
- key：
  `e25b8a07e8ce104216debbb9ac5b9ef7f11f6d89b8485e6895243006d4084c82`
- custody manifest：
  `b830d7821fa306e52c2b25e993e14a9377164e8018d1950f8d98d614394b0711`

这是同路径过程封存，不是人员独立或外部确认。目标前缀包目前不得被模型开发流程打开；
只有源数据训练、全部选择和预测配置冻结后，未来另行签发 prediction-input authorization
才可一次性使用。Tongji 个体真值仍不得释放。

## 失败留痕与验证

V0 因行顺序假设错误 fail closed，记录永久保留，V1 使用新 package ID。V1 没有更改 Q_ref、
阈值、资格计数门或来源角色，只把访问规则改为全成员控制列扫描、前缀容量数值投影。

- V1 audit SHA-256：
  `b342d0d1e852c2847dbad8e4b328b0fa9cc29dee913899236b83f182b0bbd8c5`
- V1 validation SHA-256：
  `3dc86a9aa94f8f8c429c40f8899737b46e8df27c290f1532614955692292d261`
- audit 规范内容 SHA-256：
  `5fb7b4bb394dad2ee3089335e5563ad51451b89f487365236f651df4515aff1c`

训练、正式 LODO、H1–H3 与 Tongji 评分均保持 No-Go。
