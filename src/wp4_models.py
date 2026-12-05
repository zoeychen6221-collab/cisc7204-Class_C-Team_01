"""WP4: baseline + three model families, three horizons, grouped repeated CV."""
import sys, json, time, pickle
import numpy as np, pandas as pd
from sklearn.model_selection import StratifiedKFold, StratifiedGroupKFold
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
import common

DATASET = sys.argv[1] if len(sys.argv) > 1 else "A"

if DATASET == "A":
    df = pd.read_csv(common.OUT / "features_A.csv", encoding="utf-8-sig")
    df["row_id"] = np.arange(len(df))
    y = df["adverse"].values
    groups = None
    feats = {
        "entry": common.ENTRY_A,
        "early": common.ENTRY_A + common.EARLY_A,
        "end":   common.ENTRY_A + common.END_A,
    }
    cat_guess_max = 30
else:
    df = pd.read_csv(common.OUT / "features_B.csv")
    df["row_id"] = np.arange(len(df))
    y = df["adverse"].values
    groups = df["id_student"].values
    base = ["gender", "region", "highest_education", "imd_band", "age_band",
            "disability", "num_of_prev_attempts", "studied_credits",
            "date_registration", "code_module", "code_presentation"]
    early = base + ["clicks_29", "sites_29", "active_days_29", "assess_mean_29", "weight_share_29", "n_assess_29"]
    end = base + ["clicks_89", "sites_89", "active_days_89", "assess_mean_89", "weight_share_89", "n_assess_89"]
    feats = {"entry": base, "early": early, "end": end}
    cat_guess_max = 40

def splitter(seed):
    if groups is None:
        return StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    return StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)

def make_model(kind):
    if kind == "baseline":
        return DummyClassifier(strategy="prior")
    if kind == "logistic":
        return LogisticRegression(max_iter=2000, C=1.0, class_weight="balanced")
    if kind == "rf":
        return RandomForestClassifier(n_estimators=200, min_samples_leaf=5,
                                      max_features="sqrt", class_weight="balanced_subsample",
                                      n_jobs=-1, random_state=0)
    if kind == "histgb":
        return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.06,
                                              max_leaf_nodes=31, l2_regularization=1.0,
                                              random_state=0)
    raise ValueError(kind)

def preprocessor(X):
    num = [c for c in X.columns if pd.api.types.is_numeric_dtype(X[c])]
    cat = [c for c in X.columns if c not in num]
    return ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num),
        ("cat", Pipeline([("imp", SimpleImputer(strategy="constant", fill_value="missing")),
                          ("oh", OneHotEncoder(handle_unknown="ignore", min_frequency=10, sparse_output=False))]), cat),
    ], remainder="drop")

def alert_metrics(y_true, p, share):
    k = max(1, int(round(share * len(p))))
    idx = np.argsort(-p)[:k]
    tp = int(y_true[idx].sum())
    rec = tp / max(1, int(y_true.sum()))
    prec = tp / k
    return {"alert_share": share, "recall": rec, "precision": prec, "n_flag": k}

MODELS = ["baseline", "logistic", "rf", "histgb"]
metrics, oof_store = [], {}
t0 = time.time()
for h, cols in feats.items():
    X = df[cols].copy()
    for kind in MODELS:
        for seed in (0, 1):
            oof = np.zeros(len(df)); fold_id = np.zeros(len(df), dtype=int)
            for f, (tr, te) in enumerate(splitter(seed).split(X, y, groups=groups)):
                pipe = Pipeline([("prep", preprocessor(X)), ("clf", make_model(kind))])
                pipe.fit(X.iloc[tr], y[tr])
                oof[te] = pipe.predict_proba(X.iloc[te])[:, 1]
                fold_id[te] = f
            m = {
                "dataset": DATASET, "horizon": h, "model": kind, "seed": seed,
                "n": int(len(y)), "adverse_rate": float(y.mean()),
                "auc": float(roc_auc_score(y, oof)),
                "ap": float(average_precision_score(y, oof)),
                "brier": float(brier_score_loss(y, oof)),
            }
            metrics.append(m)
            key = (h, kind)
            oof_store.setdefault(key, []).append(pd.DataFrame({"row_id": df.row_id, "y": y, "p": oof, "fold": fold_id}))
        print(DATASET, h, kind, "t=%.0fs" % (time.time() - t0), flush=True)

met = pd.DataFrame(metrics)
met.to_csv(common.OUT / f"metrics_{DATASET}.csv", index=False)
with open(common.OUT / f"oof_{DATASET}.pkl", "wb") as f:
    pickle.dump(oof_store, f)
# aggregate repeats
agg = met.groupby(["dataset", "horizon", "model"]).agg(
    auc_mean=("auc", "mean"), auc_sd=("auc", "std"),
    ap_mean=("ap", "mean"), brier_mean=("brier", "mean")).reset_index()
agg.to_csv(common.OUT / f"metrics_{DATASET}_agg.csv", index=False)
print(agg.round(3).to_string(index=False))
print("elapsed", round(time.time() - t0, 1))
