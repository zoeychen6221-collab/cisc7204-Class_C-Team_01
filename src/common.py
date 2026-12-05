"""Shared loaders and constants for the CISC7204 Team 01 pipeline."""
import pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
OUT = ROOT / "output"
FIG = ROOT / "figures"

A_PATH = RAW / "uci697.csv"
C_MAT = RAW / "student-mat.csv"
C_POR = RAW / "uci320.csv"
OULAD = RAW / "oulad"

ENTRY_A = [
    "Marital Status", "Application mode", "Application order", "Course",
    "Daytime/evening attendance", "Previous qualification",
    "Previous qualification (grade)", "Nacionality",
    "Mother's qualification", "Father's qualification",
    "Mother's occupation", "Father's occupation", "Admission grade",
    "Displaced", "Educational special needs", "Debtor",
    "Tuition fees up to date", "Gender", "Scholarship holder",
    "Age at enrollment", "International",
    "Unemployment rate", "Inflation rate", "GDP",
]
EARLY_A = ["Curricular units 1st sem (approved)", "Curricular units 1st sem (grade)"]
END_A = [
    "Curricular units 1st sem (credited)", "Curricular units 1st sem (enrolled)",
    "Curricular units 1st sem (evaluations)", "Curricular units 1st sem (approved)",
    "Curricular units 1st sem (grade)", "Curricular units 1st sem (without evaluations)",
]

def load_a():
    df = pd.read_csv(A_PATH, encoding="utf-8-sig")
    df["adverse"] = (df["Target"] == "Dropout").astype(int)
    return df

def load_c():
    mat = pd.read_csv(C_MAT, sep=";")
    por = pd.read_csv(C_POR, encoding="utf-8-sig")
    mat["subject"] = "mathematics"
    por["subject"] = "portuguese"
    df = pd.concat([mat, por], ignore_index=True)
    df["adverse"] = (df["G3"] < 10).astype(int)
    return df

def load_oulad():
    info = pd.read_csv(OULAD / "studentInfo.csv")
    reg = pd.read_csv(OULAD / "studentRegistration.csv")
    info = info.merge(reg, on=["code_module", "code_presentation", "id_student"], how="left")
    info["adverse"] = info["final_result"].isin(["Withdrawn", "Fail"]).astype(int)
    return info
