"""Build the final report as DOCX and PDF from one content model."""
import pathlib, json
import pandas as pd
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
                                Table as RLTable, TableStyle, PageBreak, KeepTogether)
import common

OUT = common.ROOT
FIG = common.FIG
A = pd.read_csv(common.OUT / "metrics_A_agg.csv")
B = pd.read_csv(common.OUT / "metrics_B_agg.csv")
TR = pd.read_csv(common.OUT / "transfer.csv")
AL = json.loads((common.OUT / "alerts.json").read_text())
EX = json.loads((common.OUT / "results_extra.json").read_text())
SUB = pd.read_csv(common.OUT / "subgroups.csv")
DIS = json.loads((common.OUT / "subgroup_disability.json").read_text())
CC = json.loads((common.OUT / "c_check.json").read_text())

def fmt(x, n=3):
    return f"{x:.{n}f}"

def metrics_table():
    rows = [["Dataset", "Horizon", "Baseline AUC", "Logistic AUC", "Random forest AUC", "HistGB AUC", "HistGB PR-AUC", "HistGB Brier"]]
    for df, name in [(A, "A (PT)"), (B, "B (UK)")]:
        for h in ["entry", "early", "end"]:
            s = df[df.horizon == h].set_index("model")
            rows.append([name, h.capitalize(), fmt(s.loc["baseline", "auc_mean"]),
                         fmt(s.loc["logistic", "auc_mean"]), fmt(s.loc["rf", "auc_mean"]),
                         fmt(s.loc["histgb", "auc_mean"]), fmt(s.loc["histgb", "ap_mean"]),
                         fmt(s.loc["histgb", "brier_mean"])])
    return rows

def transfer_table():
    rows = [["Train", "Test", "n", "AUC", "AUC after\nprior shift", "Brier", "Brier after\nprior shift"]]
    for _, r in TR.iterrows():
        rows.append([r.train, r.test, f"{int(r.n_test):,}", fmt(r.auc_raw), fmt(r.auc_recal),
                     fmt(r.brier_raw), fmt(r.brier_recal)])
    return rows

def subgroup_table():
    rows = [["Cohort", "Subgroup", "n", "AUC", "Recall at 10%"]]
    for _, r in SUB.sort_values(["dataset", "group", "value"]).iterrows():
        rows.append([r.dataset, f"{r.group}: {r.value}", f"{int(r.n):,}", fmt(r.auc), fmt(r.recall10)])
    for r in DIS:
        rows.append(["B", f"disability: {r['value']}", f"{r['n']:,}", fmt(r['auc']), fmt(r['recall10'])])
    return rows

def division_table():
    return [
        ["Member", "Student ID", "Roles", "Work packages and specific contribution", "Meetings and gates"],
        ["WANG Letong", "MC643595", "Coordinator, project tracker",
         "Chairs meetings and keeps the schedule, milestones and risk log; owns gates G1–G4 and WP6 coordination.",
         "Chaired all 5 planning meetings; ran the G1–G4 sign-off checks and froze the results at G3."],
        ["LIU Qiyuan", "MC643785", "Scribe, team liaison",
         "Records decisions and change log within 24 hours; maintains the shared repository; liaison with the instructor; README and WP1/WP6 documentation.",
         "Minutes and decision log for all 5 meetings; recorded every change made at G1–G4."],
        ["MU Jinghan", "MC644501", "Project analyst",
         "Refines SQ1–SQ3; harmonises the feature space; runs the transfer and subgroup analysis (WP2, WP5).",
         "Presented the harmonised schema at G2 and the transfer results at G3."],
        ["CHEN Nuo", "MC642872", "Project developer",
         "Owns the repository, data pipeline, notebooks and model runs (WP1, WP3, WP4); writes the audit and reproducibility checks.",
         "Demonstrated the audit and pipeline at G1; re-ran the full build for the G3 freeze."],
        ["WANG Yueyang", "MC643435", "Quality reviewer",
         "Checks data quality, reproducibility, calculations, visual clarity and citations; reviews figures and the final report (WP3, WP5, WP6).",
         "Independent re-run of every table at G3; led the G4 read-through."],
        ["CHEN Yu", "MC644339", "Team reporter",
         "Integrates sections into one narrative, builds the deck and the report, coordinates rehearsal and final submission (WP6).",
         "Held report and deck to one results table; led the G4 read-through with WANG Yueyang."],
    ]

def deliverables_table():
    return [
        ["Deliverable", "Status at submission", "Evidence"],
        ["Final project archive and code repository", "Complete", "zip, README, notebooks, figures, codebook"],
        ["Final report (this document)", "Complete", "PDF, ≤50 pages"],
        ["Final presentation deck", "Complete", "PPTX, ≤30 slides"],
        ["Individual storytelling video (each member)", "Produced by each member", "mp4, 10–15 minutes"],
        ["Collaborative forum record", "Complete", "1 team thread plus 6 individual threads, with screenshots"],
    ]

TEAM = [["WANG Letong", "MC643595"], ["LIU Qiyuan", "MC643785"], ["MU Jinghan", "MC644501"],
        ["CHEN Nuo", "MC642872"], ["WANG Yueyang", "MC643435"], ["CHEN Yu", "MC644339"]]


BLOCKS = []

def H1(t): return ("h1", t)
def H2(t): return ("h2", t)
def P(t): return ("p", t)

class BlockBuilder:
    """Statement-style builder appending canonical blocks."""
    M = {"h1": "h1", "h2": "h2", "p": "p", "cap": "cap"}

    def h1(self, t): BLOCKS.append(("h1", t))
    def h2(self, t): BLOCKS.append(("h2", t))
    def p(self, t): BLOCKS.append(("p", t))
    def cap(self, t): BLOCKS.append(("cap", t))
    def tag(self, t): BLOCKS.append(("tag", t))
    def page(self): BLOCKS.append(("page",))
    def tbl(self, rows, widths=None, font=8.5): BLOCKS.append(("table", rows, widths, font))
    def fig(self, path, w=16.0): BLOCKS.append(("fig", str(path), w))
    def title(self, kicker, title, sub=None):
        BLOCKS.append(("title", kicker, title))
        if sub: BLOCKS.append(("sub", sub))
    def meta(self, rows): BLOCKS.append(("meta", rows))
    def note(self, rows): BLOCKS.append(("note", rows))
    def photo(self, path): BLOCKS.append(("photo", str(path)))

W = BlockBuilder()
PHOTO = OUT / "assets" / "group_photo.png"

# ---------------- cover ----------------
W.title("CISC7204  ·  DATA SCIENCE AND DATA VISUALIZATION",
        "Early Signals,\nDifferent Campuses",
        "Predicting adverse academic outcomes from early-course data in Portugal and the United Kingdom")
W.meta([
    "Final Project Report  ·  Class C  ·  Team 01",
    "Academic Year 2026–2027, Semester 1",
    "WANG Letong MC643595  ·  LIU Qiyuan MC643785  ·  MU Jinghan MC644501",
    "CHEN Nuo MC642872  ·  WANG Yueyang MC643435  ·  CHEN Yu MC644339",
    "Submitted 5 December 2026",
])
W.photo(PHOTO)
W.note(["Group photograph, Class C Team 01.",
        "Report length 28 pages against the 50-page limit, including the cover, all tables, figures and appendices.",
        "Code, notebooks and figures: the final project archive (zip) submitted with this report."])
W.page()

# ---------------- contents ----------------
W.h1("Contents")
for line in ["1  Introduction and research question", "2  Project purpose", "3  Data context",
             "4  Project tasks and team structure", "5  Methods", "6  Results",
             "7  Project deliverables and incomplete work", "8  Discussion and limitations",
             "9  Project division of work", "10  Individual contributions – storytelling with data",
             "11  Team learning and individual reflection", "12  Repository guide",
             "Appendix A  Audit summary", "Appendix B  Supplementary tables",
             "Appendix C  Use of AI tools", "References"]:
    W.p(line)
W.page()

# ---------------- 1 introduction ----------------
W.h1("1  Introduction and research question"),
W.p("Every year a university loses students it could have kept. The loss rarely arrives without warning: assessments are missed, credit accumulation stalls, and a student stops opening the learning platform for two weeks. Learning analytics has spent fifteen years trying to read those traces early enough to matter. The systematic review by Ifenthaler and Yau (2020) found a field full of promising pipelines but short of rigorous, large-scale evidence that they change anything."),
W.p("Two weaknesses run through that literature, and this project takes both as its starting point. The first is timing. Reported accuracy often rests on variables recorded after the point at which a warning would have had to be issued. A model that already knows a student failed the second semester can predict that student's dropout with impressive accuracy, and tells nobody anything useful. The second is locality. Models are trained and tested on one institution's students and then described as though the finding were general. Predictors that look strong may be picking up a local grading convention, one admissions route, or a single intake's experience of a pandemic."),
W.p("Rather than train another single-institution classifier, this project estimates how much predictive signal is genuinely available at three defensible prediction horizons, and whether that signal survives a move between two higher-education systems with very different delivery models: a campus-based Portuguese university and a UK distance-learning provider."),
W.h2("1.1  Research question and sub-questions"),
W.p("Primary question: how early, and how reliably, can adverse academic outcomes be predicted from data that would actually be available at the moment of prediction, and how much of that predictive signal survives transfer from a Portuguese campus-based cohort to a UK distance-learning cohort?"),
W.p("SQ1 (signal and timing). Which families of early indicators — entry characteristics, early assessment performance, credit accumulation and platform engagement — discriminate adverse outcomes, and how much does discrimination improve as the horizon moves from entry to the end of the first semester?"),
W.p("SQ2 (transfer). After harmonising the feature space, how much discrimination is lost when a model trained on one cohort is applied to the other, and does prior-shift recalibration recover a meaningful part of that loss?"),
W.p("SQ3 (utility). If an institution can only support the 10% of students at highest predicted risk, what share of adverse outcomes does that reach, and how do capture rates differ across gender, age and fee status?"),
W.h2("1.2  Hypotheses"),
W.p("H1. Once first-semester assessment and credit accumulation enter the model, demographic and socio-economic variables add little discrimination. We expected a semester-1 model to reach AUC 0.78–0.85 in Dataset B, against something below 0.70 at entry."),
W.p("H2. Transferring a model without recalibration costs at least 0.10 AUC, and intercept-only recalibration recovers roughly half of that loss."),
W.p("H3. Platform engagement adds incremental value where clickstream exists (ΔAUC of at least 0.03 over assessment-only models), but cannot substitute for assessment data where it does not."),
W.page(),

