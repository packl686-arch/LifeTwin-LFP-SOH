# 循环寿命候选数据权利询问模板

版本日期：2026-08-22  
状态：历史询问模板；队员发送/互审任务已取消，本轮不发送。许可不明的来源保持排除，
除非以后由用户另行明确授权对外联系。

## 1. BatteryArchive / SNL

收件入口：`info@batteryarchive.org`

Subject: Request for research-use terms and version mapping for the SNL battery cycling dataset

Dear Battery Archive team,

We are conducting a non-commercial academic study on early-cycle battery lifetime prediction under
cross-dataset shift. We would like to use the SNL commercial-cell cycling dataset associated with
Preger et al. (2020), DOI 10.1149/1945-7111/abae37.

Before accessing outcome data, could you please clarify:

1. the license or written terms governing research use of the downloaded CSV files;
2. whether derived features, aggregate metrics, and plots may be published with attribution;
3. the authoritative dataset version and physical-cell identifier field;
4. the mapping between the 30 LFP cells in the raw catalogue and processed subsets that contain
   fewer LFP cells;
5. whether there are known exclusions, interrupted tests, or right-censored cells that did not
   reach 80% SOH.

We will not redistribute raw files and will cite Battery Archive, the original paper, and any
required dataset citation. A written reply will be archived with our reproducibility records.

Sincerely,

[Names and university]

## 2. MATR experimental data platform

Subject: Clarification of data reuse terms for the MATR fast-charge battery datasets

Dear data platform / dataset maintainers,

We are preparing a non-commercial academic benchmark using the early cycles of the fast-charge
LFP/graphite datasets associated with Severson et al. (2019) and Attia et al. (2020).

Could you please confirm:

1. the license or terms for research analysis of the raw MAT/CSV/JSON files;
2. whether aggregate metrics, trained model parameters, derived features, and figures may be
   published with attribution;
3. whether raw or processed data redistribution is prohibited;
4. the authoritative mapping among the 124-cell Severson cohort, later Attia campaign cells, and
   the platform batch/cell identifiers;
5. the recommended persistent version identifier or manifest for reproducible reuse.

We will not treat representations or later batches as independent cells without an authoritative
crosswalk, and we will not redistribute raw data.

Sincerely,

[Names and university]

## 3. 回复归档字段

收到回复后至少登记：发送/回复绝对日期、发件/收件机构、原文文件、允许用途、禁止用途、
署名要求、再分发条款、派生结果发布条款、适用版本、附件字节数和 SHA-256。若回复含个人
信息，只保存在私有工作区，不加入公开仓库。
