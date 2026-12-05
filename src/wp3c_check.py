"""Dataset C consistency check: does an early grade carry signal here too?"""
import json
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score, brier_score_loss
import common

CAT = ["sex", "address", "famsize", "Pstatus", "Mjob", "Fjob", "reason", "guardian",
       "schoolsup", "famsup", "paid", "activities", "nursery", "higher", "internet", "romantic"]
NUM = ["age", "Medu", "Fedu", "traveltime", "studytime", "failures", "famrel", "freetime",
       "goout", "Dalc", "Walc", "health", "absences"]

mat = pd.read_csv(common.ROOT / "data/raw/student-mat.csv", sep=";")
por = pd.read_csv(common.ROOT / "data/raw/student-por.csv", sep=";")
df = pd.concat([mat.assign(subject="mathematics"), por.assign(subject="portuguese")], ignore_index=True)
df["adverse"] = (df.G3 < 10).astype(int)
df["G1z"] = df.groupby("subject").G1.transform(lambda s: (s - s.mean()) / s.std())

def run(features):
    X = pd.get_dummies(df[features], columns=[c for c in features if c in CAT], drop_first=True)
    X = X.astype(float)
    y = df.adverse.values
    preds, aucs = [], []
    for seed in (11, 23):
        cv = StratifiedKFold(5, shuffle=True, random_state=seed)
        pipe = Pipeline([("sc", StandardScaler()),
                         ("lr", LogisticRegression(max_iter=2000, class_weight="balanced"))])
        p = cross_val_predict(pipe, X, y, cv=cv, method="predict_proba")[:, 1]
        preds.append(p); aucs.append(roc_auc_score(y, p))
    p = np.mean(preds, axis=0)
    return dict(auc=float(roc_auc_score(y, p)), auc_sd=float(np.std(aucs)),
                brier=float(brier_score_loss(y, p)), n=int(len(y)), adverse=int(y.sum()))

res = {"n": int(len(df)), "adverse": int(df.adverse.sum()),
       "by_subject": {k: {"n": int(v), "adverse": int(df[df.subject == k].adverse.sum())}
                      for k, v in df.groupby("subject").size().items()},
       "demographics_only": run(NUM),
       "demographics_plus_G1": run(NUM + ["G1z"]),
       "G1_alone": run(["G1z"])}
(common.OUT / "c_check.json").write_text(json.dumps(res, indent=2))
print(json.dumps(res, indent=2, ensure_ascii=False))