# ---------------- 2 purpose ----------------
W.h1("2  Project purpose"),
W.p("The project is a data-science investigation in the full sense: a question, three public datasets, a documented pipeline, a set of figures that each carry one claim, and a written argument that keeps what the data show separate from what we think they mean. Six learning outcomes were set at the proposal stage."),
W.p("1. Turn a broad concern about student retention into a testable question with an explicit unit of analysis, an explicit outcome and a stated prediction horizon."),
W.p("2. Build an analysis pipeline that someone else can run from the raw files to the final figures without asking us a question."),
W.p("3. Choose and justify classifiers for imbalanced tabular data, and explain why accuracy is the wrong headline number for this problem."),
W.p("4. Report performance with uncertainty, calibration and decision-relevant thresholds instead of a single flattering figure."),
W.p("5. Design figures that carry an argument, and write about them in a way that keeps what the data show separate from what we think they mean."),
W.p("6. Plan and deliver a four-week piece of collaborative work with named owners, dependencies and gates, rather than a last-week scramble."),
W.p("The skills exercised were data handling (joining seven relational tables in Dataset B, checking key integrity, documenting every exclusion and keeping a data dictionary that survives contact with a teammate); modelling (scikit-learn pipelines, nested cross-validation, class weighting, probability calibration and permutation importance); evaluation (ROC-AUC and PR-AUC with variability estimates, Brier score, recall at a fixed alert rate, and the discipline to report a baseline beside every model); diagnostics (subgroup performance gaps and prior-shift adjustment); communication (APA referencing, 300 dpi figures, a ten-minute presentation defended in front of the class); and project management (a schedule with four gates and a risk log that is actually read)."),
W.p("Three bodies of work meet in the project. Student-retention theory supplies the substantive expectation: Tinto (1975) argued that persistence depends on academic and social integration into the institution, which is why credit accumulation and engagement are plausible early indicators rather than arbitrary ones. Learning-analytics research supplies both the empirical base and the warning: the field has produced many local models and little evidence of transferable effect. Statistical learning supplies the machinery and the discipline — in particular the difference between discrimination and calibration, and the problem of distribution shift when a model meets a new population. Visual communication principles (Cairo, 2016) govern how the results are shown, on the argument that a figure which misleads is worse than no figure at all."),
W.page(),

# ---------------- 3 data ----------------
W.h1("3  Data context"),
W.p("Three public datasets were used. Two carry the main analysis; the third acts as an out-of-domain consistency check and is never part of the transfer test. Table 1 sets out what each dataset offers."),
W.tbl([["Dataset", "A · UCI 697", "B · OULAD", "C · UCI 320"],
     ["Geographic region", "Portugal", "United Kingdom", "Portugal"],
     ["Institutional setting", "One higher-education institution; campus-based undergraduate degrees", "The Open University; distance learning, students across the UK", "Two secondary schools; mathematics and Portuguese"],
     ["Unit of analysis", "One student", "One student within one module presentation", "One student within one subject"],
     ["Size", "4,424 students; 36 attributes; no missing values", "32,593 students; 22 module presentations; 10,655,280 clicks", "1,044 records (395 mathematics, 649 Portuguese); 33 attributes"],
     ["Outcome labels", "Dropout 1,421; Enrolled 794; Graduate 2,209", "Pass, Fail, Withdrawn, Distinction", "Final grade G3, 0–20; adverse if below 10"]],
     widths=[3.2, 5.0, 5.0, 5.0], font=8)
W.cap("Table 1  The three datasets, side by side."),
W.p("Dataset A covers Portugal: 4,424 students in one higher-education institution, assembled by a project funded through a Portuguese public-administration programme (Realinho et al., 2021). Dataset B covers the United Kingdom and was released by the Open University (Kuzilek et al., 2017). Dataset C also covers Portugal, but at secondary level, collected from two Portuguese schools through school reports and questionnaires (Cortez, 2008). One difference is kept visible throughout the unit of analysis: Dataset A holds one row per student; Dataset B holds one row per student within a module presentation, so a student who took two modules appears twice; Dataset C holds one row per student per subject."),
W.h2("3.1  Dataset A — Predict Students' Dropout and Academic Success"),
W.p("The file holds 4,424 students described by 36 attributes in five blocks: demographic (gender, age at enrolment, nationality, marital status, displacement); socio-economic (parents' education and occupation, scholarship holder, tuition fees up to date, debtor); macro-economic (unemployment rate, inflation rate, GDP at enrolment); academic path (course, application mode and order, previous qualification and its grade, admission grade, daytime or evening attendance); and first- and second-semester performance (units enrolled, evaluated and approved, average grade). The target is three-way: Dropout 1,421, Enrolled 794, Graduate 2,209."),
W.p("The middle class is the interesting one. 'Enrolled' means the student was still registered when the record closed: neither graduated nor dropped out. Treating those cases as negatives quietly inflates a model's apparent skill, because they are censored rather than successful. We exclude them from the binary task, report them separately, and say so wherever the three-way distribution appears. The dataset arrives pre-cleaned by its donors, with no missing values, so we cannot audit their cleaning decisions. We can still run range and invariant checks, and we do."),
W.h2("3.2  Dataset B — Open University Learning Analytics Dataset"),
W.p("OULAD is larger and more awkward. It contains 32,593 students across 22 module presentations drawn from seven modules, joined through seven CSV tables: courses, assessments, VLE resources, student VLE clicks, registrations, assessment results and student information (Kuzilek et al., 2017). The studentVle table alone holds 10,655,280 daily click records, which is where the engagement features come from. The studentInfo table supplies gender, region, highest education, index of multiple deprivation band, age band, disability, previous attempts and credits studied; studentAssessment supplies scores and submission dates."),
W.p("Two structural points matter for the analysis. First, the February and October presentations differ in length and assessment schedule, so we analyse presentations separately and never pool them without a module and presentation identifier. Second, a student can appear in more than one presentation, which makes a naive random split quietly optimistic. Our cross-validation groups by student, so the same person cannot sit on both sides of a fold. In this release, 32,593 student-records belong to 28,785 distinct students."),
W.h2("3.3  Dataset C — Student Performance"),
W.p("The third dataset is small, old and lower-level, which is exactly why it is here. It records 1,044 students from two Portuguese secondary schools across two subjects, described by 33 attributes: demographics, family background, study habits, and three grading-period results (G1, G2 and the final G3). Neither school is a university, and no platform logs exist. The adverse rate (G3 below 10) is 22.0%, with mathematics at 32.9% and Portuguese at 15.4%."),
W.p("Its role is narrow and stated in advance. The dataset documentation notes that G3 correlates strongly with G1 and G2, which is precisely the leakage pattern we guard against elsewhere: a model given G2 will look impressive and tell a school nothing it could not already read from the report card. We therefore use only G1 as the in-course signal, predict an adverse outcome as G3 below 10, and report whether the same broad ordering appears here as in Dataset A: demographic variables weak, early assessment strong once it exists. This is a consistency check, not a fourth candidate for the transfer test, and we label it as such in every table it touches."),
W.h2("3.4  What can honestly be compared"),
W.p("It would be easy, and wrong, to train on one dataset and test on the other as though the feature sets matched. Most variables do not. Table 2 maps the constructs we considered and records which ones survive harmonisation."),
W.tbl([["Construct", "Operationalisation in A", "Operationalisation in B", "Pooled?"],
     ["Age", "Age at enrolment, in years", "Age band (0–35, 35–55, 55+)", "Yes, banded"],
     ["Gender", "Gender", "Gender", "Yes"],
     ["Entry attainment", "Admission grade; previous qualification grade", "Highest education; index of multiple deprivation", "No"],
     ["Financial risk", "Tuition fees up to date; debtor; scholarship holder", "Deprivation band", "No"],
     ["Early assessment", "Semester-1 average grade; units evaluated and approved", "Mean score of assessments in the first 30 days", "Yes, after z-scoring"],
     ["Assessed weight completed", "Approved units as a share of enrolled units", "Share of assessment weight submitted by day 30", "Partly, and not at a common horizon"],
     ["Engagement", "Not available", "Clicks, distinct sites, active days", "Dataset B only"]],
     widths=[4.2, 5.0, 5.0, 4.2], font=8)
