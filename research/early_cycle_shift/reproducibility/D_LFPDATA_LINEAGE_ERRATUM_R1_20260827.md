# D:\\LFPData lineage erratum R1 (2026-08-27)

这是一份追加式血缘勘误，不覆盖 `D_LFPDATA_NUMERIC_ACCESS_ROADMAP_V1_20260827`、A53R2
或任何历史训练产物。

## 更正

此前路线图把 D 盘根目录的五个 MATLAB 文件暂列为“未评价根目录/候选”。A53R2 仍然只做了
`whos -file` 头信息读取，没有打开 payload 数值或标签；但结合既有本地 FastCharge/MATR
manifest 与公开复现代码中对同名 `data.matr.io/1/` 文件的加载，可以确定其应先按
`MATR_A123_FASTCHARGE` 的同一家族表示处理，而不是新建独立 family：

| 文件 | SHA-256（A53R2 头审计） | 当前角色 |
|---|---|---|
| `2018-02-20_batchdata_updated_struct_errorcorrect.mat` | `3487db505ad08b6c805f41dd0560e73b54077c76aca04f706f06e2356ccf7845` | MATR 同家族表示，不新增 family |
| `2018-04-03_varcharge_batchdata_updated_struct_errorcorrect.mat` | `348626d881c273847405f6cf87de4f3a998f181322d8aae2b62c3c38f0d76995` | MATR 同家族表示，不新增 family |
| `initialdata_all.mat` | `6749aee75bee6f6efc0218ecf7dfa58515350ded91e4dd7f6d2c447049c6680d` | MATR 同家族表示，不新增 family |
| `finaldata_4.mat` | `a84a4fc6203e9b9ad5ef626aef334fe66576e06aeac7a825b23b314c8373bf41` | MATR 同家族表示，不新增 family |
| `finaldata_6and8.mat` | `bf69dc8c4301b9380f0889db5e0773a196b3f3aa5cf4fb689aece1810c3b4574` | MATR 同家族表示，不新增 family |

公开的 [MIT–Stanford reproduction code](https://github.com/rdbraatz/data-driven-prediction-of-battery-cycle-life-before-capacity-degradation/blob/master/Figure4_mac.m)
加载了上述同名文件并指向 `data.matr.io/1/`；这只作为公开血缘线索，不等于数值资格、官方完整性
或新的独立观测证据。

因此：`source_family_increment=0`、`comparable_family_increment=0`、`model_ready_increment=0`，
且当前 V2 仍没有新增训练。历史 V1 的 FastCharge/MATR 已随授权 release 进入过 MATR+ISU
complete-case 训练/LODO，但这些根目录文件没有因此成为新的当前 V2 输入。下一次数值访问仍须
另立协议、绑定输入/代码/环境哈希，并在读取任一值前写 `RUN_STARTED`。

