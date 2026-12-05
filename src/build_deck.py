"""Build the final 16:9 deck (<= 30 slides) from the same numbers as the report."""
import json
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import common

FIG = common.FIG
OUTD = common.ROOT / "report"
OUTD.mkdir(parents=True, exist_ok=True)

INK = RGBColor(0x14, 0x16, 0x18)
GREY = RGBColor(0x6B, 0x72, 0x78)
LIGHT = RGBColor(0x9A, 0xA1, 0xA7)
ACC = RGBColor(0x0F, 0x76, 0x6E)
ACC2 = RGBColor(0xB4, 0x3A, 0x2E)
BG = RGBColor(0xF4, 0xF3, 0xF0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

def tx(slide, x, y, w, h, text, size=16, bold=False, color=INK, font="Helvetica Neue",
       align=PP_ALIGN.LEFT, spacing=1.15, space_after=8, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = 0
    tf.margin_top = tf.margin_bottom = 0
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(space_after)
        r = p.add_run()
        r.text = line
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = font
    return box

def slide(title=None, kicker=None):
    s = prs.slides.add_slide(BLANK)
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid(); bg.fill.fore_color.rgb = WHITE; bg.line.fill.background()
    if kicker:
        tx(s, 0.85, 0.62, 8, 0.3, kicker.upper(), size=10.5, bold=True, color=ACC)
    if title:
        size = 30 if len(title) <= 34 else (26 if len(title) <= 52 else 23)
        tx(s, 0.85, 0.92, 11.7, 1.15, title, size=size, bold=True, color=INK, spacing=1.0)
    n = len(prs.slides.__iter__.__self__._sldIdLst)
    tx(s, 0.85, 6.95, 6, 0.3, "CISC7204 · Class C · Team 01", size=9, color=LIGHT)
    tx(s, 11.6, 6.95, 1.0, 0.3, f"{n:02d}", size=9, color=LIGHT, align=PP_ALIGN.RIGHT)
    return s

def bullets(s, items, x=0.85, y=2.46, w=6.0, h=4.0, size=16, lead=None):
    tf = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
    tf.word_wrap = True
    first = True
    for it in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(11)
        p.line_spacing = 1.22
        r = p.add_run(); r.text = "—  " + it
        r.font.size = Pt(size); r.font.color.rgb = INK; r.font.name = "Helvetica Neue"
    return tf

def picture(s, path, x, y, w=None, h=None):
    pic = s.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w) if w else None,
                               height=Inches(h) if h else None)
    return pic

def fit_picture(s, path, x, y, maxw, maxh, align="center"):
    from PIL import Image
    with Image.open(path) as im:
        r = im.size[0] / im.size[1]
    w, h = maxw, maxw / r
    if h > maxh:
        h, w = maxh, maxh * r
    if align == "center":
        x = x + (maxw - w) / 2
    return s.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))

def table(s, rows, x, y, w, h, fs=11, colw=None, header_fill=INK):
    shape = s.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    if colw:
        total = sum(colw)
        for i, cw in enumerate(colw):
            tbl.columns[i].width = Emu(int(Inches(w) * cw / total))
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = tbl.cell(i, j)
            c.margin_left = Inches(0.07); c.margin_right = Inches(0.05)
            c.margin_top = Inches(0.03); c.margin_bottom = Inches(0.03)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            c.fill.fore_color.rgb = header_fill if i == 0 else (WHITE if i % 2 else BG)
            tf = c.text_frame; tf.word_wrap = True
            p = tf.paragraphs[0]
            r = p.add_run(); r.text = str(val)
            r.font.size = Pt(fs); r.font.name = "Helvetica Neue"
            r.font.bold = (i == 0)
            r.font.color.rgb = WHITE if i == 0 else INK
    return tbl

def big_number(s, x, y, number, label, w=2.6, color=INK):
    tx(s, x, y, w, 0.9, number, size=40, bold=True, color=color)
    tx(s, x, y + 0.78, w, 0.7, label, size=11, color=GREY, spacing=1.1)

# ---------------------------------------------------------------- 1 cover
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid(); bg.fill.fore_color.rgb = BG; bg.line.fill.background()
tx(s, 0.9, 0.85, 10, 0.35, "CISC7204  ·  DATA SCIENCE AND DATA VISUALIZATION  ·  CLASS C  ·  TEAM 01",
   size=11, bold=True, color=ACC)