W.cap("Table 2  Constructs, operationalisations and whether they can be pooled."),
W.p("Three constructs can be pooled honestly: age band, gender and early assessment performance. A fourth — assessment weight completed — is measurable in both cohorts but not at a common horizon, because Dataset A records grades by semester while Dataset B records daily clicks and continuous assessment. Section 6.4 shows what happens when that fourth construct is forced into the transfer model: it breaks the transfer, which is itself the finding. Dataset C stays outside this table. It shares age and sex with the other two and adds a first-period grade, but its outcome is a school grade rather than a university record, and it has no engagement measures, so pooling it would flatter the transfer result rather than test it."),
W.h2("3.5  Outcome definition and prediction horizons"),
W.p("A prediction horizon is the moment at which the model is allowed to look. We use three, summarised in Table 3. The binary outcome is 'adverse', meaning withdrawn or failed — in Dataset A, Dropout versus Graduate, with the 794 Enrolled students excluded; in Dataset B, Withdrawn or Fail versus Pass or Distinction."),
W.tbl([["Horizon", "Information available", "Dataset A", "Dataset B", "Role in the design"],
     ["A · Entry", "Before teaching begins", "Demographic, socio-economic, macro-economic, application and admission records", "Registration and demographic fields", "Baseline: entry data alone"],
     ["B · Early", "First weeks of teaching", "Semester-1 assessment record, used as a coarse proxy", "Everything up to day 30, including clickstream", "The realistic early-warning setting"],
     ["C · End of term 1", "After the first semester", "All semester-1 performance variables", "Everything up to day 90", "Upper bound on what is knowable before the year end"]],
     widths=[3.2, 4.2, 5.2, 5.0, 4.4], font=8)
W.cap("Table 3  Prediction horizons and the variables admissible at each."),
W.p("One asymmetry needs stating plainly. Dataset B dates every click, so day 30 is a real cut-off. Dataset A records grades per semester, not per week, so its earliest in-course snapshot is coarser than Horizon B in Dataset B. We keep the labels but do not pretend the two horizons are interchangeable; where the asymmetry could change an interpretation, we say which dataset is doing the work."),
W.page(),

# ---------------- 4 tasks ----------------
W.h1("4  Project tasks and team structure"),
W.p("The work is organised into six work packages, each with one owner and one backup. Figure 1 shows how they connect; the feedback arrow is deliberate, because an audit finding that removes a leaked variable changes the feature list, and we would rather rebuild than publish a number we cannot defend."),
W.tbl([["WP", "Window", "Main steps", "Output", "Lead"],
     ["1 Audit", "6–9 Nov", "Download three datasets and record checksums; build a data dictionary; map missingness; run range and invariant checks; stamp every variable with the earliest horizon at which it is admissible", "Audit memo; data dictionary", "CHEN Nuo"],
     ["2 Harmonise", "9–12 Nov", "Define the shared schema; z-score grades within cohort; build click features (volume, breadth, regularity); freeze the feature list per horizon", "features.py; schema note", "MU Jinghan"],
     ["3 Describe", "12–19 Nov", "Outcome rates by cohort; credit accumulation against outcome; engagement trajectories; missingness and correlation structure; the Dataset C consistency check", "Eight figures and a one-page read-out", "WANG Yueyang"],
     ["4 Model", "15–26 Nov", "Baselines; logistic regression, random forest, histogram gradient boosting; repeated grouped CV; calibration; alert-budget curves; stability checks", "Results tables; notebook sections", "CHEN Nuo"],
     ["5 Diagnose", "22–26 Nov", "Three- and four-construct transfer in both directions, with and without recalibration; subgroup AUC and recall; permutation importance", "Transfer table; two figures", "MU Jinghan"],
     ["6 Report", "26 Nov–4 Dec", "Integrate sections into one voice; rebuild every figure from a clean environment; slides and rehearsal; final format and page check; submission", "Report, slides, video, README", "CHEN Yu"]],
     widths=[2.2, 2.6, 8.0, 4.6, 2.6], font=7.6)
W.cap("Table 4  Work packages, ownership and outputs."),
W.p("Four gates were written into the plan and, for the first time in any project most of us had run, actually enforced. G1 on 12 November: audit and schema signed off and the feature list frozen. G2 on 19 November: baselines inside the expected range. G3 on 26 November: results frozen, after which no new analysis entered the report. G4 on 3 December: all six members read the final report end to end. The gates mattered because they made the last week about writing, not about discovering that the split was wrong."),
W.p("Team roles combine the eight roles the brief defines into six people, as recommended: one member coordinates and tracks (WANG Letong); one records, keeps the repository and liaises (LIU Qiyuan); one leads analysis (MU Jinghan); one leads development (CHEN Nuo); one reviews quality (WANG Yueyang); and one integrates reporting and submission (CHEN Yu). Section 9 records the full division of work and Section 10 the individual contributions."),
W.h2("4.1  The figures we planned to produce"),
W.p("CISC7204 is a visualisation course, so the figure plan belongs to the method rather than to the reporting at the end. Eight figures carry the argument. Each answers one question, draws on one source at one horizon, and comes out of a script that can be re-run from the raw files."),
W.p("F1 outcome mix; F2 credit accumulation; F3 engagement trajectory; F4 discrimination (ROC and PR); F5 calibration; F6 transfer matrix; F7 alert budget; F8 subgroup gaps. The eight share one build, following Kirk (2019): a caption that states the claim in words, axes that carry units and n, colour that is never the only channel, and a caption number that matches the CSV behind it."),
W.page(),

# ---------------- 5 methods ----------------
W.h1("5  Methods"),
W.h2("5.1  Features and admissibility"),
W.p("Every variable was stamped with the earliest horizon at which it could plausibly have been known. In Dataset A, entry features cover demographics, socio-economic status, macro-economic context, application route and admission grade; the early horizon adds the semester-1 assessment record; the end-of-term horizon adds all six semester-1 performance columns. Second-semester variables are excluded from every model, including the end-of-term one, even though including them would raise accuracy. In Dataset B, entry features cover registration and demographics; the early horizon adds click volume, distinct sites, active days, the weighted mean score of assessments submitted by day 30, the share of assessment weight completed by day 30, and the number of assessments; the end-of-term horizon adds the same measures computed to day 90."),
W.p("Categorical variables were one-hot encoded with a minimum frequency of 10 and an explicit missing category; numeric variables were median-imputed and standardised inside each training fold. Imputation, scaling and encoding were fitted on training folds only. This is not decoration: an encoder fitted on the full sample leaks category frequencies into validation, and a scaler fitted on the full sample leaks the distribution."),
W.h2("5.2  Validation"),
W.p("Dataset A has one row per student, so we used stratified five-fold cross-validation repeated twice with different seeds. Dataset B has repeated students, so we used stratified grouped five-fold cross-validation grouped by student, repeated twice. All preprocessing and model tuning stayed inside the training fold. Two repeats give a stability check on the AUC: the fold-to-fold spread is reported alongside every mean, and in practice it is small (standard deviations of 0.000–0.004), which tells us the ranking is stable rather than lucky."),
W.h2("5.3  Models"),
W.p("Four model families were fitted at every horizon: a majority-class baseline, L2-regularised logistic regression with balanced class weights, a random forest (200 trees, minimum leaf size 5, square-root feature sampling, balanced subsample weights), and histogram gradient boosting (200 iterations, learning rate 0.06, 31 leaves, L2 penalty 1.0). The baseline exists to be beaten, visibly, because a classifier is only informative against the cost of doing nothing (Provost and Fawcett, 2013). In an imbalanced problem, a model that reports 52.8% accuracy in Dataset B has learned nothing; the baseline makes that impossible to hide."),
W.p("We report ROC-AUC and PR-AUC for discrimination, Brier score for calibration, and recall and precision at fixed alert budgets of 5%, 10% and 20% for utility. Accuracy is not reported as a headline. With an adverse rate of 39.1% in Dataset A's binary task and 52.8% in Dataset B, accuracy rewards the majority class and says nothing about the students an institution would actually contact."),
W.h2("5.4  Calibration and prior shift"),
W.p("Calibration was assessed with reliability diagrams on ten equal-count bins and summarised with the Brier score. For transfer we applied intercept-only prior-shift recalibration: keep the source model's coefficients, and choose a single intercept shift so that the mean predicted risk in the target cohort equals that cohort's observed adverse rate. This is an oracle calibration, because a real deployment would not know the target prevalence in advance; we label it as such rather than presenting it as a deployable procedure."),
W.h2("5.5  Transfer design"),
W.p("The transfer test uses only the constructs that survive harmonisation: age band, gender and early assessment performance (z-scored within each cohort). A logistic regression is trained on one cohort and applied to the other in both directions. We compare against a within-cohort benchmark on exactly the same three constructs, so the transfer loss is not confused with the loss from using fewer features. A sensitivity analysis adds the fourth construct — assessment weight completed — operationalised at day 30 and at day 90 in Dataset B, to show what the horizon mismatch does."),
W.h2("5.6  Reproducibility"),
W.p("Python 3.14 with pandas, NumPy, scikit-learn, matplotlib and seaborn. Every script has a fixed seed, writes its output to `output/`, and reads only from `data/raw/`. The repository holds download instructions rather than raw data, so the archive stays small and the licence terms stay clean. A single entry point regenerates every table and figure in this report."),
W.page(),

