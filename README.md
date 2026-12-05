# CISC7204 Class C Team 01 — Early Signals, Different Campuses

Predicting adverse academic outcomes from early-course data in Portugal (UCI 697),
the UK (OULAD) and Portugal at secondary level (UCI 320).

**Public repository:** https://github.com/zoeychen6221-collab/cisc7204-Class_C-Team_01

## Team

| Member | Student ID |
|---|---|
| WANG Letong | MC643595 |
| LIU Qiyuan | MC643785 |
| MU Jinghan | MC644501 |
| CHEN Nuo | MC642872 |
| WANG Yueyang | MC643435 |
| CHEN Yu | MC644339 |

Class C, Team 01, CISC7204 Data Science and Data Visualization, University of Macau.

## What is in this archive

```
src/        analysis pipeline and report/deck builders
output/     metrics, out-of-fold predictions, transfer and subgroup results (CSV/JSON)
figures/    F1–F8, 300 dpi PNG
notebooks/  00 overview, 01 audit, 02 features, 03 descriptive, 04 models, 05 transfer (executed)
report/     final PDF + DOCX report, final PPTX deck
assets/     group photograph used on the cover
README.md   this file
requirements.txt
```

Datasets A and C are included as plain CSV under `data/raw`. Dataset B is included as its
original UCI archive (`data/raw/oulad_uci.zip`, 45 MB); unzip it once into `data/raw/oulad`
before running the notebooks — the click table alone is 453 MB uncompressed. If you received
the lightweight archive instead, download B with the commands below.

## Data

| Dataset | Source | File used |
|---|---|---|
| A · Predict Students' Dropout and Academic Success | UCI id 697 | `data.csv` |
| B · Open University Learning Analytics Dataset | UCI id 349 (official mirror) | `oulad/*.csv` |
| C · Student Performance | UCI id 320 | `student-mat.csv`, `student-por.csv` |

```bash
mkdir -p data/raw/oulad
curl -L -o data/raw/uci697.csv      https://archive.ics.uci.edu/static/public/697/data.csv
curl -L -o data/raw/student_legacy.zip https://archive.ics.uci.edu/ml/machine-learning-databases/00320/student.zip
unzip -o data/raw/student_legacy.zip -d data/raw
curl -L -o data/raw/oulad_uci.zip  "https://archive.ics.uci.edu/static/public/349/open+university+learning+analytics+dataset.zip"
unzip -o data/raw/oulad_uci.zip -d data/raw/oulad
```

## Reproduce

Python 3.11+ with the packages in `requirements.txt`. The notebooks in `notebooks/` run the
same steps in order and are already executed, so the outputs are visible without re-running.

```bash
python3 -m pip install -r requirements.txt
python3 src/wp1_audit.py        # audit, checksums, data dictionary  -> output/audit_summary.json
python3 src/wp2_features.py     # harmonised feature tables         -> output/features_A.csv, features_B.csv
python3 src/wp3_describe.py     # descriptive statistics            -> output/wp3_stats.json
python3 src/wp4_models.py A     # Dataset A, 3 horizons × 4 families × 2 repeats × 5 folds
python3 src/wp4_models.py B     # Dataset B, grouped by student
python3 src/wp5_transfer.py     # A↔B transfer, recalibration, sensitivity, subgroups, alerts
python3 src/wp6_figures.py      # F1–F8 at 300 dpi                  -> figures/
python3 src/make_evidence.py    # evidence panel from the run log  -> figures/evidence_run.png
python3 src/build_report.py     # report                          -> report/*.pdf, *.docx
python3 src/build_deck.py       # deck                            -> report/*.pptx
```

Runtime is about twelve minutes on a laptop; the longest step is the 10.6 million-row
click aggregation for Dataset B. Seeds are fixed in `src/common.py`, so a run is
deterministic given the same inputs.

## Definitions that matter

- **Unit.** A: one student. B: one student within one module presentation (32,593 rows,
  28,785 students). C: one student per subject.
- **Adverse.** A: Dropout vs Graduate, with the 794 `Enrolled` (censored) students excluded
  from the binary task. B: Withdrawn or Fail vs Pass or Distinction. C: G3 < 10.
- **Horizons.** Entry (before teaching), early (semester-1 record in A; day ≤ 30 in B),
  end of term (all semester-1 performance in A; day ≤ 90 in B). Second-semester variables
  are never admitted.
- **Validation.** Stratified 5-fold × 2 seeds in A; stratified grouped 5-fold × 2 seeds in B,
  grouped by `id_student`. All preprocessing is fitted inside each training fold.
- **Transfer.** Age band, gender and early assessment (z-scored within cohort) only;
  intercept-only prior shift applied as an oracle recalibration.

Headline results, limitations and the six individual contributions are in the report
(Sections 6, 8 and 10). The AI-use declaration is Appendix C.
