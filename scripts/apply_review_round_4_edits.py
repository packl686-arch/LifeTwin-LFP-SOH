"""Round-4 revision: regenerate supplement Table S2a from the frozen A74 payload
and apply reproducibility-auditor text fixes.

- Rebuilds the S2a margin table cells from attribution_ablation.json (the
  earlier print carried pre-A74 values in 6 of 8 margins' log-loss/Brier).
- Adds provenance + rounding note, post-truth revision-chain disclosure,
  Tongji freeze-timestamp fix, reviewer interim access, minor consistency.
"""

import json
from pathlib import Path

DIR = Path(__file__).resolve().parents[1] / "research/early_cycle_shift/manuscript"
ROOT = Path(__file__).resolve().parents[1]
sub_path = DIR / "LIFETWIN_JES_SUBMISSION_A74R10_20260829.md"
sup_path = DIR / "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R9_20260829.md"

# ---------- 1. Regenerate Table S2a from frozen payload ----------
data = json.loads(
    (ROOT / "research/early_cycle_shift/q1_v2_outputs/a74_attribution_ablation_a1/"
     "attribution_ablation.json").read_text(encoding="utf-8")
)
rows = sorted(
    (r for r in data["margin_sensitivity_records"] if r["dataset"] == "RWTH_holdout"),
    key=lambda r: r["margin"],
)
assert len(rows) == 8, f"expected 8 RWTH margin rows, got {len(rows)}"

header = (
    "| Margin | Issued, order-identifiable | Coverage | Primary accuracy | Direct accuracy "
    "| Primary AUC | Direct AUC | Primary log loss | Direct log loss | Primary Brier | Direct Brier |\n"
    "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n"
)
lines = [header]
for r in rows:
    p, d = r["models"]["primary"], r["models"]["direct_pos5"]
    lines.append(
        f"| {r['margin']:.2f} | {r['accepted_pair_count']} | {r['coverage_of_identifiable_pairs']:.4f} "
        f"| {p['accuracy']:.4f} | {d['accuracy']:.4f} | {p['auc']:.4f} | {d['auc']:.4f} "
        f"| {p['log_loss']:.4f} | {d['log_loss']:.4f} | {p['brier_score']:.4f} | {d['brier_score']:.4f} |\n"
    )
new_table = "".join(lines)

sup = sup_path.read_bytes().decode("utf-8")
start = sup.find("### Table S2a. All eight RWTH margins\n\n")
assert start != -1, "S2a heading not found"
table_start = start + len("### Table S2a. All eight RWTH margins\n\n")
end = sup.find("\n\n", table_start)
old_table = sup[table_start:end] + "\n"

old_rows = [ln for ln in old_table.splitlines() if ln.startswith("| ") and "---" not in ln]
new_rows = [ln.strip() for ln in new_table.splitlines() if ln.strip()]
report = []
for old_row, new_row in zip(old_rows, new_rows):
    if old_row != new_row:
        report.append(f"  OLD {old_row}\n  NEW {new_row}")
print("changed rows:", len(report))
for line in report:
    print(line)

provenance_note = (
    "\n\n**Provenance note.** This table was regenerated in revision directly from the frozen A74 payload "
    "(run `A74_ATTRIBUTION_ABLATION_A1_20260828`); an earlier print of the log-loss and Brier columns carried "
    "pre-A74 values and has been corrected here. Accuracy and AUC cells were already consistent with the "
    "payload. Values are rounded to four decimals. The probability-metric comparison is scale-conditioned in "
    "both directions, as stated in the main text (Section 3.3).\n"
)
provenance_marker = "Regenerated in revision directly from the frozen A74 payload"
if provenance_marker not in sup:
    sup = sup[:table_start] + new_table + provenance_note + sup[end:]
else:
    sup = sup[:table_start] + new_table + sup[end:]
    note_start = sup.find(provenance_note_marker := provenance_marker)
    # keep the existing note where it is; nothing more to do
print("S2a regeneration applied (idempotent)")

