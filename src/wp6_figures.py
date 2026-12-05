"""WP6 part 1: figures F3-F8 from stored OOF predictions and transfer results."""
import pickle
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from sklearn.metrics import roc_curve, precision_recall_curve, roc_auc_score
import common

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 9.5, "axes.labelsize": 9,
                     "figure.dpi": 300, "savefig.dpi": 300, "savefig.bbox": "tight"})
RED, NAVY, GOLD, GREY = "#8C1D18", "#1F3B57", "#C9A227", "#8A8F98"
FIG = common.FIG

# ---------- F3 engagement trajectory (Dataset B) ----------
info = pd.read_csv(common.OULAD / "studentInfo.csv")
vle = pd.read_csv(common.OULAD / "studentVle.csv",
                  usecols=["code_module", "code_presentation", "id_student", "date", "sum_click"])
vle = vle[(vle.date >= 0) & (vle.date <= 97)].merge(
    info[["code_module", "code_presentation", "id_student", "final_result"]],
    on=["code_module", "code_presentation", "id_student"], how="left")
vle["week"] = (vle.date // 7).clip(upper=13)
vle["adverse"] = vle.final_result.isin(["Withdrawn", "Fail"])
g = vle.groupby(["week", "adverse"]).sum_click.sum().unstack()
fig, ax = plt.subplots(figsize=(6.6, 3.1))
for flag, label, col in [(False, "Pass / Distinction", NAVY), (True, "Withdraw / Fail", RED)]:
    s = vle[vle.adverse == flag].groupby("week").sum_click.median()
    q1 = vle[vle.adverse == flag].groupby("week").sum_click.quantile(.25)
    q3 = vle[vle.adverse == flag].groupby("week").sum_click.quantile(.75)
    ax.plot(s.index, s.values, color=col, lw=1.8, label=label)
    ax.fill_between(s.index, q1.values, q3.values, color=col, alpha=.15, lw=0)
ax.axvline(30/7, color=GREY, ls="--", lw=.8); ax.text(30/7+0.1, ax.get_ylim()[1]*.92, "day 30", fontsize=7, color=GREY)
ax.axvline(90/7, color=GREY, ls="--", lw=.8); ax.text(90/7+0.1, ax.get_ylim()[1]*.92, "day 90", fontsize=7, color=GREY)
ax.set_xlabel("Week since module start"); ax.set_ylabel("Median weekly clicks per student-record")
ax.set_title("F3  Engagement separates late, not early: click volume by outcome (Dataset B)")
ax.legend(frameon=False, fontsize=8)
fig.savefig(FIG / "F3_engagement.png"); plt.close(fig)

# ---------- load OOF ----------
oof = {}
for d in ["A", "B"]:
    with open(common.OUT / f"oof_{d}.pkl", "rb") as f:
        oof[d] = pickle.load(f)

def get(d, h, m, seed=0):
    return oof[d][(h, m)][seed]

# ---------- F4 discrimination ----------
fig, axes = plt.subplots(2, 2, figsize=(7.0, 6.0))
for j, d in enumerate(["A", "B"]):
    for i, metric in enumerate(["roc", "pr"]):
        ax = axes[i, j]; base = get(d, "end", "baseline")
        for m, col, lab in [("logistic", GOLD, "Logistic"), ("rf", NAVY, "Random forest"), ("histgb", RED, "HistGB")]:
            df = get(d, "end", m); y, p = df.y.values, df.p.values
            if metric == "roc":
                fpr, tpr, _ = roc_curve(y, p); ax.plot(fpr, tpr, color=col, lw=1.6,
                    label=f"{lab} (AUC {roc_auc_score(y,p):.3f})")
            else:
                pr, rc, _ = precision_recall_curve(y, p); ax.plot(rc, pr, color=col, lw=1.6, label=lab)
        if metric == "roc":
            ax.plot([0, 1], [0, 1], color=GREY, lw=.8, ls="--")
            ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate")
            ax.set_title(f"{'ABC'[j]}  ROC (end-of-term horizon)")
        else:
            ax.axhline(base.y.mean(), color=GREY, ls="--", lw=.8)
            ax.set_xlabel("Recall"); ax.set_ylabel("Precision")
            ax.set_title(f"{'ABC'[j]}  PR (end-of-term horizon)")
        ax.legend(frameon=False, fontsize=7.5, loc="lower left" if metric=="roc" else "upper right")
fig.suptitle("F4  Discrimination: models beat the base rate, trees only marginally", fontsize=10)
fig.tight_layout()
fig.savefig(FIG / "F4_discrimination.png"); plt.close(fig)

# ---------- F5 calibration ----------
fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.2))
for j, d in enumerate(["A", "B"]):
    ax = axes[j]
    for h, col, lab in [("early", GOLD, "Early (day 30 / sem-1 record)"), ("end", RED, "End of term 1")]:
        df = get(d, h, "histgb"); p, y = df.p.values, df.y.values
        bins = np.quantile(p, np.linspace(0, 1, 11)); idx = np.clip(np.digitize(p, bins[1:-1]), 0, 9)
        xs, ys = [], []
        for b in range(10):
            mask = idx == b
            if mask.sum() > 30: xs.append(p[mask].mean()); ys.append(y[mask].mean())
        ax.plot([0, 1], [0, 1], color=GREY, ls="--", lw=.8)
        ax.plot(xs, ys, "o-", color=col, ms=3.5, lw=1.4, label=f"{lab}  (Brier {np.mean((p-y)**2):.3f})")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.set_xlabel("Predicted risk"); ax.set_ylabel("Observed adverse rate")
    ax.set_title(f"{'ABC'[j]}  Reliability (HistGB, 10 equal-count bins)")
    ax.legend(frameon=False, fontsize=7)