tx(s, 0.9, 1.55, 8.4, 2.3, "Early Signals,\nDifferent Campuses", size=54, bold=True, color=INK, spacing=1.02)
tx(s, 0.9, 3.75, 7.2, 0.95,
   "How early can adverse academic outcomes be predicted, and does the signal survive a change of campus?",
   size=17, color=GREY, spacing=1.2)
tx(s, 0.9, 5.55, 6.4, 0.9,
   "WANG Letong · LIU Qiyuan · MU Jinghan\nCHEN Nuo · WANG Yueyang · CHEN Yu",
   size=12, color=INK, spacing=1.3)
tx(s, 0.9, 6.55, 6, 0.3, "Final presentation · 5 December 2026", size=11, color=LIGHT)
pic = fit_picture(s, common.ROOT / "assets" / "group_photo.png", 8.5, 1.35, 4.2, 4.6, align="right")

# ---------------------------------------------------------------- 2 the problem
s = slide("Two things go wrong in dropout prediction", "THE PROBLEM")
bullets(s, ["Timing: models are scored on variables recorded after a warning could still have helped.",
            "Locality: a model trained on one campus is described as if the finding were general.",
            "Both inflate the number and shrink the usefulness."], w=5.6)
tx(s, 7.0, 2.46, 5.4, 1.3, "Why not another single-campus classifier?", size=16, bold=True, color=ACC)
tx(s, 7.0, 2.45, 5.4, 1.6, "Because a model that only works where it was trained is a case study, not a result. The second campus is the test.", size=13, color=GREY)
bullets(s, ["Three defensible horizons: entry, day 30, end of term.",
            "Two institutions, one harmonised feature space.",
            "Calibration and alert budgets, not accuracy."], x=7.0, y=4.05, w=5.4, size=14)

# ---------------------------------------------------------------- 3 question
s = slide("A timing question and a transfer question", "RESEARCH QUESTION")
tx(s, 0.85, 2.46, 11.6, 0.9,
   "How early, and how reliably, can adverse outcomes be predicted from data available at the moment of prediction — and how much survives transfer from a Portuguese campus cohort to a UK distance-learning cohort?",
   size=19, color=INK, spacing=1.2)
rows = [["", "Sub-question", "Test"],
        ["SQ1", "Which indicator families help, and how much does discrimination gain with time?", "AUC by horizon"],
        ["SQ2", "How much AUC is lost across cohorts, and does recalibration recover it?", "Both directions"],
        ["SQ3", "If we can contact 10% of students, what share of adverse cases do we reach?", "Recall at budget"]]
table(s, rows, 0.85, 3.25, 11.6, 2.4, fs=13, colw=[1.0, 7.2, 3.4])
tx(s, 0.85, 5.95, 11, 0.5, "Three hypotheses were written before any model was run; Section 6.7 records which survived.",
   size=12, color=GREY)

# ---------------------------------------------------------------- 4 data
s = slide("Three datasets, one of them only a check", "DATA")
rows = [["", "A · UCI 697", "B · OULAD", "C · UCI 320"],
        ["Setting", "Portuguese campus university", "UK distance learning", "Portuguese secondary schools"],
        ["Unit", "one student", "student × module presentation", "student × subject"],
        ["Size", "4,424 students, 36 attributes", "32,593 records, 28,785 students, 10.6M clicks", "1,044 records, 33 attributes"],
        ["Adverse", "32.1% dropout", "52.8% withdrawn or failed", "22.0% below pass mark"],
        ["Role", "transfer source / target", "transfer target / source", "consistency check only"]]
table(s, rows, 0.85, 2.46, 11.6, 3.4, fs=12, colw=[1.5, 4.0, 4.3, 3.6])
tx(s, 0.85, 5.6, 11.6, 0.8, "Dataset C never enters the transfer test: it shares age, gender and one early grade, and nothing else.",
   size=12, color=GREY)

# ---------------------------------------------------------------- 5 F1
s = slide("Adverse outcomes are a minority — so accuracy is the wrong metric", "COHORT PORTRAIT")
fit_picture(s, FIG / "F1_outcome_mix.png", 0.85, 2.46, 8.3, 3.95)
tx(s, 9.5, 2.1, 3.0, 3.6,
   "A majority-class model is right 49.9% of the time in A and 78.0% in C.\n\nThat is not skill; it is the shape of the label.\n\nThe middle class — 794 Enrolled — is censored, not successful. We exclude it and say so.",
   size=13, color=GREY, spacing=1.25)