EDITS_SUP = [
    # M3 post-truth revision-chain disclosure (append to S1.2 paragraph)
    ("The paper does not remove them; it excludes them from performance evidence because no relevant formal score was produced.",
     "The paper does not remove them; it excludes them from performance evidence because no relevant formal score was produced. Post-scoring bookkeeping revisions are also retained and disclosed: after permitted truth access began at 02:53:17Z and the score completed, the A72R2 result record passed through pointer/hash state-transaction revisions (03:44--04:20 UTC on 2026-08-28) and one route-correction reconciliation. These transactions record current-state file hashes and locations only; the scored pair rows, metrics, and gate inputs were not modified, and the read-only semantic validator reproduces the main-text Table 3 metrics exactly from the sealed payload (`A72R2_RWTH_HOLDOUT_SCORE_SEMANTIC_VALIDATION_20260828.json`)."),
    # Q7 A73 estimate-field annotation
    ("bootstrap medians",
     "bootstrap medians (the archived JSON's estimate fields hold bootstrap medians; the original-sample values appear in main-text Table 3)"),
]
text = sup
for idx, (old, new) in enumerate(EDITS_SUP):
    marker = "the archived JSON's estimate fields hold bootstrap medians" if "bootstrap medians" in old else old
    if marker in text:
        print(f"SUP edit#{idx}: already applied, skipping")
        continue
    n = text.count(old)
    if n != 1:
        raise SystemExit(f"FAIL SUP edit#{idx}: count={n} anchor={old[:60]!r}")
    text = text.replace(old, new)
sup_path.write_bytes(text.encode("utf-8"))
print("supplement: S2a regenerated + 2 edits applied")

# ---------- 2. Submission text edits ----------
sub = sub_path.read_bytes().decode("utf-8")
EDITS_SUB = [
    # M4 Tongji unverifiable clock replaced by artifact-backed ordering
    ("The model was frozen at `2026-08-27T20:24:58+08:00`, predictions were committed at `2026-08-27T12:31:50.809691Z`, and permitted truth scoring began at `2026-08-27T12:50:37.456509Z`.",
     "The model seal was attested before any Tongji access by the A63 fit-before-access receipt (locked-model digest with `tongji_prefix_accessed=false` and `tongji_truth_accessed=false`), predictions were committed at `2026-08-27T12:31:50.809691Z`, and permitted truth scoring began at `2026-08-27T12:50:37.456509Z`; all three chronology stamps are UTC."),
    # M2 reviewer interim access
    ("interim access is available to the editors on reasonable request.",
     "interim access is available to the editors and reviewers on reasonable request."),
    # m5 provenance wording
    ("neither history affects the current results.",
     "these provenance attributions describe the sources and do not affect the current results."),
    # m1 Table S4 -> Section S4
    ("the deterministic separability rules of Supplementary Table S4",
     "the deterministic separability rules of Supplementary Section S4"),
    # m2 glossary over-promise
    ("and the glossary in Supplementary Section S11.1 defines issued, accepted, and identifiable.",
     "; terminology is defined at first use and summarized in the S11.1 glossary."),
]
for idx, (old, new) in enumerate(EDITS_SUB):
    n = sub.count(old)
    if n != 1:
        raise SystemExit(f"FAIL SUB edit#{idx}: count={n} anchor={old[:60]!r}")
    sub = sub.replace(old, new)
sub_path.write_bytes(sub.encode("utf-8"))
print("submission: 5 edits applied")

# ---------- 3. Align supplement revision to R10 (copy; R9 kept as history) ----------
sup10_path = DIR / "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R10_20260830.md"
sup10 = sup_path.read_bytes().decode("utf-8")
sup10 = sup10.replace(
    "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R9_20260829.md",
    "LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R10_20260830.md",
)
sup10_path.write_bytes(sup10.encode("utf-8"))
sub = sub_path.read_bytes().decode("utf-8")
sub = sub.replace(
    "The accompanying file `LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R9_20260829.md` contains",
    "The accompanying file `LIFETWIN_JES_SUPPLEMENT_SUBMISSION_A74R10_20260830.md` contains",
)
sub_path.write_bytes(sub.encode("utf-8"))
print("supplement R10 copy created and submission reference updated")
