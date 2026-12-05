# Codebook — variables, definitions and derived features

## Unit of analysis

| Dataset | Unit | Rows | Key |
|---|---|---|---|
| A, UCI 697 | one student | 4,424 | row id; no student identifier released |
| B, OULAD | one student × one module presentation | 32,593 (28,785 students) | `id_student`, `code_module`, `code_presentation` |
| C, UCI 320 | one student × one subject | 1,044 (395 maths, 649 Portuguese) | row id |

## Outcome coding

| Dataset | Original field | Values | Binary task used |
|---|---|---|---|
| A | `Target` | Dropout / Enrolled / Graduate | Dropout = 1, Graduate = 0, **Enrolled excluded** (censored, n = 794) |
| B | `final_result` | Withdrawn / Fail / Pass / Distinction | Withdrawn, Fail = 1 |
| C | `G3` | 0–20 | G3 < 10 = 1 |

## Feature groups (admissibility)

- **Entry** — known before teaching: demographics, prior qualification and grade, admission grade, course, fee/debtor/scholarship flags, macro indicators (`Unemployment rate`, `Inflation rate`, `GDP`).
- **Early** — A: semester-1 approved units and grade. B: assessment scores and click aggregates restricted to `date <= 30`.
- **End of term 1** — A: all semester-1 fields. B: `date <= 90` clicks plus all assessments. **Every semester-2 / later-presentation field is excluded**, including in the end-of-term model.
- **Aligned constructs for transfer** — age band, gender, early assessment score; each z-scored within its own cohort before fitting.

## Derived B features (`src/wp2_features.py`)

| Feature | Definition |
|---|---|
| `clicks_30`, `clicks_90` | sum of `sum_click` per student-presentation up to day 30 / 90 |
| `active_days_30`, `active_days_90` | distinct `date` values with any click in the window |
| `sites_30`, `sites_90` | distinct `id_site` visited in the window |
| `assess_n`, `assess_mean`, `assess_min` | count, mean and minimum of submitted assessment scores before the horizon |
| `weighted_score` | score × assessment weight, summed over submitted assessments |

## Model settings

Logistic regression (standardised, L2); random forest (200 trees); histogram gradient boosting (200 iterations, learning rate 0.06, 31 leaves, L2 1.0); majority-class baseline. Preprocessing (scaling, one-hot) is fitted inside each training fold only.

## Validation and metrics

- A: `StratifiedKFold(5)` × 2 seeds. B: `StratifiedGroupKFold(5)` grouped by `id_student` × 2 seeds.
- Reported: AUC, PR-AUC, Brier, accuracy, recall at 5/10/20% alert budgets, subgroup AUC and recall.
- Transfer: intercept-only prior-shift recalibration fitted on the target cohort's labels (an oracle upper bound, stated as such).