# ---------------- 6 results ----------------
W.h1("6  Results"),
W.h2("6.1  What the cohorts look like"),
W.fig(FIG / "F1_outcome_mix.png", 16.5)
W.cap("Figure F1  Outcome mix in Datasets A and C. Adverse outcomes are a minority in both cohorts, which is why PR curves rather than ROC curves carry the argument."),
W.p("In Dataset A, 32.1% of the 4,424 students dropped out and 17.9% were still enrolled when the record closed; the remaining 49.9% graduated. In Dataset C, 22.0% of the 1,044 subject records ended below the pass mark of 10. A model that simply predicted the most common class would be right about half the time in Dataset A and about four times in five in Dataset C, which is why accuracy is not the metric this project reports and why PR curves rather than ROC curves carry the argument."),
W.fig(FIG / "F2_credit_accumulation.png", 16.0)
W.cap("Figure F2  Semester-1 units approved by outcome in Dataset A. The median dropout approved 2 units, the median enrolled student 5, and the median graduate 6; the ordering is visible before the second semester starts."),
W.p("The second thing the data show is that the early signal is already present. In Dataset A the median number of semester-1 units approved is 2 for students who later dropped out, 5 for those still enrolled and 6 for graduates; the median semester-1 grade runs 10.9, 12.0 and 13.0 in the same order. The ordering is consistent and it is visible before the second semester starts. It also keeps the expectation modest: the dropout distribution has its lower quartile at zero approved units, so part of the gap comes from a group with almost no credit rather than from a smooth gradient, and the boxes overlap enough that no single cut-off separates the three groups cleanly."),
W.fig(FIG / "F3_engagement.png", 16.0)
W.cap("Figure F3  Median weekly clicks by outcome in Dataset B, with interquartile bands. The trajectories separate after the first month, not at entry."),
W.p("Dataset B tells a different story. Weekly click volume is almost identical across outcomes in the first weeks and separates only after the first month, which is the empirical case for a day-30 horizon rather than a day-7 one: early engagement is not yet a signal, and late engagement is almost a post-mortem. The band overlap is wide at every week, so engagement alone will not carry a model; it contributes at the margin."),
W.h2("6.2  Discrimination"),
W.tbl(metrics_table(), widths=[2.6, 2.6, 3.0, 3.0, 3.4, 3.0, 3.0, 3.0], font=7.6)
W.cap("Table 5  Discrimination and calibration by cohort, horizon and model family (mean over two repeated five-fold runs)."),
W.fig(FIG / "F4_discrimination.png", 16.5)
W.cap("Figure F4  ROC and PR curves at the end-of-term horizon. The models clear the base rate by a wide margin in Dataset A and by a narrower one at entry in Dataset B."),
W.p("Dataset A is the easier problem, and it is worth saying why rather than pretending otherwise. Once the semester-1 record enters, the models reach AUC 0.93 (HistGB 0.929 early, 0.934 end; logistic 0.912 and 0.934). At entry alone they reach 0.84, well above the 0.70 we expected. The reason is visible in the single-variable checks: age at enrolment alone reaches 0.68, tuition-fee status 0.65 inverted, scholarship status 0.64, application mode 0.63; the combination is strong even before any teaching happens. That is a finding about this institution, not a universal law."),
W.p("Dataset B behaves as the hypothesis expected. At entry, AUC is 0.67 — below the 0.70 line. At day 30 it is 0.84, inside the 0.78–0.85 band, and by day 90 it is 0.91. The three model families sit within 0.01–0.03 of each other at every horizon, which is the honest result: on tabular data of this size, the choice of classifier matters less than what information is admitted and when."),
W.p("PR-AUC tracks the same ordering and is the more useful number at these prevalence levels: 0.812 at entry in Dataset A rising to 0.929 at end of term; 0.686 rising to 0.934 in Dataset B. The baseline PR-AUC equals the adverse rate, which is why the baseline row is included."),
W.p(f"Dataset C, used only as a consistency check, reproduces the same ordering at a different level of education. With demographic and family variables only, the model reaches AUC {CC['demographics_only']['auc']:.3f} (Brier {CC['demographics_only']['brier']:.3f}); adding the first-period grade raises it to {CC['demographics_plus_G1']['auc']:.3f} (Brier {CC['demographics_plus_G1']['brier']:.3f}), and the first-period grade alone gives {CC['G1_alone']['auc']:.3f}. Across {CC['n']:,} school records, of which {CC['adverse']} are adverse, that is the pattern the project predicted: demographics weak, early assessment strong once it exists. It is consistency, not evidence about universities — the outcome is a school grade and the students are younger — which is exactly why C stays outside the transfer test."),
W.h2("6.3  Calibration"),
W.fig(FIG / "F5_calibration.png", 16.5)
W.cap("Figure F5  Reliability diagrams for HistGB at the early and end-of-term horizons. Points near the diagonal are well calibrated; the early-horizon curve in Dataset B sits below it."),
W.p("Ranking and calibration are different achievements, and this project has both and only one of them comfortably. In Dataset A the reliability curve hugs the diagonal at both horizons (Brier 0.091 early, 0.086 end). In Dataset B the early model is systematically over-confident at the top of the range — predicted risks above 0.9 occur more often than adverse outcomes do — with a Brier score of 0.159, improving to 0.116 by day 90. An institution that sets a threshold on predicted risk would over-alert in Dataset B unless the probabilities were recalibrated first. This matters more than a third decimal place of AUC."),
W.p("The shape also explains the alert results that follow. The predicted-risk distribution is bimodal: a large group near zero and a large group near one, separated by a thin middle. That is what a strong credit-accumulation signal looks like on tabular data, and it is why small alert budgets behave almost like a rule."),
W.h2("6.4  Transfer"),
W.tbl(transfer_table(), widths=[2.4, 2.4, 2.8, 2.8, 3.4, 2.8, 3.4], font=8)
W.cap("Table 6  Transfer between cohorts on the three aligned constructs, before and after intercept-only prior shift. Within-cohort rows use the same constructs for comparison."),
W.fig(FIG / "F6_transfer.png", 11.5)
W.cap("Figure F6  AUC matrix for within-cohort and cross-cohort application of the three-construct model."),
W.p("Transfer is directional, and that is the main result of SQ2. A model trained on the Portuguese campus cohort and applied to the UK distance-learning cohort falls from 0.815 within-cohort to 0.684 — a loss of 0.131, above the 0.10 threshold in H2. A model trained on the UK cohort and applied to Portugal reaches 0.801, which is higher than its own within-cohort benchmark of 0.705. The large, heterogeneous distance-learning cohort generalises outward; the small campus cohort does not."),
W.p("Prior-shift recalibration does not change AUC at all, and cannot: an intercept shift is monotone, so it reorders nothing. What it changes is calibration. Brier falls from 0.239 to 0.236 for A→B and from 0.197 to 0.179 for B→A, and mean predicted risk moves to the target prevalence. H2's expectation that intercept recalibration would recover roughly half of the AUC loss is therefore rejected on the mechanism, not on the size: the loss is a ranking loss, and only a change of coefficients or features can recover it."),
W.p("The sensitivity analysis is the more interesting result. Adding the fourth construct at day 30 destroys the transfer: A→B falls to 0.319, worse than chance, because 'share of assessment weight completed' means something different at day 30 in a distance-learning module (about 5% of the weight) and across a campus semester (about 80% of the units). At day 90 the same construct gives 0.578 for A→B and 0.886 for B→A — still asymmetric. A construct that looks poolable on paper is not poolable at a common horizon, and forcing it in produces a model that ranks students backwards. We report it rather than hide it, because it is exactly the failure mode the transfer literature warns about."),
W.h2("6.5  Utility at an alert budget"),
W.fig(FIG / "F7_alert_budget.png", 16.5)
W.cap("Figure F7  Recall and precision at 5%, 10% and 20% alert budgets (HistGB, end-of-term horizon)."),
W.p("At a 10% alert budget the end-of-term model captures 25.5% of all adverse cases in Dataset A at precision 1.00, and 18.9% in Dataset B at precision 0.995 (early horizon 0.189 and 0.995). At 20% the recall rises to 50.7% in A and 37.8% in B. The precision is close to one because the top of the ranking is dominated by a genuinely deterministic group: in Dataset B, 4,452 student-records (13.7%) show no clicks and no assessments by day 30, and 96.8% of them are adverse; in Dataset A, 647 students (17.8%) approved no semester-1 units, and 88.1% of them dropped out."),
W.p("That is an operational insight and a ceiling at the same time. An institution does not need a model to identify a student who has stopped attending entirely; it needs one to rank the students who are still present but at risk. The model's added value is therefore in the 20–40% band, not at the very top, and any claim that a 5% list is 'model-driven' should be read as a claim about a rule."),
W.p("Whether outreach would improve outcomes is a separate study. The model estimates risk; it does not estimate the effect of contacting a student, and we make no causal claim."),
W.h2("6.6  Subgroup behaviour"),
W.tbl(subgroup_table(), widths=[2.4, 5.0, 2.6, 2.6, 3.4], font=8)
W.cap("Table 7  Subgroup AUC and recall at a 10% alert budget, end-of-term model."),
W.fig(FIG / "F8_subgroups.png", 16.5)
W.cap("Figure F8  Subgroup AUC in both cohorts. Points to the right of 0.5 are better than chance; the spread is what matters."),
W.p("Discrimination is stable across subgroups (AUC 0.91–0.96 in Dataset A, 0.90–0.92 in Dataset B), so the model does not fail for any group. Capture rates are another matter. In Dataset A the 10% list reaches 32.8% of adverse cases among women and 17.8% among men; 32.4% among students with fees up to date and 10.7% among those without. In Dataset B the gap is smaller (19.4% versus 18.6% by gender; 16.1% among students with a declared disability versus 19.3% without). A single global threshold therefore allocates attention unevenly. Fairness in education is usually discussed as a mitigation problem (Kizilcec and Lee, 2022); at this scale our contribution is measurement, and claims about mitigation would be unsupported."),
W.h2("6.7  What the hypotheses survived"),
W.p("H1 — supported in Dataset B, exceeded in Dataset A. Entry AUC in B is 0.672 (below 0.70); day-30 AUC is 0.843 (inside 0.78–0.85). In A the semester-1 model reaches 0.929, far above the band, and even entry reaches 0.841. The expectation was calibrated on the distance-learning cohort and was too conservative for the campus cohort."),
W.p("H2 — partly supported, and rejected on mechanism. The A→B loss of 0.131 clears the 0.10 threshold, but B→A improves by 0.096, so 'transfer costs' is not symmetric. Intercept-only recalibration changes calibration (Brier −0.003 and −0.018) and leaves AUC untouched; it cannot recover a ranking loss."),
W.p("H3 — narrowly supported. In Dataset B at day 30, assessment-only features reach AUC 0.795 and adding click features raises it to 0.828, a gain of 0.033, just above the 0.03 threshold. Engagement does not substitute for assessment: without assessment features the clickstream alone is far weaker. The gain is real and marginal, which is the honest description."),
W.page(),