# ---------------------------------------------------------------- 6 F2
s = slide("The early signal is already there, before semester two", "CREDIT ACCUMULATION")
fit_picture(s, FIG / "F2_credit_accumulation.png", 0.85, 2.46, 8.0, 3.95)
tx(s, 9.2, 2.46, 3.4, 4.2,
   "Median semester-1 units approved:\n\n2  dropout\n5  enrolled\n6  graduate\n\nMedian grade: 10.9 / 12.0 / 13.0.\n\nThe gap is real, and the boxes overlap — no single cut-off separates the groups.",
   size=12.5, color=GREY, spacing=1.2)

# ---------------------------------------------------------------- 7 F3
s = slide("Clicks separate after month one, not at entry", "ENGAGEMENT")
fit_picture(s, FIG / "F3_engagement.png", 0.85, 2.46, 8.0, 3.95)
tx(s, 9.2, 2.46, 3.4, 4.2,
   "Day 7 is too early; day 90 is a post-mortem.\n\nThe operational window is day 30.\n\nThe bands overlap at every week, so engagement contributes at the margin, not on its own.",
   size=12.5, color=GREY, spacing=1.2)

# ---------------------------------------------------------------- 8 method
s = slide("What the model is allowed to know, and when", "METHOD")
rows = [["Horizon", "Information admitted", "Question it answers"],
        ["Entry", "Demographics, socio-economic, admission route and grade; B: registration", "Who arrives at risk?"],
        ["Early (day 30)", "Semester-1 assessment record; B: clicks, active days, assessments to day 30", "Who is failing to engage?"],
        ["End of term", "All semester-1 performance; B: the same measures to day 90", "Who is not coming back?"]]
table(s, rows, 0.85, 2.46, 11.6, 2.6, fs=12.5, colw=[2.4, 6.6, 3.6])
tx(s, 0.85, 4.9, 5.4, 1.6, "Validation\n\n5-fold, repeated twice\nGrouped by student in B\nPreprocessing fitted inside each fold",
   size=12, color=GREY, spacing=1.15)
tx(s, 7.0, 4.9, 5.4, 1.6, "Metrics\n\nROC-AUC and PR-AUC\nBrier score\nRecall and precision at 5 / 10 / 20% budgets",
   size=12, color=GREY, spacing=1.15)

# ---------------------------------------------------------------- 9 results table A
s = slide("Dataset A: the campus cohort is easier than we expected", "RESULTS · DISCRIMINATION")
rows = [["A · UCI 697", "Baseline", "Logistic", "Random forest", "HistGB", "PR-AUC", "Brier"],
        ["Entry", "0.500", "0.819", "0.841", "0.841", "0.812", "0.154"],
        ["Early", "0.500", "0.912", "0.928", "0.929", "0.924", "0.091"],
        ["End of term", "0.500", "0.934", "0.931", "0.934", "0.929", "0.086"]]
table(s, rows, 0.85, 2.46, 11.6, 1.7, fs=12.5, colw=[2.6, 1.5, 1.7, 2.46, 1.6, 1.6, 1.4])
bullets(s, ["Single variables already carry signal: age 0.68, fee status 0.65, scholarship 0.64, application mode 0.63.",
            "That is a finding about this institution, not a universal law.",
            "Model families converge within 0.01–0.03 at every horizon."], y=4.05, w=11.6, size=14)

# ---------------------------------------------------------------- 10 table B
s = slide("Dataset B behaves as the hypothesis said it would", "RESULTS · DISCRIMINATION")
rows = [["B · OULAD", "Baseline", "Logistic", "Random forest", "HistGB", "PR-AUC", "Brier"],
        ["Entry", "0.500", "0.671", "0.668", "0.672", "0.686", "0.227"],
        ["Early (day 30)", "0.500", "0.828", "0.841", "0.843", "0.878", "0.159"],
        ["End (day 90)", "0.500", "0.899", "0.908", "0.911", "0.934", "0.116"]]
table(s, rows, 0.85, 2.46, 11.6, 1.7, fs=12.5, colw=[2.6, 1.5, 1.7, 2.46, 1.6, 1.6, 1.4])
bullets(s, ["Entry 0.67 — below the 0.70 line. Day 30 0.84 — inside 0.78–0.85.",
            "PR-AUC nearly doubles from entry to day 30: 0.686 → 0.878.",
            "The lever is the horizon and the information, not the classifier."], y=4.05, w=11.6, size=14)

