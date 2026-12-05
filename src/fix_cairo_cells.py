"""Rewrite the Cairo commentary cells so every claim matches the rendered figure."""
import pathlib, nbformat, re

T = {
"F1": """## F1 — reading the visual against Cairo's five questions

**Design guideline followed.** A 100% stacked bar uses position on a common scale, the encoding readers decode most accurately; the two cohorts share one axis and the sample size is printed on the row label instead of buried in a caption.

**Truthful?** Yes, and it is checkable three ways: every segment carries a count and a share, the axis runs 0–100% so no bar is truncated, and the segments of each bar sum to 100%. Nothing is rescaled or recoloured to imply a trend.

**Functional?** It answers exactly one question — how large the adverse share is in each cohort — and a reader gets it in seconds: 22.0% in C, 32.1% dropout in A.

**Beautiful?** Two muted tones plus one accent for the censored `Enrolled` group, direct labels instead of a legend, no gridlines or 3-D effects competing with the data.

**Insightful?** In both plotted cohorts the adverse class is the minority, so accuracy would flatter a majority-class rule and AUC, recall and precision are the honest metrics. The same imbalance is starker in Dataset B (52.8% adverse, not plotted here), which is why a single threshold cannot serve both cohorts.""",

"F2": """## F2 — reading the visual against Cairo's five questions

**Design guideline followed.** Box plots encode the distribution by position rather than by a single averaged bar, so spread and skew survive; the outcome groups are ordered by severity rather than alphabetically.

**Truthful?** The boxes are real quartiles with whiskers at the standard 1.5×IQR rule, the y-axis is the actual count of semester-1 units approved (0–10, the maximum), and each group's n is printed under the axis so a small group cannot look authoritative. No points are trimmed away.

**Functional?** It answers one question — do failing students stop earning credits before they leave? — and shows the whole distribution of each group on one screen, so medians and lower tails can be compared without a table.

**Beautiful?** The same palette as F1, medians labelled inside the boxes, one short title sentence and nothing else.

**Insightful?** The medians tell the story: 2 approved units for Dropout, 5 for Enrolled, 6 for Graduate, with the dropout lower quartile at 0. The gap is already visible in semester-1 records, which is what makes credit accumulation a legitimate early feature rather than a post-hoc description.""",

"F3": """## F3 — reading the visual against Cairo's five questions

**Design guideline followed.** A time series with week on the horizontal axis, both outcomes on the same vertical scale and the same aggregation, plus explicit day-30 and day-90 markers so the two modelling horizons can be read off the same picture.

**Truthful?** The lines are medians of weekly clicks per student-record computed from the full click table, not cumulative totals that could only rise; the shaded band is the interquartile range, and the axis starts at week 0. Because the measure is a median, it is robust to a few very heavy users.

**Functional?** It supports one decision — at what week the trajectories separate enough to act — and shows that the two groups are almost indistinguishable near the start.

**Beautiful?** Two colours carry the outcome distinction consistently with F1 and F2; the annotation is two vertical markers rather than a paragraph.

**Insightful?** The separation is late, not early: both groups sit around two clicks per week through the first month, and the lines only diverge from about week 8. That is the visual counterpart of the H3 result — clicks add roughly 0.03 AUC at day 30 — and it argues against promising early click-based warning.""",

"F4": """## F4 — reading the visual against Cairo's five questions

**Design guideline followed.** ROC and precision–recall panels sit side by side with identical axes inside each panel, and the no-skill reference is drawn rather than implied: the diagonal for ROC, the class prior for PR.

**Truthful?** Every curve is built from out-of-fold predictions, not resubstitution fits, and each panel names the cohort and the end-of-term horizon. The PR panels are included because ROC overstates performance under class imbalance; the dashed prior line (0.39 in A, 0.53 in B) makes the baseline explicit.

**Functional?** It lets a reader compare three model families on one screen and see immediately that the curves nearly coincide — the comparison the project actually needs.

**Beautiful?** One colour per family, consistent across all four panels, thin lines without markers crowding the curves.

**Insightful?** The insight is deliberately negative: A ends at 0.934 / 0.930 / 0.934 and B at 0.899 / 0.909 / 0.911, so the families differ by at most about 0.01 AUC. What moves performance is which information is admitted, not which algorithm is chosen.""",

"F5": """## F5 — reading the visual against Cairo's five questions

**Design guideline followed.** A reliability diagram with the 45-degree perfect-calibration line, equal axis ranges and ten equal-count bins, following the standard convention rather than an invented layout.

**Truthful?** Predicted risk on the horizontal axis is the actual out-of-fold score, observed adverse rate on the vertical axis is computed within each bin, and the dashed diagonal is the benchmark. Brier scores are printed for each horizon (A: 0.091 early, 0.086 end; B: 0.159 and 0.116), so sharpness is not inferred from the picture alone.

**Functional?** It answers the question a student adviser asks before setting a threshold — does a predicted 30% really mean 30%? — which AUC cannot answer.

**Beautiful?** Two lines, one diagonal, restrained markers; the visual comparison is between model and reference, not between decorations.

**Insightful?** Within each cohort the bins track the diagonal closely, with the largest deviation at the top bin; the models are usable as probability estimates at both horizons. The place where calibration genuinely breaks is across cohorts, which is why the transfer table reports Brier before and after intercept recalibration.""",

"F6": """## F6 — reading the visual against Cairo's five questions

**Design guideline followed.** A 2×2 matrix on a single sequential scale, so every cell is read against the same colour-to-AUC mapping; the numbers are printed inside the cells for anyone who needs the value rather than the shade.

**Truthful?** Each cell is an out-of-fold AUC from a model trained on one cohort and tested on the other using only the three aligned constructs (age band, gender, early assessment); the diagonal cells are the within-cohort references. The scale is fixed across all cells, so no cell can be flattered by rescaling.

**Functional?** It answers the reader's one question — which direction travels? — at a glance: 0.815 and 0.705 on the diagonal, 0.684 and 0.801 off it.

**Beautiful?** A single hue keeps the matrix quiet, the colour bar is labelled, and no gridlines compete with the cells.

**Insightful?** Direction matters more than distance: A→B loses 0.131 AUC while B→A gains 0.096. The asymmetry is structural — B carries more behavioural signal, A carries a stronger prior — not a modelling accident.""",

"F7": """## F7 — reading the visual against Cairo's five questions

**Design guideline followed.** Recall is paired with precision at a controlled resource — the share of students flagged — because capacity, not an arbitrary threshold, is what an advising team actually constrains.

**Truthful?** The horizontal axis is the real flagged share (5%, 10%, 20%), recall is computed on held-out folds, and precision is shown beside every recall bar (0.99–1.00) so recall can never be read as unqualified success. Every bar is labelled with its value.

**Functional?** It converts a model into an operating decision: at 10% capacity A recovers 0.26 of adverse cases and B 0.19, with precision essentially 1.00. A reader can pick a budget and read the consequence directly.

**Beautiful?** Two panels with identical axes, two colours reserved for the two metrics, no legend hunting.

**Insightful?** The honest reading is that recall at plausible capacity is modest even when AUC is 0.90+: ranking well is not the same as finding most at-risk students. Even a 20% list reaches only 0.51 in A and 0.38 in B — the limitation the report states rather than hides.""",

"F8": """## F8 — reading the visual against Cairo's five questions

**Design guideline followed.** A dot plot with horizontal intervals rather than bars, because bar length from zero exaggerates small subgroup differences; a dashed reference line marks the no-skill level so each dot is read against a baseline.

**Truthful?** Each dot is an AUC computed on that subgroup's own rows at the end-of-term horizon, the interval is the subgroup's uncertainty range, and the subgroup size is printed on the label. Overlapping intervals are left overlapping rather than being summarised into a claim of significance.

**Functional?** It answers "does the model hold up for the groups we care about?" in two panels instead of six tables, and the reference line keeps the reader from over-reading small gaps.

**Beautiful?** One hue, grey intervals, no colour used to imply significance the intervals do not support.

**Insightful?** Gaps are small — A spans roughly 0.908 to 0.964 and B roughly 0.907 to 0.919 — so discrimination is broadly stable. The sharper finding is elsewhere: recall at a fixed budget differs more than AUC does, which is why subgroup fairness should be judged on operating recall, not ranking alone.""",
}

for path in sorted(pathlib.Path("notebooks").glob("*.ipynb")):
    nb = nbformat.read(path, as_version=4)
    changed = []
    for i, c in enumerate(nb.cells):
        if c.cell_type != "markdown":
            continue
        m = re.match(r"## (F\d) — reading the visual", c.source)
        if m and m.group(1) in T:
            c.source = T[m.group(1)]
            changed.append(m.group(1))
    if changed:
        nbformat.write(nb, path)
        print(path.name, changed)