fig.suptitle("F5  Calibration: ranking is good, probabilities need recalibration", fontsize=10)
fig.tight_layout()
fig.savefig(FIG / "F5_calibration.png"); plt.close(fig)

# ---------- F6 transfer matrix ----------
tr = pd.read_csv(common.OUT / "transfer.csv")
mat = np.full((2, 2), np.nan)
for _, r in tr.iterrows():
    if r.train != r.test: mat["AB".index(r.train), "AB".index(r.test)] = r.auc_raw
for _, r in tr.iterrows():
    if r.train == r.test: mat["AB".index(r.train), "AB".index(r.test)] = r.auc_raw
fig, ax = plt.subplots(figsize=(4.4, 3.6))
cmap = LinearSegmentedColormap.from_list("risk", ["#F3E7E4", RED])
im = ax.imshow(mat, vmin=.4, vmax=.9, cmap=cmap)
for i in range(2):
    for j in range(2):
        ax.text(j, i, f"{mat[i,j]:.3f}", ha="center", va="center",
                color="white" if mat[i, j] > .75 else "#222", fontsize=11, fontweight="bold")
ax.set_xticks([0, 1], ["Dataset A\n(Portugal)", "Dataset B\n(UK)"])
ax.set_yticks([0, 1], ["Trained on A", "Trained on B"])
ax.set_title("F6  AUC when a cohort's model is applied to the other\n(three aligned constructs)")
fig.colorbar(im, ax=ax, shrink=.8, label="AUC")
fig.tight_layout(); fig.savefig(FIG / "F6_transfer.png"); plt.close(fig)