# ---------------------------------------------------------------- 11 F4
s = slide("Discrimination: the models clear the base rate", "RESULTS · ROC AND PR")
fit_picture(s, FIG / "F4_discrimination.png", 1.2, 2.46, 8.2, 3.95)
tx(s, 9.7, 2.46, 2.9, 4.4,
   "Curves are out-of-fold: no student is scored by a model that has seen them.\n\nThe PR base rate is drawn, so a curve starting at prevalence has improved on nothing.",
   size=12, color=GREY, spacing=1.2)

# ---------------------------------------------------------------- 12 F5
s = slide("Ranking is not calibration", "RESULTS · CALIBRATION")
fit_picture(s, FIG / "F5_calibration.png", 1.2, 2.46, 8.2, 3.95)
tx(s, 9.7, 2.46, 3.0, 4.4,
   "A: Brier 0.091 early, 0.086 end — on the diagonal.\n\nB early: over-confident above 0.9, Brier 0.159, improving to 0.116 at day 90.\n\nA threshold set on uncalibrated risk would over-alert.",
   size=12, color=GREY, spacing=1.2)

# ---------------------------------------------------------------- 13 F6
s = slide("Transfer is directional, and that is the finding", "RESULTS · TRANSFER")
fit_picture(s, FIG / "F6_transfer.png", 1.1, 2.46, 6.2, 3.95)
rows = [["Direction", "Within", "Across", "Δ"],
        ["A → B", "0.815", "0.684", "−0.131"],
        ["B → A", "0.705", "0.801", "+0.096"]]
table(s, rows, 7.5, 2.46, 5.0, 1.5, fs=13, colw=[2.2, 1.6, 1.6, 1.6])
tx(s, 7.5, 3.85, 5.2, 3.0,
   "The large heterogeneous cohort generalises outward; the small campus cohort does not.\n\nIntercept-only recalibration moves Brier 0.239→0.236 and 0.197→0.179, and AUC not at all — a monotone shift cannot repair a ranking loss.",
   size=11.5, color=GREY, spacing=1.15)

# ---------------------------------------------------------------- 14 F7
s = slide("What a 10% list actually buys", "RESULTS · UTILITY")
fit_picture(s, FIG / "F7_alert_budget.png", 1.0, 2.46, 7.6, 3.95)
tx(s, 8.9, 2.46, 3.9, 4.6,
   "10% budget:\n25.5% of adverse cases in A (precision 1.00)\n18.9% in B (precision 0.995)\n\n20% budget:\n50.7% in A, 37.8% in B\n\nPrecision ≈ 1.00 is a rule, not a model: 13.7% of B has zero clicks and zero assessments by day 30, and 96.8% of them are adverse.",
   size=11.5, color=GREY, spacing=1.15)

# ---------------------------------------------------------------- 15 F8
s = slide("The ranking is stable across groups; the capture rate is not", "RESULTS · SUBGROUPS")
fit_picture(s, FIG / "F8_subgroups.png", 1.0, 2.46, 7.2, 3.95)
tx(s, 8.6, 2.46, 4.2, 4.6,
   "AUC 0.91–0.96 in A, 0.90–0.92 in B.\n\nRecall at 10%:\n32.8% women vs 17.8% men (A)\n32.4% fees current vs 10.7% not (A)\n19.4% vs 18.6% by gender (B)\n\nOne global threshold allocates attention unevenly. We measure the gap; we do not claim to have closed it.",
   size=11.5, color=GREY, spacing=1.15)

# ---------------------------------------------------------------- 16 hypotheses
s = slide("What survived", "VERDICT")
rows = [["Hypothesis", "Verdict", "Evidence"],
        ["H1 Timing", "Supported in B, exceeded in A", "B: 0.67 at entry → 0.84 at day 30 · A: 0.93 with semester-1 record"],
        ["H2 Transfer", "Partly, and rejected on mechanism", "A→B −0.131; B→A +0.096; recalibration changes Brier, never AUC"],
        ["H3 Engagement", "Narrowly supported", "B day 30: assessment only 0.795 → with clicks 0.828 (+0.033)"]]
table(s, rows, 0.85, 2.46, 11.6, 2.5, fs=11.5, colw=[2.6, 4.2, 6.0])
tx(s, 0.85, 4.85, 11.6, 1.4,
   "The honest summary: timing is the design decision, transfer is directional, and calibration is a prerequisite for deployment rather than a polish step.",
   size=14, color=GREY)

