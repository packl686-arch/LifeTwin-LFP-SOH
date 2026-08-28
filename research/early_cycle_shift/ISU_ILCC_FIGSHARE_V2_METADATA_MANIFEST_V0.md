# ISU-ILCC Figshare v2 元数据快照 V0

冻结时间：2026-08-23（中国标准时间）  
当前角色：多化学开发候选；与 UConn 共同 family 留出；不授权训练或确认。

## 官方 API 事实

- article `22582234`，版本 `2`，DOI `10.25380/iastate.22582234.v2`；
- 状态 public、下载未禁用、许可 CC BY 4.0；
- 7 个文件合计 11,186,085,527 bytes，逐文件 size 与 MD5 已由官方 API 返回，文件大小
  求和与 article size 完全一致；
- API 原始响应保存在项目外
  `D:/LFPData/ISU_ILCC_Figshare_v2_metadata/article_22582234_v2_api.json`，7,659 bytes，
  SHA-256 `ed4738a051c51a26a2eafa3198af760d0b21fecb5fb7ecc195e184bd4f022a65`；
- 官方描述写 251 个 NMC/石墨软包电芯、当前发布 238、另有 12 个尚未完成；
  `238+12 != 251`，因此计数算术仍未关闭，不能自行猜测第 251 个电芯的状态。

## 文件角色与禁读边界

允许下一步下载并哈希 `README_V2.0.pdf`、`process_data.py` 和 `Valid_cells.csv`；官方代码
只读、绝不执行，`Valid_cells.csv` 先做 header/schema 再进行 identity-only 解析。

以下内容当前保持关闭：

- `capacity_fade.zip`：可能直接含容量衰减结局；
- `Q_interpolated.zip`：插值派生物，禁止用于本项目“观察 L80”；
- `RPT_json.zip` 与 `Cycling_json.zip`：合计约 11.14 GB，须先关闭文档、身份、磁盘与
  source-specific 规则门，再决定是否下载；
- 任意逐电芯容量、L80、寿命或删失结局。

本来源是 NMC，不是第二个 LFP campaign；且作者/机构血缘与 UConn/ISU/ILCC 路径重合，
继续使用 `source_family_id=UCONN_ISU_ILCC_AGING`，不能与 UConn 分别计作两个独立折。
