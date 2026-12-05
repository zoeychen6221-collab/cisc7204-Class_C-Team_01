"""WP5: transfer on aligned constructs + sensitivity for the shaky fourth construct."""
import pickle
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.preprocessing import StandardScaler
import common

a = pd.read_csv(common.OUT / "features_A.csv", encoding="utf-8-sig")
a = a[a.Target.isin(["Dropout", "Graduate"])].copy()
b = pd.read_csv(common.OUT / "features_B.csv")

def z(x):
    x = np.asarray(x, float); return (x - np.nanmean(x)) / np.nanstd(x)

def frame_a(with_w=None):
    d = pd.DataFrame({
        "age": pd.cut(a["Age at enrollment"], [0, 35, 55, 200],
                     labels=["0-35", "35-55", "55+"], right=False).astype(str),
        "sex": np.where(a["Gender"] == 1, "M", "F"),
        "assess": z(a["Curricular units 1st sem (grade)"]),
        "y": a["adverse"].astype(int),
    })
    if with_w:
        d["wshare"] = (a["Curricular units 1st sem (approved)"] /
                       a["Curricular units 1st sem (enrolled)"].replace(0, np.nan)).clip(0, 1).fillna(0)
    return d

def frame_b(with_w=None):
    d = pd.DataFrame({
        "age": b["age_band"].astype(str).str.replace("55<=", "55+", regex=False),
        "sex": b["gender"].astype(str),
        "assess": z(b["assess_mean_29"]),
        "y": b["adverse"].astype(int),
    })
    if with_w:
        d["wshare"] = b[f"weight_share_{with_w}"].clip(0, 1)
    return d

def design(df):
    return pd.get_dummies(df.drop(columns=["y"]), drop_first=False).astype(float)

def fit(df):
    X = design(df); sc = StandardScaler().fit(X)
    return LogisticRegression(max_iter=3000, C=1.0).fit(sc.transform(X), df.y), sc

def recalibrate(p, target_rate):
    """Intercept-only prior shift so that mean predicted risk equals target prevalence."""
    lo, hi = -40, 40
    logit = np.log(np.clip(p, 1e-9, 1 - 1e-9) / np.clip(1 - p, 1e-9, 1))
    for _ in range(80):
        mid = (lo + hi) / 2
        q = 1 / (1 + np.exp(-(logit + mid)))
        if q.mean() < target_rate: lo = mid
        else: hi = mid
    shift = (lo + hi) / 2
    return 1 / (1 + np.exp(-(logit + shift))), shift

def evaluate(src, tgt, label, preds):
    lr, sc = fit(src)
    Xt = design(tgt).reindex(columns=design(src).columns, fill_value=0)
    p = lr.predict_proba(sc.transform(Xt))[:, 1]
    p_cal, shift = recalibrate(p, tgt.y.mean())
    out = {"train": label[0], "test": label[1], "n_test": len(tgt),
           "auc_raw": roc_auc_score(tgt.y, p), "auc_recal": roc_auc_score(tgt.y, p_cal),
           "brier_raw": brier_score_loss(tgt.y, p), "brier_recal": brier_score_loss(tgt.y, p_cal),
           "mean_p_raw": p.mean(), "mean_p_cal": p_cal.mean(), "test_rate": tgt.y.mean()}
    preds[label] = {"y": tgt.y.values, "p_raw": p, "p_cal": p_cal}
    return out

rows, preds = [], {}
for s_name, s, t_name, t in [("A", frame_a(), "B", frame_b()), ("B", frame_b(), "A", frame_a())]:
    rows.append(evaluate(s, t, (s_name, t_name), preds))

for name, df in [("A", frame_a()), ("B", frame_b())]:
    X = design(df); y = df.y.values; oof = np.zeros(len(df))
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=0).split(X, y):
        lr, sc = fit(df.iloc[tr])
        oof[te] = lr.predict_proba(sc.transform(design(df.iloc[te]).reindex(columns=X.columns, fill_value=0)))[:, 1]
    rows.append({"train": name, "test": name, "n_test": len(df), "auc_raw": roc_auc_score(y, oof),
                 "auc_recal": roc_auc_score(y, oof), "brier_raw": brier_score_loss(y, oof),
                 "brier_recal": brier_score_loss(y, oof), "mean_p_raw": oof.mean(),
                 "mean_p_cal": oof.mean(), "test_rate": y.mean()})

res = pd.DataFrame(rows)
res.to_csv(common.OUT / "transfer.csv", index=False)

# sensitivity: adding the fourth construct (assessment weight completed)
sens = []
for wb, tag in [("29", "B day-30 share"), ("89", "B day-90 share")]:
    A4, B4 = frame_a("sem"), frame_b(wb)
    for s_name, s, t_name, t, sub in [("A", A4, "B", B4, wb), ("B", B4, "A", A4, wb)]:
        lr, sc = fit(s)
        Xt = design(t).reindex(columns=design(s).columns, fill_value=0)
        p = lr.predict_proba(sc.transform(Xt))[:, 1]
        sens.append({"train": s_name, "test": t_name, "variant": tag,
                     "auc": roc_auc_score(t.y, p), "mean_p": p.mean()})
pd.DataFrame(sens).to_csv(common.OUT / "transfer_sensitivity.csv", index=False)
with open(common.OUT / "transfer_preds.pkl", "wb") as f: pickle.dump(preds, f)
print(res.round(3).to_string(index=False))
print(pd.DataFrame(sens).round(3).to_string(index=False))