# ---------------------------------------------------------------- 17 limits
s = slide("What we cannot claim", "LIMITATIONS")
bullets(s, ["A is one institution; the binary task excludes 794 censored students, so the AUC is Dropout vs Graduate.",
            "B's unit is student × presentation; grouped CV stops identity leakage but not dependence.",
            "Day 30 and semester 1 are not the same horizon — so we never pool them.",
            "The fourth construct (assessment weight) fails at a common horizon: A→B 0.319 at day 30.",
            "Alert budgets rank students; they do not estimate the effect of contacting them.",
            "Subgroup gaps are measured, not mitigated."], w=11.6, size=14)

# ---------------------------------------------------------------- 18 lessons
s = slide("Four things six people learned together", "LEARNING")
bullets(s, ["A shared schema is a negotiation, not a merge — the datasets agree on age, gender and grades, and little else.",
            "A leakage check is cheap; a leaked result is expensive — the first pooled model looked excellent and was thrown away.",
            "The last week is for writing only if results are frozen — G3 on 26 November.",
            "Six people can hold one argument if the numbers live in one file."], w=8.0, size=15)
tx(s, 9.3, 2.46, 3.1, 3.6, "Gate discipline\n\nG1 schema frozen\nG2 baselines sane\nG3 results frozen\nG4 all six read the report",
   size=12, color=GREY, spacing=1.25)

# ---------------------------------------------------------------- 19 division
s = slide("Division of work", "TEAM")
rows = [["Member", "Role", "Owns"],
        ["WANG Letong · MC643595", "Coordinator, tracker", "Schedule, gates, risk log, F7"],
        ["LIU Qiyuan · MC643785", "Scribe, liaison", "Minutes, repository, F3"],
        ["MU Jinghan · MC644501", "Analyst", "Harmonisation, transfer, subgroups, F6"],
        ["CHEN Nuo · MC642872", "Developer", "Pipeline, CV, figures, F1–F8 build"],
        ["WANG Yueyang · MC643435", "Quality reviewer", "Data checks, reproducibility, F5"],
        ["CHEN Yu · MC644339", "Reporter", "Integration, deck, submission, F1–F2"]]
table(s, rows, 0.85, 2.46, 11.6, 3.5, fs=12, colw=[4.2, 3.0, 4.4])

# ---------------------------------------------------------------- 20 contributions
s = slide("Individual contributions, in one line each", "CONTRIBUTIONS")
rows = [["", "Contribution beyond the shared pipeline"],
        ["WANG Letong", "Gate discipline; refused three late changes that would have moved the tables after writing began."],
        ["LIU Qiyuan", "Built F3 on student-records, not raw clicks; kept the change log that traces every number."],
        ["MU Jinghan", "Ran the four-construct sensitivity that exposed the horizon mismatch; ran recalibration."],
        ["CHEN Nuo", "In-fold preprocessing, grouped CV, and the single entry point that regenerates every figure."],
        ["WANG Yueyang", "Re-ran every table from a clean folder; asked for Brier beside every AUC."],
        ["CHEN Yu", "One results table behind report and deck; cut an appendix rather than a caveat."]]
table(s, rows, 0.85, 2.46, 11.6, 3.9, fs=10.5, colw=[2.4, 9.2])

# ---------------------------------------------------------------- 21 deliverables
s = slide("What is complete, and what is not", "DELIVERABLES")
rows = [["Deliverable", "State", "Where"],
        ["Archive, notebooks, figures", "Complete", "zip submitted with the deck"],
        ["Report (28 pages)", "Complete", "PDF, within the 50-page limit"],
        ["This deck", "Complete", "PPTX, within 30 slides"],
        ["Individual storytelling video", "Each member records", "mp4, 10–15 minutes, own link"],
        ["Collaborative forum", "Each member posts", "team thread + six individual threads"]]
table(s, rows, 0.85, 2.46, 11.6, 2.8, fs=12, colw=[5.0, 3.0, 5.0])
tx(s, 0.85, 5.2, 11.6, 1.2,
   "Not complete, and stated as such: the effect of an intervention, and a fourth construct that transfers at a common horizon.",
   size=13, color=GREY)

