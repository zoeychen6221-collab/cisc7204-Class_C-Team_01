"""WP2: build honoured feature tables for Dataset A and Dataset B."""
import json, time, pathlib
import pandas as pd
import numpy as np
import common

t0 = time.time()
OUT = common.OUT

# ---------- Dataset A ----------
a = common.load_a()
a_model = a[a["Target"].isin(["Dropout", "Graduate"])].copy()
print("A model rows", len(a_model), "adverse share", round(a_model.adverse.mean(), 3))

# ---------- Dataset B ----------
info = common.load_oulad()
key = ["code_module", "code_presentation", "id_student"]

vle = pd.read_csv(common.OULAD / "studentVle.csv",
                  usecols=key + ["id_site", "date", "sum_click"])
vle = vle[vle["date"] >= 0]
print("studentVle rows", len(vle))

def click_features(horizon):
    sub = vle[vle["date"] <= horizon]
    g = sub.groupby(key).agg(
        clicks=("sum_click", "sum"),
        sites=("id_site", "nunique"),
        active_days=("date", "nunique"),
    ).reset_index()
    g.columns = key + [f"clicks_{horizon}", f"sites_{horizon}", f"active_days_{horizon}"]
    return g

clicks30 = click_features(29)
clicks90 = click_features(89)
print("click features", clicks30.shape, clicks90.shape, "t=%.1fs" % (time.time() - t0))

assess = pd.read_csv(common.OULAD / "assessments.csv",
                     usecols=["id_assessment", "code_module", "code_presentation", "weight"])
sa = pd.read_csv(common.OULAD / "studentAssessment.csv",
                 usecols=["id_assessment", "id_student", "date_submitted", "score"])
sa = sa.merge(assess, on=["id_assessment", "code_module"], how="left") if "code_module" in sa.columns else sa.merge(assess, on="id_assessment", how="left")
sa["score"] = pd.to_numeric(sa["score"], errors="coerce")
sa["weight"] = pd.to_numeric(sa["weight"], errors="coerce")
sa["wscore"] = sa["score"] * sa["weight"]

def assess_features(horizon):
    sub = sa[sa["date_submitted"] <= horizon]
    g = sub.groupby(["code_module", "code_presentation", "id_student"]).agg(
        weighted_score=("wscore", "sum"),
        weight_total=("weight", "sum"),
        n_assess=("id_assessment", "nunique"),
    ).reset_index()
    g["assess_mean"] = g["weighted_score"] / g["weight_total"].replace(0, np.nan)
    g["weight_share"] = (g["weight_total"] / 100.0).clip(upper=1.0)
    g = g.rename(columns={"assess_mean": f"assess_mean_{horizon}",
                          "weight_share": f"weight_share_{horizon}",
                          "n_assess": f"n_assess_{horizon}"})
    return g[["code_module", "code_presentation", "id_student",
              f"assess_mean_{horizon}", f"weight_share_{horizon}", f"n_assess_{horizon}"]]

a30 = assess_features(29)
a90 = assess_features(89)

feat = info.merge(clicks30, on=key, how="left").merge(clicks90, on=key, how="left") \
           .merge(a30, on=key, how="left").merge(a90, on=key, how="left")
for c in [c for c in feat.columns if c.endswith("_29") or c.endswith("_89")]:
    if feat[c].dtype.kind in "fi":
        feat[c] = feat[c].fillna(0.0)
for c in ["date_registration", "studied_credits", "num_of_prev_attempts"]:
    feat[c] = pd.to_numeric(feat[c], errors="coerce")
feat["date_registration"] = feat["date_registration"].fillna(feat["date_registration"].median())

feat.to_csv(OUT / "features_B.csv", index=False)
a_model.to_csv(OUT / "features_A.csv", index=False)
meta = {
    "A_rows_model": int(len(a_model)), "A_rows_all": int(len(a)),
    "B_rows": int(len(feat)), "B_students": int(feat["id_student"].nunique()),
    "B_adverse_rate": float(feat["adverse"].mean()),
    "elapsed_s": round(time.time() - t0, 1),
}
(OUT / "wp2_meta.json").write_text(json.dumps(meta, indent=2))
print(json.dumps(meta, indent=2))
print("B feature columns", feat.shape)
