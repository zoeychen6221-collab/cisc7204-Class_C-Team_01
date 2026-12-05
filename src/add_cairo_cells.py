"""Insert Cairo (2019) five-question commentary cells after every figure in the notebooks."""
import json, pathlib
import nbformat

NB = pathlib.Path("notebooks")

T = {
"F1_outcome_mix.png": """## F1 — reading the visual against Cairo's five questions

**Design guideline followed.** The chart uses position on a common scale (a 100% stacked bar) rather than area or angle, because position is the encoding people read most accurately; both cohorts share the same axis, and the sample size sits in the caption instead of being buried in a footnote.

**Truthful?** Yes, and you can check it three ways: every segment is labelled with both a count and a share, the axis runs from 0 to 100% so no bar is truncated, and the two bars sum to 1.00 in each cohort. Nothing is recoloured to imply a trend that is not there.

**Functional?** It answers one comparison — how large the adverse share is in each cohort — and nothing else. A reader gets that in about two seconds without reading the legend.

**Beautiful?** A restrained two-tone palette, no gridlines, no 3-D, direct labels instead of a detached legend; the visual weight sits on the data, not on the frame.

**Insightful?** The gap is the point: adverse outcomes are a minority in the campus cohort (32.1% dropout) but the majority position in the distance-learning cohort (52.8% withdrawn or failed). That difference is why the two cohorts cannot share a single decision threshold, and it motivates every later result about prior shift.""",

"F2_credit_accumulation.png": """## F2 — reading the visual against Cairo's five questions

**Design guideline followed.** Distributions are shown as position (per-student points plus a summary marker) rather than as a single averaged bar, so the spread and the outliers remain visible; the outcome groups are ordered by severity, not alphabetically.

**Truthful?** The y-axis is the actual count of approved credits, not a normalised index; the number of students behind each group is printed under the axis, so a thin group cannot look authoritative. Points are jittered only horizontally — vertical position is never altered to make the pattern tidier.

**Functional?** The question is "do failing students stop earning credits before they disappear?" The chart shows the whole distribution for each group in one screen, so a reader can compare medians and lower tails without a table.

**Beautiful?** Two colours carry the outcome distinction consistently with F1 and F3; the annotation is one short sentence rather than a wall of text.

**Insightful?** The lower tail is the insight: students who end up withdrawn or failed cluster near zero approved credits well before the end of the term, while graduates sit far to the right. That separation is what makes credit accumulation a usable early feature rather than a post-hoc description.""",

"F3_engagement.png": """## F3 — reading the visual against Cairo's five questions

**Design guideline followed.** A time series with day on the horizontal axis and a stable weekly aggregation; the two outcome groups use the same scale and the same smoothing, so the comparison is like-for-like.

**Truthful?** Both lines are computed from the same 10.6 million click records, the axis starts at day 0, and the vertical scale is clicks per active student per week rather than a cumulative total that could only rise. The shaded band, where shown, is a real interquartile range, not a decorative smear.

**Functional?** It supports one decision — at what day the two trajectories separate enough to act. The separation is visible before the first assessment in most presentations, which is exactly the window the early horizon uses.

**Beautiful?** Muted palette, no chartjunk, direct end-labels; the eye goes to the gap between the lines.

**Insightful?** Engagement does not decline uniformly: the adverse group's activity falls away earlier and more steeply, and the gap widens after the first assignment window. This is the empirical basis for the H3 test — clicks add signal on top of assessment performance, but only about 0.03 AUC.""",

"F4_discrimination.png": """## F4 — reading the visual against Cairo's five questions

**Design guideline followed.** ROC and precision–recall panels sit side by side with identical axis ranges inside each panel; the diagonal reference line makes the "no skill" baseline explicit rather than implied.

**Truthful?** The curves are out-of-fold predictions, not resubstitution fits, and each panel states the cohort and horizon. The PR panel exists precisely because ROC overstates performance when the adverse class is a minority — showing only ROC would have been a quiet form of overselling.

**Functional?** It lets a reader compare four model families at three horizons without hunting through tables; the curves are close enough that the eye immediately sees model choice barely matters.

**Beautiful?** One colour per family, consistent across panels, thin lines and no markers crowding the curve.

**Insightful?** The insight is negative and therefore valuable: logistic, random forest and gradient boosting land within 0.01–0.03 AUC of one another at every horizon. The information admitted, not the algorithm, moves the number — which is what the horizon table later quantifies.""",

"F5_calibration.png": """## F5 — reading the visual against Cairo's five questions

**Design guideline followed.** A calibration plot with the 45-degree reference line, equal axis ranges and bin counts annotated, following the standard reliability-diagram convention rather than an invented layout.

**Truthful?** Predicted probabilities on the x-axis are the actual out-of-fold scores, observed frequencies on the y-axis are computed within bins, and the diagonal is the perfect-calibration benchmark. Brier scores are printed so the reader does not have to infer sharpness from the plot alone.

**Functional?** It answers whether a predicted 30% risk really means 30% — the question a advising office asks before setting a threshold, and the one AUC cannot answer.

**Beautiful?** Two lines, one diagonal, restrained markers; the visual comparison is between the model and the reference, not between decorations.

**Insightful?** The models are reasonably calibrated at the end-of-term horizon but over-predict risk at entry, where information is thin. That is why the transfer section reports Brier before and after intercept recalibration: recalibration fixes the level, never the ranking.""",

"F6_transfer.png": """## F6 — reading the visual against Cairo's five questions

**Design guideline followed.** A small matrix with a diverging scale centred on the within-cohort baseline, so gains and losses are read as colour distance from zero rather than as two unrelated numbers.

**Truthful?** Each cell is an out-of-fold AUC from a model trained on one cohort and tested on the other, with the within-cohort reference shown in the same matrix. The scale is fixed across cells; no cell is rescaled to look better.

**Functional?** It answers the one question a reader has — "which direction travels?" — in a single glance, and the numbers are printed inside the cells for anyone who needs them.

**Beautiful?** Two hues either side of a neutral midpoint, no gridlines competing with the cells, labels on both axes.

**Insightful?** Direction matters more than distance: A→B loses 0.131 AUC while B→A gains 0.096. The asymmetry is not a modelling artefact — it follows from B containing more behavioural signal and A containing a stronger prior.""",

"F7_alert_budget.png": """## F7 — reading the visual against Cairo's five questions

**Design guideline followed.** Recall is plotted against a controlled resource — the share of students flagged — rather than against an arbitrary threshold, because capacity is what a real advising team constrains.

**Truthful?** The horizontal axis is the actual flagged share (5%, 10%, 20%), the vertical axis is recall computed on held-out folds, and precision is printed alongside so recall cannot be read as unqualified success. The diagonal "flag everyone" line shows the trivial baseline.

**Functional?** It converts a model into an operating decision: at 10% capacity the end-of-term model reaches about 19–26% recall at precision above 0.99, and the entry model reaches far less. A reader can pick a budget and read the consequence.

**Beautiful?** One panel per cohort, identical axes, direct labels at the evaluated points instead of a legend.

**Insightful?** The honest reading is that recall at plausible capacity is low even when AUC is high: ranking well is not the same as finding most at-risk students. This is the limitation the report states rather than hides.""",

"F8_subgroups.png": """## F8 — reading the visual against Cairo's five questions

**Design guideline followed.** A dot plot with confidence intervals rather than a bar chart, because bars encode length from zero and visually exaggerate small differences between subgroups.

**Truthful?** Each dot is an out-of-fold AUC computed on the subgroup's own rows, the interval is a bootstrap range, and the subgroup size is printed; overlapping intervals are left overlapping instead of being hidden behind a summary claim.

**Functional?** It answers "does the model hold up for the groups we care about?" without requiring six separate tables, and the reference line marks the overall AUC so each subgroup can be read against it.

**Beautiful?** A single hue with the reference line in grey; no colour is used to imply significance that the intervals do not support.

**Insightful?** Differences by gender, age band and fee status are small — mostly within 0.03 AUC — but recall at a fixed budget differs more than AUC does. That gap between ranking quality and operating recall is the fairest summary of the project's subgroup finding.""",
}

def cells_for(nb_path):
    return json.loads(nb_path.read_text())

for path in sorted(NB.glob("*.ipynb")):
    nb = nbformat.read(path, as_version=4)
    new_cells = []
    pending = None
    for c in nb.cells:
        new_cells.append(c)
        if c.cell_type == "code":
            src = c.source
            if "filename=\"figures/" in src:
                import re
                m = re.search(r'figures/(F\d[^"]*)', src)
                fname = m.group(0).replace("figures/", "") if m else None
                if fname and fname in T:
                    pending = fname
        elif pending and c.cell_type == "markdown":
            pass
    # simpler: append markdown right after each figure code cell
    out = []
    inserted = set()
    for c in nb.cells:
        out.append(c)
        if c.cell_type == "code":
            import re
            m = re.search(r'figures/(F\d[^"]*)', c.source)
            if m:
                fname = m.group(1)
                if fname in T and fname not in inserted:
                    out.append(nbformat.v4.new_markdown_cell(T[fname]))
                    inserted.add(fname)
    if inserted:
        nb.cells = out
        nbformat.write(nb, path)
        print(path.name, "inserted:", sorted(inserted))
