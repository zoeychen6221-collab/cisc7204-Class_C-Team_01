"""WP1: audit three datasets -> output/audit_summary.json"""
import json, pathlib
import pandas as pd

RAW = pathlib.Path("data/raw")
OUT = pathlib.Path("output"); OUT.mkdir(exist_ok=True)

A = pd.read_csv(RAW/"uci697.csv", encoding="utf-8-sig")
B = pd.read_csv(RAW/"oulad"/"studentInfo.csv")
C = pd.read_csv(RAW/"uci320.csv", encoding="utf-8-sig")

summary = {}
summary["A"] = {
    "rows": int(len(A)), "cols": int(A.shape[1]),
    "target_counts": A["Target"].value_counts().to_dict(),
    "missing_cells": int(A.isna().sum().sum()),
    "duplicate_rows": int(A.duplicated().sum()),
}
summary["B"] = {
    "rows": int(len(B)), "cols": int(B.shape[1]),
    "students": int(B["id_student"].nunique()),
    "presentations": int(B["code_presentation"].nunique()),
    "modules": int(B["code_module"].nunique()),
    "target_counts": B["final_result"].value_counts().to_dict(),
    "missing_cells": int(B.isna().sum().sum()),
    "dup_student_presentation": int(B.duplicated(["id_student","code_module","code_presentation"]).sum()),
}
summary["C"] = {
    "rows": int(len(C)), "cols": int(C.shape[1]),
    "g3_lt10": int((C["G3"] < 10).sum()),
    "g3_ge10": int((C["G3"] >= 10).sum()),
    "missing_cells": int(C.isna().sum().sum()),
}
(OUT/"audit_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
print(json.dumps(summary, indent=2, ensure_ascii=False))