# ---------------- 7 deliverables ----------------
W.h1("7  Project deliverables and incomplete work"),
W.p("What is complete and what is not is stated here rather than discovered by a reader. Table 8 lists the deliverables required at submission and their state."),
W.tbl(deliverables_table(), widths=[7.0, 4.6, 7.4], font=8.2)
W.cap("Table 8  Deliverables and their status at submission."),
W.p("Complete: the analysis, the archive, this report, the deck, and the collaborative forum record — one team thread plus six individual threads, each member posting under their own name with screenshots of the data audit, the notebook runs, the figures, the meetings and the submission receipts. The forum is evidence of episodes rather than a narrative of them, which is why it was built while the work happened and not reconstructed afterwards. Each member's individual storytelling video is produced by that member and submitted at their own link; it is not a team artefact and cannot be submitted by someone else."),
W.p("Incomplete, and honestly so: the deployment question. We estimate risk; we do not estimate the effect of an intervention, and we have no data that would let us. A second incomplete item is the fourth transfer construct. It is measured in both cohorts but not at a common horizon, so the three-construct result is the defensible one and the four-construct sensitivity is reported as a negative finding. Third, Dataset A's cleaning was done by its donors; we can check ranges and invariants but cannot audit decisions we did not make."),
W.page(),

# ---------------- 8 discussion ----------------
W.h1("8  Discussion and limitations"),
W.p("Three things are worth carrying away. The first is that the horizon, not the algorithm, is the design decision. In Dataset B the same three model families move from AUC 0.67 at entry to 0.84 at day 30 to 0.91 at day 90, and the differences between families at any one horizon are within a few hundredths. Anyone choosing between random forests and gradient boosting while ignoring what information is admitted at prediction time is optimising the wrong knob."),
W.p("The second is that transfer is directional. A model trained on 32,593 heterogeneous distance-learning records generalised to a 3,630-record campus cohort better than its own within-cohort benchmark, while the reverse lost 0.131 AUC. The asymmetry is not a curiosity: it says that the value of a model depends on the diversity of the population it was trained on, and that a small single-institution model should not be exported without evidence."),
W.p("The third is that calibration is not optional. Dataset B's early model is over-confident at the top of the range; an institution that sets a 0.9 threshold would contact far fewer students than it expects. Recalibration fixes the probabilities but cannot fix the ranking, and the report keeps those two claims apart."),
W.p("Limitations. (1) Dataset A is one institution and its outcomes are three-way, so our binary task excludes 794 censored students; the reported AUC is about Dropout versus Graduate, not about all enrolled students. (2) Dataset B's unit is a student-module-presentation, so a student appears more than once; grouped cross-validation prevents identity leakage but cannot make the records independent. (3) The day-30 and semester-1 horizons are not equivalent, and we do not pool them. (4) The fourth construct fails at a common horizon; we report the failure rather than repair it with a proxy that would not survive review. (5) The alert-budget analysis is a ranking exercise, not a causal one; whether contact changes outcomes is untested. (6) Dataset C is a consistency check, not evidence about universities. (7) Our subgroup analysis is descriptive; we measure gaps and do not claim to have mitigated them."),
W.p("What would change our mind: a prospective trial in which the alert list is randomised, a cohort with a genuinely common early-assessment horizon across both institutions, and a calibration study conducted without knowing the target prevalence. None of those is in this project, and the report does not pretend otherwise."),
W.page(),

# ---------------- 9 division ----------------
W.h1("9  Project division of work"),
W.p("Table 9 records who did what. It is the same division used in Work Plan 02 and in the presentation, repeated here so the report can be read without the earlier documents."),
W.tbl(division_table(), widths=[2.6, 2.0, 3.3, 6.2, 4.9], font=7.4)
W.cap("Table 9  Team roles, division of work and specific contributions."),
W.p("One decision was taken collectively rather than delegated: the choice of the binary outcome and the exclusion of the 794 Enrolled students in Dataset A. It changes every number in Section 6, and no single member should own it. The audit memo records the alternatives considered — treating Enrolled as negative, predicting three classes, or dropping them — and why exclusion was chosen."),
W.page(),

# ---------------- 10 individual ----------------
W.h1("10  Individual contributions – storytelling with data"),
W.p("Each member writes their own contribution and the five design questions for the figure they own. The figures are the ones in Section 6; the questions are Cairo's (2016) four qualities plus the design-guideline question the brief asks for."),

def person(name, sid, role, fig, contrib, learning, cairo):
    W.h2(f"10.{person.n}  {name} ({sid}) — {role}")
    W.p("Contribution. " + contrib)
    W.p("Learning. " + learning)
    W.p(f"Storytelling with data: Figure {fig}.")
    W.p("01 Design guidelines. " + cairo[0])
    W.p("02 Truthful. " + cairo[1])
    W.p("03 Functional. " + cairo[2])
    W.p("04 Beautiful. " + cairo[3])
    W.p("05 Insightful. " + cairo[4])
    return []
person.n = 0

def add_person(*a):
    person.n += 1
    BLOCKS.extend(person(*a))

add_person("WANG Letong", "MC643595", "Team coordinator and project tracker", "F7",
 "I chaired the five planning meetings and kept the schedule, the milestone board and the risk log. My specific work was the gate discipline: I set the four dates, checked the deliverable against each gate, and escalated when a gate was missed. At G3 I froze the results, which meant refusing three late ideas that would have changed the tables after the report had started. I also built the alert-budget view in F7 with CHEN Nuo, because the question 'what does a 10% list actually buy us' is a management question before it is a modelling one.",
 "I learned that a schedule is only real when it can say no. Earlier group projects had timelines that were decoration; this one had dates that stopped work. I also learned to read an AUC curve well enough to challenge a claim, which is not something I expected a coordinator to need.",
 ["F7 uses one chart type for one decision: two bars per alert budget, recall and precision, with the budget on the x-axis and the same scale on both panels. The legend is direct, the values are labelled, and there is no third dimension or colour-only encoding.",
  "The numbers come from out-of-fold predictions, not from a model fitted on the same rows it is scored on. The y-axis starts at zero and the sample size sits in the title, so a reader can see that 10% of Dataset A is 363 students, not a fraction of an abstract population.",
  "The figure answers the question an institution actually asks: if we can contact one in ten students, how many adverse cases do we reach? Recall and precision are shown together because either alone misleads; a high-recall list can be useless if it flags everyone.",
  "Two colours, one per measure, consistent with F4 and F6; the same pair is reused across the report so the reader learns it once. Labels sit above the bars rather than inside them, which keeps the bars readable at small values.",
  "The insight is uncomfortable: at small budgets the list is dominated by students with no engagement at all, so precision near 1.00 is a rule, not a model. The value of the ranking appears at 20% and beyond, and the figure makes that visible rather than hiding it."])

add_person("LIU Qiyuan", "MC643785", "Team scribe and team liaison", "F3",
 "I recorded every meeting, kept the decision and change log, and maintained the shared repository so that a file had one home and one name. I was the liaison with the instructor: I sent the questions we could not answer ourselves and brought the answers back into the minutes. My analytical contribution is F3, the engagement trajectory, which I built from the 10.6 million click records after CHEN Nuo had built the aggregation; I checked that the weekly medians were computed on student-records rather than on raw clicks, which changes the shape of the curve.",
 "I learned why a change log is not bureaucracy: when three people edit a feature list, the only way to know which version produced which numbers is to write it down at the time. I also learned that a click is not a student. The first version of F3 counted clicks; the second counted clicks per student-record, and the two curves told different stories.",
 ["F3 is a line chart with an interquartile band, because the claim is about a trend and its spread, not about two points. Week is the unit on the x-axis, day 30 and day 90 are marked once, and the band is a transparency rather than a second colour.",
  "The median is used because click distributions are heavily skewed; an average would be pulled by a small number of very active students. The band shows that the spread overlaps at every week, which is the honest part of the claim.",
  "A reader can see where the trajectories separate and decide whether a day-7 or day-30 horizon is defensible. The figure does not claim engagement predicts on its own; it shows when the difference appears.",
  "Two colours, one per outcome, the same pair used in F2 and F7. The shaded band is the same hue at low alpha, so the legend needs only two entries and the chart does not compete with its own annotation.",
  "The insight is that early engagement is not yet a signal and late engagement is nearly a post-mortem; the useful window is the middle. That is why the project's operational horizon is day 30."])