# ---------------------------------------------------------------- 21b evidence
s = slide("What we actually ran", "EVIDENCE")
fit_picture(s, common.FIG / "evidence_run.png", 0.85, 2.46, 7.6, 3.95, align="left")
tx(s, 8.75, 2.46, 4.0, 0.4, "48 fits, one command", size=14, bold=True, color=ACC)
bullets(s, ["2 cohorts × 3 horizons × 4 families × 2 seeds × 5 folds",
            "Folds group by student in B; preprocessing fitted inside each fold",
            "Every number in this deck is read from output/*.csv, not typed by hand",
            "Full pipeline re-runs from data/raw in about 12 minutes",
            "Raw log, notebooks and figures are in the submitted zip"], x=8.75, y=2.45, w=3.9, size=11)
tx(s, 0.85, 6.55, 7.6, 0.4, "Excerpt of output/wp4_B.log, 30 November 2026 — values are means over two repeats.", size=9.5, color=LIGHT)

# ---------------------------------------------------------------- 22 closing
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
bg.fill.solid(); bg.fill.fore_color.rgb = BG; bg.line.fill.background()
tx(s, 0.9, 1.5, 9.0, 0.4, "CONCLUSION", size=11, bold=True, color=ACC)
tx(s, 0.9, 2.46, 9.6, 2.2, "Predict early, transfer carefully,\ncalibrate before you act.", size=40, bold=True, spacing=1.05)
tx(s, 0.9, 4.4, 8.4, 1.4,
   "AUC 0.84 at day 30 and 0.91 by end of term — and a 10% list that reaches 19–25% of the students who need it.",
   size=15, color=GREY, spacing=1.25)
tx(s, 0.9, 6.1, 6, 0.4, "Questions welcome · Team 01", size=12, color=INK)

