"""WP3: descriptive figures F1 and F2."""
import sys, json
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import common

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 10, "axes.labelsize": 9,
                     "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight"})
C_ADVERSE = "#8C1D18"; C_MID = "#C9A227"; C_OK = "#1F3B57"; GREY = "#8A8F98"
FIG = common.FIG

a = common.load_a(); c = common.load_c()

# ---- F1 outcome mix ----
fig, ax = plt.subplots(figsize=(6.6, 2.9))
rows = [("Dataset A (UCI 697, n=4,424)", [1421, 794, 2209], ["Dropout", "Enrolled", "Graduate"]),
        ("Dataset C (UCI 320, n=1,044)", [230, 814], ["Failed G3<10", "Passed G3>=10"])]
for i, (label, vals, names) in enumerate(rows):
    total = sum(vals); left = 0
    colors = [C_ADVERSE, C_MID, C_OK] if len(vals) == 3 else [C_ADVERSE, C_OK]
    for v, name, col in zip(vals, names, colors):
        share = v / total
        ax.barh(i, share, left=left, color=col, height=.5, edgecolor="white")
        txt = f"{name}\n{v:,} ({share:.1%})"
        ax.text(left + share/2, i, txt, ha="center", va="center",
                color="white", fontsize=8, linespacing=1.1)
        left += share
ax.set_yticks([0, 1]); ax.set_yticklabels([r[0] for r in rows], fontsize=8)
ax.set_xlim(0, 1); ax.set_xlabel("Share of records")
ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
ax.set_title("F1  Outcome mix: adverse outcomes are a minority in both cohorts")
fig.savefig(FIG / "F1_outcome_mix.png"); plt.close(fig)

# ---- F2 credit accumulation ----
m = a[a["Target"].isin(["Dropout", "Enrolled", "Graduate"])]
fig, ax = plt.subplots(figsize=(6.6, 3.0))
order = ["Dropout", "Enrolled", "Graduate"]
colors = {"Dropout": C_ADVERSE, "Enrolled": C_MID, "Graduate": C_OK}
data = [m.loc[m.Target == g, "Curricular units 1st sem (approved)"].values for g in order]
bp = ax.boxplot(data, patch_artist=True, widths=.45, showfliers=False,
                medianprops={"color": "white", "linewidth": 1.2})
for patch, g in zip(bp["boxes"], order):
    patch.set_facecolor(colors[g]); patch.set_edgecolor(colors[g])
for i, g in enumerate(order, start=1):
    med = np.median(m.loc[m.Target == g, "Curricular units 1st sem (approved)"])
    ax.text(i, med, f" {med:.0f}", va="center", ha="left", fontsize=8, color="white", fontweight="bold")
ax.set_xticks(range(1, 4)); ax.set_xticklabels([f"{g}\n(n={len(d):,})" for g, d in zip(order, data)], fontsize=8)
ax.set_ylabel("Semester-1 units approved"); ax.set_title("F2  Credit accumulation: the gap is visible before semester 2")
fig.savefig(FIG / "F2_credit_accumulation.png"); plt.close(fig)

stats = {
  "A_outcome": a["Target"].value_counts().to_dict(),
  "A_sem1_approved_by_outcome": m.groupby("Target")["Curricular units 1st sem (approved)"].median().to_dict(),
  "C_subject_fail_rate": c.groupby("subject").adverse.mean().round(3).to_dict(),
}
(common.OUT / "wp3_stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False))
print(json.dumps(stats, ensure_ascii=False, indent=2))