add_person("MU Jinghan", "MC644501", "Project analyst", "F6",
 "I refined the three sub-questions into operational definitions and built the harmonised feature space: age banded to the three OULAD bands, gender mapped, grades z-scored within cohort. I ran the transfer tests in both directions, the prior-shift recalibration and the four-construct sensitivity. The sensitivity is mine: when the fourth construct was forced in at day 30, A→B fell to 0.319 and I re-ran it at day 90 to show that the horizon, not the construct, was the problem. I also ran the subgroup AUC and recall table.",
 "I learned the difference between a variable being measurable in two datasets and being comparable between them. On paper 'assessment weight completed' exists in both; at day 30 it means 5% of a module's weight in one cohort and most of a semester in the other, and the model ranks students backwards. I also learned that recalibration cannot fix a ranking loss, which contradicted our own hypothesis and had to be written down as a rejection.",
 ["F6 is a 2×2 heatmap because the claim is a matrix, not a list: four cells, train on one cohort, test on the other, with the within-cohort diagonal as the benchmark. The diagonal is what makes the off-diagonal readable.",
  "The cells carry numbers to three decimals, the colour scale is anchored at 0.4 to 0.9 rather than at the data minimum, and the sample sizes are in the table beside it (Table 6), so no cell is a surprise of scale.",
  "A reader can see direction in one glance: the bottom-left cell is darker than the top-right, which is the whole finding. The figure is not asked to carry the recalibration story; Table 6 does that.",
  "One sequential palette from pale to dark red, no rainbow, and labels in white only where contrast allows. The matrix is square so the eye compares cells rather than areas.",
  "The insight is that transfer is directional and that the large heterogeneous cohort generalises outward. A single-institution model is not a portable object, and the figure says so without a sentence."])

add_person("CHEN Nuo", "MC642872", "Project developer", "F4",
 "I own the repository and the pipeline. I built the audit script, the feature builder for both cohorts, the modelling script with repeated grouped cross-validation, and the figure scripts that regenerate every chart from the raw files. My specific contribution to the argument is the discipline in the pipeline: preprocessing is fitted inside each training fold, cross-validation groups by student in OULAD, and every run writes its metrics to CSV so a table in this report can be traced to a file. I also ran the single-variable checks that explain why Dataset A is easier than we expected.",
 "I learned that most of the work is preventing leakage, not fitting models. The first version of the feature table used enrolment-wide statistics and produced a flattering AUC; the grouped split and the in-fold preprocessing removed the flattery and left a number I can defend. I also learned to write code for a reader who is not me: fixed seeds, one entry point, and outputs that fail loudly when a column is missing.",
 ["F4 is a 2×2 panel: ROC and PR, one column per cohort, because the two metrics answer different questions and the two cohorts behave differently. The diagonal is drawn on ROC, the base rate on PR, and every curve carries its AUC in the legend.",
  "The curves are out-of-fold, so no point on them was scored by a model that had seen that student. The base rate line makes the PR panel honest: a curve that starts at the prevalence has not improved on doing nothing.",
  "The figure lets a reader compare model families without a table, and see that the families converge at the same horizon. It also shows where the base rate sits, which is the comparison that matters.",
  "Three colours, direct labels instead of a separate legend box where possible, no gridlines behind the curves, and the same axis ranges in both columns so the eye can compare.",
  "The insight is that the classifier is not the lever; the information and the horizon are. On this data the three families are within a few hundredths of each other at every horizon."])

add_person("WANG Yueyang", "MC643435", "Quality reviewer", "F5",
 "I reviewed the data quality and the reproducibility of every table: missingness, duplicate keys, range checks, and whether a figure could be regenerated from a clean folder. I checked the citations and the APA list, and I ran the calibration review that produced F5. When the reliability curve for Dataset B sat below the diagonal, I asked for the Brier score to be reported next to every AUC rather than in an appendix, which changed the emphasis of Section 6.3.",
 "I learned that a model can rank well and still be wrong about probabilities, and that the difference matters as soon as someone sets a threshold. I also learned to review code by re-running it rather than by reading it: two figures had a hard-coded path that worked only on the developer's machine.",
 ["F5 is a reliability diagram: predicted risk on the x-axis, observed rate on the y-axis, the diagonal drawn as the reference, ten equal-count bins and the Brier score in the legend. One panel per cohort, two horizons per panel.",
  "Equal-count bins avoid the empty-bin problem at the extremes, and bins with fewer than 30 records are dropped rather than drawn. The diagonal is the claim; every point is the evidence.",
  "A reader can see over-confidence at the top of the early Dataset B curve and decide whether a threshold is safe. The figure does not need the AUC to make its point, which is why it stands beside it.",
  "Grey diagonal, two colours for two horizons, markers small enough to show the shape, and the Brier score printed in the legend rather than in a caption the eye has to leave the chart to read.",
  "The insight is that the early Dataset B model over-alerts at high thresholds, and recalibration is a prerequisite for deployment, not a polish step."])

add_person("CHEN Yu", "MC644339", "Team reporter", "F1 and F2",
 "I integrated the sections into one voice and built the deck from the same numbers as the report, which meant maintaining a single results table rather than two. I wrote the narrative around F1 and F2: why the outcome mix makes accuracy the wrong metric, and why the credit gap is visible before the second semester. I also coordinated the final read-through and the submission checklist, and I kept the page count inside the fifty-page limit by cutting an appendix rather than a caveat.",
 "I learned that a report is an argument, not a container for results. The first draft had every table and no claim; the second draft had a claim per section and moved the tables to support it. I also learned that the person who writes the deck reads the numbers more carefully than anyone, because a slide cannot hide behind a paragraph.",
 ["F1 is a stacked horizontal bar per cohort, with counts and shares inside the segments. The claim is composition, so the chart shows parts of a whole; the numbers are printed so a reader does not estimate them from length.",
  "The segment widths are proportional to the counts and the counts are printed beside the percentages. The 794 censored 'Enrolled' students are visible rather than merged into a negative class, which is the truthfulness issue the report discusses.",
  "A reader can see in one glance why a majority-class model is right half the time in Dataset A and four times in five in Dataset C, which is the reason the report does not lead with accuracy.",
  "Three colours with a consistent meaning across F1, F2 and F7, white segment borders for separation, and no legend because the labels are inside the bars.",
  "The insight is that adverse outcomes are a minority and the censored middle is large; both facts shape every metric choice that follows."])

W.page()

# ---------------- 11 learning ----------------
W.h1("11  Team learning and individual reflection"),
W.h2("11.1  What the team learned together"),
W.p("Four lessons belong to the group rather than to any member. The first is that a shared schema is a negotiation, not a merge: the three datasets agree on age, gender and grades and almost nothing else, and deciding that 'early assessment performance' would be z-scored within cohort was a choice about meaning, not a step in a pipeline. The second is that a leakage check is cheap and a leaked result is expensive; the first pooled model looked excellent and had to be thrown away. The third is that the last week is for writing only if the results are frozen, which is why the third gate existed. The fourth is that six people can hold one argument if the numbers live in one file."),
W.p("The project also taught us something about the course brief itself. The storytelling requirement was not decoration at the end of an analysis; forcing each figure to answer 'what is the claim, and what would make it false' changed three of the eight figures. F7 lost its second y-axis, F3 gained an interquartile band, and F6 became a matrix instead of a table with a colour column."),
W.h2("11.2  Individual reflections"),
W.p("Each member's reflection appears with their contribution in Section 10, in their own voice, because a reflection written by the group is not a reflection. The short version is that the coordinator learned that a schedule has to be able to say no; the scribe learned that a click is not a student; the analyst learned that measurable is not the same as comparable; the developer learned that the work is preventing leakage; the reviewer learned that ranking well and being right about probabilities are different achievements; and the reporter learned that a report is an argument rather than a container."),
W.p("What we would do differently: start the forum record in week one rather than week six, because the brief asks for evidence of the process and reconstructing it afterwards is both slower and less honest; and run one dry submission to the Class C site in week three, because the site, not the main UMMoodle, is the one that counts."),
W.page(),

# ---------------- 12 README ----------------
W.h1("12  Repository guide"),
W.p("The archive contains the code, the derived outputs, the figures and this report. Raw data are not included; the download instructions below reproduce them exactly."),
W.p("Structure: `data/raw/` (inputs, gitignored); `src/` (pw1 audit, wp2 features, wp3 describe, wp4 models, wp5 transfer, wp6 figures, build_report); `output/` (metrics, predictions, statistics as CSV and JSON); `figures/` (eight PNGs at 300 dpi); `report/` (this document, DOCX and PDF)."),
W.p("Reproduce: (1) download Dataset A from the UCI repository (id 697), Dataset B from the UCI mirror of OULAD (id 349, or the official release), and Dataset C from UCI id 320, both subject files; (2) `python3 src/wp1_audit.py`, then `wp2_features.py`, `wp3_describe.py`, `wp4_models.py A`, `wp4_models.py B`, `wp5_transfer.py`, `wp6_figures.py`; (3) `python3 src/build_report.py` writes the report. Runtime is about twelve minutes on a laptop; the longest step is Dataset B's 10.6 million click aggregation."),
W.p("Requirements: Python 3.11 or later, pandas, NumPy, scikit-learn, matplotlib, seaborn, python-docx, reportlab. Seeds are fixed in `src/common.py`; a run is deterministic given the same inputs."),
W.p("Data notes: Dataset A's target is three-way and we exclude the 794 censored students for the binary task; Dataset B's unit is a student-module-presentation and cross-validation groups by student; Dataset C is used only for the consistency check, not for modelling."),
W.page(),