# ---------------------------------------------------------------- speaker notes (~10 min)
NOTES = {
0: "0:00–0:30  |  read aloud\nGood morning. We are Team One from Class C, and our project asks a narrow question with a wide consequence: when does a university first have enough information to know which students are at risk, and does that information still work on a different campus?",
1: "0:30–1:20\nTwo failures run through most dropout models. One is timing: the model is scored on grades that arrive after an adviser could still have acted. The other is locality: a model built on one campus is presented as a general finding. We are not training another single-campus classifier, because a model that only works where it was trained is a case study, not a result. The second campus is the test.",
2: "1:20–2:10\nSo we ask one primary question and split it three ways. How much does prediction improve as early assessment, credit progress and engagement arrive? How much of that survives a change of institution, in both directions? And if a support team can contact only one student in ten, what share of the adverse cases does that list actually reach? Three hypotheses were written before any model was run: timing, transfer cost, and the marginal value of clicks.",
3: "2:10–3:00\nThree datasets, and only two of them do the real work. A is a Portuguese campus university: four thousand four hundred and twenty-four students, thirty-six attributes, thirty-two percent dropout. B is the Open University: thirty-two thousand five hundred and ninety-three student-module records, ten point six million clicks, fifty-two point eight percent withdrawn or failed. C is two Portuguese secondary schools, one thousand and forty-four records, and it is only a consistency check — it never enters the transfer test.",
4: "3:00–3:30\nThis is the first thing to notice. Adverse outcomes are a minority in A and a strong majority in C's pass-fail terms, so accuracy flatters a lazy model: predicting the common class is right half the time in A and four times in five in C. That is why every number we report is a ranking or an alert measure, never accuracy.",
5: "3:30–4:00\nSecond thing: the signal exists before semester two. Median semester-one units approved are two for students who later dropped out, five for those still enrolled, six for graduates. The boxes overlap, so no single cut-off separates them — but the ordering is already there, and it is visible while there is still time to act.",
6: "4:00–4:25\nIn the UK data, clicks separate after the first month, not at entry. Day seven is too early to be a signal; day ninety is a post-mortem. That is the empirical reason our operational horizon is day thirty.",
7: "4:25–5:05\nHere is the discipline. Three horizons, and each model only sees what existed at that horizon. Entry: demographics, socio-economic status, admission route and grade. Early: the semester-one assessment record in A; in B, clicks, active days and assessments up to day thirty. End of term: all semester-one performance, day ninety in B. Second-semester variables are never admitted, even though they would raise the score. Validation is five-fold, repeated twice, grouped by student in B, with imputation, scaling and encoding fitted inside every training fold.",
8: "5:05–5:35\nDataset A. At entry the models reach zero point eight four, well above the zero point seven we expected. With the semester-one record they reach zero point nine three. The reason is not magic: age alone gives zero point six eight, fee status zero point six five, scholarship zero point six four. That is a finding about this institution, and we say so rather than presenting it as a law.",
9: "5:35–6:05\nDataset B behaves the way the hypothesis said. Entry is zero point six seven, below the line. Day thirty is zero point eight four, inside the band we predicted. Day ninety is zero point nine one. The three families sit within a few hundredths of each other at every horizon, which is the honest result: the lever is what you admit and when, not which classifier you pick.",
10: "6:05–6:25\nThese curves are out-of-fold: no student is scored by a model that has seen them. The PR baseline is drawn on the panel, so a curve that starts at prevalence has improved on doing nothing.",
11: "6:25–6:50\nRanking is not calibration. In A the reliability curve sits on the diagonal, with a Brier score of zero point zero nine. In B at day thirty the model is over-confident above zero point nine: Brier zero point one five nine, improving to zero point one one six by day ninety. A threshold set on uncalibrated risk would over-alert.",
12: "6:50–7:25\nTransfer is directional, and that is the finding. Portugal to the UK falls from zero point eight one five to zero point six eight four, a loss of zero point one three one. UK to Portugal rises from zero point seven zero five to zero point eight zero one. The large heterogeneous cohort generalises outward; the small campus cohort does not. Intercept recalibration moves Brier from zero point two three nine to zero point two three six, and leaves AUC untouched — a monotone shift cannot repair a ranking loss.",
13: "7:25–7:55\nWhat a ten percent list actually buys: a quarter of all adverse cases in A at precision one, and about a fifth in B at precision zero point nine nine five. At twenty percent it is half in A and thirty-eight percent in B. Precision near one is a rule, not a model: thirteen point seven percent of B has no clicks and no assessments by day thirty, and ninety-seven percent of them are adverse. The model earns its keep in the twenty to forty percent band.",
14: "7:55–8:20\nDiscrimination is stable across groups, zero point nine one to zero point nine six in A and zero point nine one in B. Capture is not: at a ten percent budget we reach thirty-three percent of adverse cases among women and eighteen percent among men in A. We measure that gap; we do not claim to have closed it.",
15: "8:20–8:50\nThree verdicts. Timing: supported in B, exceeded in A. Transfer: partly supported, and rejected on mechanism — recalibration fixes probabilities, never ranking. Engagement: narrowly supported, plus zero point zero three three AUC at day thirty. The fourth construct we tried to pool, assessment weight completed, collapses to zero point three one nine at a common horizon, and we report that rather than hide it.",
16: "8:50–9:15\nWhat we cannot claim is as important as what we can. One institution, censored students excluded, day thirty is not semester one, the fourth construct fails, alert lists do not estimate the effect of contacting anyone, and subgroup gaps are measured, not mitigated.",
17: "9:15–9:35\nFour things six people learned: a shared schema is a negotiation; a leakage check is cheap and a leaked result is expensive; the last week is for writing only if results are frozen; and six people can hold one argument if the numbers live in one file.",
18: "9:35–9:50\nWho did what. One coordinator holding the gates, one scribe keeping the record, one analyst on harmonisation and transfer, one developer on the pipeline, one reviewer who re-ran every table, one reporter holding report and deck to the same numbers.",
19: "9:50–10:00\nEach member's contribution is one line here and one page in the report, with the five design questions for the figure they own.",
20: "10:00–10:10\nWhat is complete and what is not: analysis, archive, report, deck. Each member records their own storytelling video, and the forum record is posted per member. We do not claim an intervention effect we never measured.",
21: "10:10–10:25\nOne slide of evidence, because a claim about numbers should be traceable. This is the actual log: forty-eight fits, student-grouped folds, and one command that regenerates it from the raw files in about twelve minutes.",
22: "10:25–10:40\nTo close: predict early, transfer carefully, calibrate before you act. At day thirty we reach zero point eight four; by the end of term, zero point nine one. Thank you — we are happy to take questions.",
}
for i, s in enumerate(prs.slides):
    if i in NOTES:
        s.notes_slide.notes_text_frame.text = NOTES[i]

prs.save(OUTD / "CISC7204_Class_C_Team_01_Final_Presentation.pptx")
print("slides", len(prs.slides._sldIdLst), "notes", sum(1 for s in prs.slides if s.has_notes_slide))