# ---------- F7 alert budget ----------
fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.0), sharey=True)
for j, d in enumerate(["A", "B"]):
    df = get(d, "end", "histgb"); y, p = df.y.values, df.p.values
    shares = [.05, .10, .20]
    rec, prec = [], []
    for s in shares:
        k = int(round(s * len(p))); idx = np.argsort(-p)[:k]
        rec.append(y[idx].sum() / y.sum()); prec.append(y[idx].sum() / k)
    x = np.arange(3); ax = axes[j]
    ax.bar(x - .18, rec, width=.34, color=RED, label="Recall")
    ax.bar(x + .18, prec, width=.34, color=NAVY, label="Precision")
    for xi, r, pv in zip(x, rec, prec):
        ax.text(xi - .18, r + .02, f"{r:.2f}", ha="center", fontsize=7)
        ax.text(xi + .18, pv + .02, f"{pv:.2f}", ha="center", fontsize=7)
    ax.set_xticks(x, ["5%", "10%", "20%"]); ax.set_xlabel("Students flagged")
    ax.set_title(f"{'ABC'[j]}  Alert budget (HistGB, end of term 1)")
    ax.legend(frameon=False, fontsize=7.5)
axes[0].set_ylabel("Share")
fig.suptitle("F7  Utility: a 10% list captures a large share of adverse cases", fontsize=10)
fig.tight_layout(); fig.savefig(FIG / "F7_alert_budget.png"); plt.close(fig)

# ---------- F8 subgroup gaps ----------
rows = []
for d, groups in [("A", [("gender", ["F", "M"], lambda x: np.where(x.Gender == 1, "M", "F")),
                          ("age band", ["0-35", "35+"], lambda x: np.where(x["Age at enrollment"] < 35, "0-35", "35+")),
                          ("fee status", ["up to date", "not up to date"], lambda x: x["Tuition fees up to date"].map({1: "up to date", 0: "not up to date"}))]),
                    ("B", [("gender", ["F", "M"], lambda x: x.gender),
                           ("age band", ["0-35", "35+"], lambda x: np.where(x.age_band == "0-35", "0-35", "35+")),
                           ("disability", ["no", "yes"], lambda x: x.disability)])]:
    df = get(d, "end", "histgb").copy()
    base = pd.read_csv(common.OUT / ("features_A.csv" if d == "A" else "features_B.csv"),
                       encoding="utf-8-sig" if d == "A" else None).reset_index(drop=True)
    base = base.iloc[df.row_id.values].reset_index(drop=True) if df.row_id.max() < len(base) else base
    for gname, order, fn in groups:
        vals = pd.Series(fn(base), index=df.index)
        for gval in order:
            mask = (vals == gval).values
            if mask.sum() < 50 or len(np.unique(df.y[mask])) < 2: continue
            k = int(round(.10 * mask.sum()))
            idx = np.argsort(-df.p[mask].values)[:k]
            rows.append({"dataset": d, "group": gname, "value": gval, "n": int(mask.sum()),
                         "auc": roc_auc_score(df.y[mask], df.p[mask]),
                         "recall10": df.y[mask].values[idx].sum() / max(1, df.y[mask].sum())})
sub = pd.DataFrame(rows); sub.to_csv(common.OUT / "subgroups.csv", index=False)
print(sub.round(3).to_string(index=False))

fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.4), sharex=True)
for j, d in enumerate(["A", "B"]):
    s = sub[sub.dataset == d].copy()
    s["label"] = s.group + ": " + s.value
    s = s.sort_values("auc")
    ax = axes[j]; ypos = np.arange(len(s))
    ax.hlines(ypos, 0.5, s.auc, color="#D9D9D9", lw=1)
    ax.plot(s.auc, ypos, "o", color=RED, ms=6)
    ax.axvline(.5, color=GREY, ls="--", lw=.8)
    ax.set_yticks(ypos, [f"{l} (n={n:,})" for l, n in zip(s.label, s.n)], fontsize=7.5)
    ax.set_xlim(.4, 1.0); ax.set_xlabel("AUC within subgroup")
    ax.set_title(f"{'ABC'[j]}  Subgroup discrimination (HistGB, end of term)")
fig.suptitle("F8  Who the model serves unevenly: subgroup AUC", fontsize=10)
fig.tight_layout(); fig.savefig(FIG / "F8_subgroups.png"); plt.close(fig)
print("figures done")