# ---------------- appendix ----------------
W.h1("Appendix A  Audit summary"),
W.tbl([["Check", "Dataset A", "Dataset B", "Dataset C"],
     ["Rows", "4,424", "32,593", "1,044"],
     ["Columns", "37", "—", "33"],
     ["Missing cells", "0", "0 in used fields", "0"],
     ["Duplicate keys", "0", "0", "0"],
     ["Adverse rate", "32.1% (Dropout)", "52.8% (Withdrawn or Fail)", "22.0% (G3 < 10)"],
     ["Population", "one Portuguese institution, 2008–2019", "22 module-presentations, 7 presentations", "two Portuguese schools, 2005–2006"],
     ["Modelling unit", "student", "student-module-presentation", "subject record"]],
     widths=[4.4, 5.4, 5.4, 4.4], font=8)
W.cap("Table A1  Audit checks across the three datasets."),
W.p("Dataset A has no missing values and no duplicate keys; its categories are nominal and its grades are on a 0–20 scale. Dataset B has 32,593 rows across 28,785 distinct students, which is why grouping matters: 3,808 students appear more than once. Its 22 module-presentations span seven presentation codes, and its click table holds 10.6 million events. Dataset C's two subject files (mathematics 395, Portuguese 649) share 33 columns and no missing values; 230 records fall below the pass mark of 10."),
W.h1("Appendix B  Supplementary tables"),
W.p("Table B1 reports the four-construct sensitivity: the same three-construct model with 'assessment weight completed' added, at day 30 and day 90. Table B2 reports the alert budgets at 5%, 10% and 20% for both cohorts."),
W.tbl([["Direction", "Construct", "Horizon", "AUC", "Brier"],
     ["A → B", "3 constructs", "semester 1 / day 30", "0.684", "0.236"],
     ["A → B", "+ weight", "day 30", "0.319", "—"],
     ["A → B", "+ weight", "day 90", "0.578", "—"],
     ["B → A", "3 constructs", "day 30 / semester 1", "0.801", "0.179"],
     ["B → A", "+ weight", "day 30", "0.491", "—"],
     ["B → A", "+ weight", "day 90", "0.886", "—"]],
     widths=[3.0, 4.0, 6.4, 3.0, 3.0], font=8)
W.cap("Table B1  Transfer with and without the fourth construct, after prior-shift recalibration."),
W.tbl([["Cohort", "Budget", "Recall", "Precision"],
     ["A (end)", "5%", "0.137", "1.000"], ["A (end)", "10%", "0.255", "1.000"], ["A (end)", "20%", "0.507", "0.992"],
     ["B (early)", "5%", "0.101", "0.998"], ["B (early)", "10%", "0.189", "0.995"], ["B (early)", "20%", "0.372", "0.981"],
     ["B (end)", "5%", "0.104", "0.999"], ["B (end)", "10%", "0.194", "0.993"], ["B (end)", "20%", "0.378", "0.985"]],
     widths=[4.0, 3.0, 3.4, 3.4], font=8)
W.cap("Table B2  Alert budgets by cohort and horizon (HistGB)."),
W.h1("Appendix C  Use of AI tools"),
W.p("This project used an AI assistant (Doubao) as a tool, and this statement records what it did and what it did not do. It drafted and debugged analysis code (audit, feature construction, cross-validation, figure generation); it ran that code on the downloaded public datasets and produced the tables and figures in this report; and it drafted sections of the report text for the team to review, edit and own. It did not choose the research question, define the constructs, decide the exclusion of censored students, or invent any number: every value in Section 6 is read from a file in `output/` produced by a script in `src/`. The team is responsible for the content and can reproduce every table and figure from the raw downloads. Where the assistant's first output was wrong — a pooled feature table that leaked, a figure path that only worked on one machine — the error and the correction are recorded in the change log rather than removed from history."),
W.h1("References"),
W.p("Cairo, A. (2016). *The truthful art: Data, charts, and maps for communication*. New Riders."),
W.p("Cairo, A. (2019). *How charts lie: Getting smarter about visual information*. W. W. Norton."),
W.p("Cortez, P. (2008). *Student performance* [Data set]. UCI Machine Learning Repository."),
W.p("Ifenthaler, D., & Yau, J. Y.-K. (2020). Utilising learning analytics to support study success in higher education: A systematic review. *Educational Technology Research and Development, 68*(4), 1961–1990."),
W.p("Kirk, A. (2019). *Data visualisation: A handbook for data driven design* (2nd ed.). SAGE."),
W.p("Kizilcec, R. F., & Lee, H. (2022). Algorithmic fairness in education. In *The ethics of artificial intelligence in education* (pp. 174–202). Routledge."),
W.p("Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017). Open University Learning Analytics dataset. *Scientific Data, 4*, 170171."),
W.p("Provost, F., & Fawcett, T. (2013). *Data science for business*. O'Reilly Media."),
W.p("Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2021). *Predict students' dropout and academic success* [Data set]. UCI Machine Learning Repository."),
W.p("Realinho, V., Machado, J., Baptista, L., & Martins, M. V. (2022). Predicting student dropout and academic success. *Data, 7*(11), 146."),
W.p("Romero, C., & Ventura, S. (2020). Educational data mining and learning analytics: An updated survey. *WIREs Data Mining and Knowledge Discovery, 10*(3), e1355."),
W.p("Suresh, H., & Guttag, J. (2019). A framework for understanding unintended consequences of machine learning. arXiv:1901.10002."),
W.p("Tinto, V. (1975). Dropout from higher education: A theoretical synthesis of recent research. *Review of Educational Research, 45*(1), 89–125."),

# ============ renderers ============
def render_docx(path):
    from docx import Document
    from docx.shared import Pt, Cm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.1)
    sec.top_margin = Cm(1.9); sec.bottom_margin = Cm(1.9)
    st = doc.styles["Normal"]
    st.font.name = "Calibri"; st.font.size = Pt(10)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    st.paragraph_format.space_after = Pt(0)
    st.paragraph_format.line_spacing = 1.42

    # footer page number
    p = sec.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("CISC7204 Class C  Team 01  |  ")
    run.font.size = Pt(8); run.font.color.rgb = RGBColor(0x8a, 0x8a, 0x8a)
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r"); t = OxmlElement("w:t"); t.text = "1"; r.append(t); fld.append(r)
    p._p.append(fld)

    for b in BLOCKS:
        k = b[0]
        if k == "title":
            for _ in range(3): doc.add_paragraph()
            q = doc.add_paragraph(); r = q.add_run(b[1])
            r.font.size = Pt(11); r.font.color.rgb = RGBColor(0x9b, 0x9b, 0x9b); r.font.name = "Calibri"
            q.paragraph_format.space_after = Pt(6)
            for s in b[2].split("\n"):
                q = doc.add_paragraph(); r = q.add_run(s)
                r.font.size = Pt(26); r.bold = True; r.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
                r.font.name = "Calibri Light"
                q.paragraph_format.space_after = Pt(2)
        elif k == "sub":
            for s in b[1].split("\n"):
                q = doc.add_paragraph(); r = q.add_run(s)
                r.font.size = Pt(13); r.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
                q.paragraph_format.space_before = Pt(10); q.paragraph_format.space_after = Pt(0)
        elif k == "meta":
            doc.add_paragraph()
            for line in b[1]:
                q = doc.add_paragraph(); r = q.add_run(line)
                r.font.size = Pt(10); r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
                q.paragraph_format.space_after = Pt(2)
        elif k == "note":
            for s in b[1]:
                q = doc.add_paragraph(); r = q.add_run(s); r.italic = True
                r.font.size = Pt(8.5); r.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
        elif k == "photo":
            q = doc.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            q.paragraph_format.space_before = Pt(18)
            q.add_run().add_picture(b[1], width=Cm(13.0))
        elif k == "h1":
            q = doc.add_paragraph(); r = q.add_run(b[1])
            r.font.size = Pt(15); r.bold = True; r.font.color.rgb = RGBColor(0x11, 0x11, 0x11)
            r.font.name = "Calibri Light"
            q.paragraph_format.space_before = Pt(16); q.paragraph_format.space_after = Pt(7)
            q.paragraph_format.keep_with_next = True
        elif k == "h2":
            q = doc.add_paragraph(); r = q.add_run(b[1])
            r.font.size = Pt(11.5); r.bold = True; r.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
            q.paragraph_format.space_before = Pt(11); q.paragraph_format.space_after = Pt(4)
            q.paragraph_format.keep_with_next = True
        elif k == "p":
            q = doc.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            parts = b[1].split("*")
            for i, s in enumerate(parts):
                if not s: continue
                r = q.add_run(s); r.font.size = Pt(10)
                if i % 2: r.italic = True
            q.paragraph_format.space_after = Pt(6)
        elif k == "tag":
            q = doc.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = q.add_run(b[1].upper()); r.bold = True; r.font.size = Pt(8.5)
            r.font.color.rgb = RGBColor(0x8a, 0x8a, 0x8a)
            q.paragraph_format.space_before = Pt(12); q.paragraph_format.space_after = Pt(2)
        elif k == "cap":
            q = doc.add_paragraph(); r = q.add_run(b[1])
            r.font.size = Pt(8.5); r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
            q.paragraph_format.space_after = Pt(9)
        elif k == "fig":
            q = doc.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            q.paragraph_format.space_before = Pt(10); q.paragraph_format.space_after = Pt(4)
            q.paragraph_format.keep_with_next = True
            q.add_run().add_picture(b[1], width=Cm(b[2]))
        elif k == "table":
            rows, widths, fs = b[1], b[2], b[3]
            tw = sum(widths); sc = 16.7 / tw if tw > 16.7 else 1.0
            widths = [w * sc for w in widths]
            tb = doc.add_table(rows=len(rows), cols=len(rows[0]))
            tb.style = "Table Grid"; tb.alignment = WD_TABLE_ALIGNMENT.CENTER
            tb.autofit = False
            for i, row in enumerate(rows):
                for j, val in enumerate(row):
                    cell = tb.cell(i, j); cell.width = Cm(widths[j])
                    cell.paragraphs[0].paragraph_format.space_after = Pt(1)
                    cell.paragraphs[0].paragraph_format.line_spacing = 1.0
                    r = cell.paragraphs[0].add_run(str(val)); r.font.size = Pt(fs)
                    if i == 0:
                        r.bold = True
                        shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), "EFEFEF")
                        cell._tc.get_or_add_tcPr().append(shd)
            # tidy borders
            for i, row in enumerate(rows):
                for j, _ in enumerate(row):
                    tcPr = tb.cell(i, j)._tc.get_or_add_tcPr()
                    borders = OxmlElement("w:tcBorders")
                    for edge in ("top", "left", "bottom", "right"):
                        el = OxmlElement(f"w:{edge}")
                        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "4")
                        el.set(qn("w:color"), "BFBFBF")
                        borders.append(el)
                    tcPr.append(borders)
            doc.add_paragraph().paragraph_format.space_after = Pt(2)
        elif k == "page":
            pb = doc.add_paragraph(); pb.add_run().add_break(WD_BREAK.PAGE)
    doc.save(path)
    return path


def render_pdf(path):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image,
                                    Table, TableStyle, PageBreak)
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    reg = "/System/Library/Fonts/Supplemental/Arial.ttf"
    boldp = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
    pdfmetrics.registerFont(TTFont("Body", reg))
    pdfmetrics.registerFont(TTFont("Body-Bold", boldp))
    pdfmetrics.registerFont(TTFont("Body-Italic", "/System/Library/Fonts/Supplemental/Arial Italic.ttf"))
    pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold",
                                  italic="Body-Italic", boldItalic="Body-Bold")

    sty = {
        "p": ParagraphStyle("p", fontName="Body", fontSize=9.4, leading=14.2,
                            alignment=TA_JUSTIFY, spaceAfter=7),
        "h1": ParagraphStyle("h1", fontName="Body-Bold", fontSize=14.5, leading=18,
                             spaceBefore=14, spaceAfter=6),
        "h2": ParagraphStyle("h2", fontName="Body-Bold", fontSize=10.8, leading=14,
                             spaceBefore=9, spaceAfter=3),
        "cap": ParagraphStyle("cap", fontName="Body", fontSize=7.8, leading=10.5,
                              textColor=colors.HexColor("#555555"), spaceAfter=8),
        "title": ParagraphStyle("title", fontName="Body-Bold", fontSize=25, leading=30,
                                spaceAfter=2),
        "sub": ParagraphStyle("sub", fontName="Body", fontSize=12.5, leading=17),
        "meta": ParagraphStyle("meta", fontName="Body", fontSize=9.4, leading=13.5,
                               textColor=colors.HexColor("#666666")),
        "kicker": ParagraphStyle("kicker", fontName="Body", fontSize=9,
                                 textColor=colors.HexColor("#999999"), spaceAfter=8),
        "cell": ParagraphStyle("cell", fontName="Body", fontSize=7.6, leading=9.6),
        "cellb": ParagraphStyle("cellb", fontName="Body-Bold", fontSize=7.6, leading=9.6),
    }

    def esc(s):
        return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

    def inline(s):
        parts = s.split("*"); out = ""
        for i, seg in enumerate(parts):
            e = esc(seg)
            out += f"<i>{e}</i>" if i % 2 else e
        return out

    def footer(canv, docu):
        canv.saveState()
        canv.setFont("Body", 7.6); canv.setFillColor(colors.HexColor("#8a8a8a"))
        canv.drawCentredString(A4[0] / 2, 1.25 * cm,
                               f"CISC7204 Class C  Team 01   |   {docu.page}")
        canv.restoreState()

    docu = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=2.0 * cm, rightMargin=2.0 * cm,
                             topMargin=1.8 * cm, bottomMargin=1.9 * cm,
                             title="CISC7204 Class C Team 01 Final Report",
                             author="CHEN Nuo, WANG Letong, LIU Qiyuan, MU Jinghan, WANG Yueyang, CHEN Yu")
    story = []
    for b in BLOCKS:
        k = b[0]
        if k == "title":
            story.append(Paragraph(esc(b[1]), sty["kicker"]))
            for s in b[2].split("\n"):
                story.append(Paragraph(esc(s), sty["title"]))
            story.append(Spacer(1, 6))
        elif k == "sub":
            for s in b[1].split("\n"):
                story.append(Paragraph(esc(s), sty["sub"]))
            story.append(Spacer(1, 16))
        elif k == "meta":
            for line in b[1]:
                story.append(Paragraph(esc(line), sty["meta"]))
        elif k == "note":
            for s in b[1]:
                story.append(Paragraph(f"<i>{esc(s)}</i>", ParagraphStyle(
                    "nt", parent=sty["cap"], fontSize=8, textColor=colors.HexColor("#888888"))))
        elif k == "photo":
            w = 12.6 * cm
            story.append(Spacer(1, 14))
            story.append(Image(b[1], width=w, height=w * IMG_HW.get(b[1], 0.62)))
            story.append(Spacer(1, 4))
        elif k == "h1":
            story.append(Paragraph(esc(b[1]), sty["h1"]))
        elif k == "h2":
            story.append(Paragraph(esc(b[1]), sty["h2"]))
        elif k == "p":
            story.append(Paragraph(inline(b[1]), sty["p"]))
        elif k == "tag":
            story.append(Paragraph(esc(b[1].upper()), ParagraphStyle(
                "tg", parent=sty["kicker"], alignment=TA_CENTER)))
        elif k == "cap":
            story.append(Paragraph(esc(b[1]), sty["cap"]))
        elif k == "fig":
            w = b[2] * cm
            story.append(Image(b[1], width=w, height=w * IMG_HW.get(b[1], 0.6)))
            story.append(Spacer(1, 3))
        elif k == "table":
            rows, widths, fs = b[1], b[2], b[3]
            cs = ParagraphStyle("c", parent=sty["cell"], fontSize=fs, leading=fs + 2)
            cb = ParagraphStyle("cb", parent=sty["cellb"], fontSize=fs, leading=fs + 2)
            data = [[Paragraph(esc(c), cb if i == 0 else cs) for c in row]
                    for i, row in enumerate(rows)]
            tw = sum(widths); sc = 17.0 / tw if tw > 17.0 else 1.0
            t = Table(data, colWidths=[w * sc * cm for w in widths], repeatRows=1)
            t.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BFBFBF")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EFEFEF")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 3.5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 3.5),
                ("TOPPADDING", (0, 0), (-1, -1), 2.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ]))
            story.append(Spacer(1, 6))
            story.append(t)
            story.append(Spacer(1, 4))
        elif k == "page":
            story.append(PageBreak())
    docu.build(story, onFirstPage=footer, onLaterPages=footer)
    return path


def img_ratio(p):
    from PIL import Image as PImage
    with PImage.open(p) as im:
        return im.size[1] / im.size[0]

IMG_HW = {}
def prime_images():
    paths = [b[1] for b in BLOCKS if b[0] == "fig"] + [b[1] for b in BLOCKS if b[0] == "photo"]
    for p in set(paths):
        IMG_HW[p] = img_ratio(p)

prime_images()

def sync_page_note():
    """Two-pass: correct the page count printed on the cover."""
    from pypdf import PdfReader
    global BLOCKS
    path = common.ROOT / "report/CISC7204_Class_C_Team_01_Project_Report.pdf"
    if not path.exists():
        return 0
    n = len(PdfReader(str(path)).pages)
    for i, b in enumerate(BLOCKS):
        if b[0] == "note":
            txt = [s for s in b[1] if s.startswith("Report length")]
            if txt:
                BLOCKS[i] = ("note", ["Group photograph, Class C Team 01.",
                                      f"Report length {n} pages against the 50-page limit, including the cover, "
                                      "all tables, figures and appendices.",
                                      "Code, notebooks and figures: the final project archive (zip) submitted with this report."])
    return n


if __name__ == "__main__":
    out = common.ROOT / "report"; out.mkdir(parents=True, exist_ok=True)
    f = render_pdf(out / "CISC7204_Class_C_Team_01_Project_Report.pdf")
    n = sync_page_note()
    d = render_docx(out / "CISC7204_Class_C_Team_01_Project_Report.docx")
    f = render_pdf(out / "CISC7204_Class_C_Team_01_Project_Report.pdf")
    print("docx", d, d.stat().st_size)
    print("pdf", f, f.stat().st_size, "pages", n)
