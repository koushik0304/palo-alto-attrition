"""Builds Research_Paper.pdf and Executive_Summary.pdf from the data.
Run: pip install reportlab matplotlib scipy && python make_reports.py"""
from io import BytesIO

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from scipy.stats import chi2_contingency

import pandas as pd

from analysis import (AGE_ORDER, CAREER_ORDER, DISTANCE_ORDER, EDUCATION, PROMO_ORDER, TENURE_ORDER, load_data,
                      rate, summarise, workload_index)

df = load_data()
overall = rate(df)
styles = getSampleStyleSheet()
for name in ("Heading1", "Heading2"):
    styles[name].keepWithNext = 1
W = 17 * cm


def P(t, s="BodyText"):
    return Paragraph(t, styles[s])


def bullets(items):
    return [Paragraph(i, styles["BodyText"], bulletText="•") for i in items]


def table(rows, widths=None):
    t = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b5c")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef2f7")]),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT")]))
    return t


def stat_table(col, label, order=None):
    g = summarise(df, col)
    if order:
        g = g.set_index(col).loc[order].reset_index()
    else:
        g = g.sort_values("Rate", ascending=False)
    rows = [[label, "Employees", "Exits", "Attrition rate"]]
    rows += [[str(int(r[col])) if col == "StockOptionLevel" else str(r[col]), int(r.Employees), int(r.Exits), f"{r.Rate:.1f}%"] for _, r in g.iterrows()]
    return KeepTogether([table(rows, [7 * cm, 3 * cm, 3 * cm, 3 * cm]), Spacer(1, 8)])


def chart(col, title, order=None):
    g = summarise(df, col)
    g = g.set_index(col).loc[order].reset_index() if order else g.sort_values("Rate")
    fig, ax = plt.subplots(figsize=(8, 3.2), dpi=200)
    labels = g[col].astype(str)
    cols = ["#d1495b" if r > overall else "#2a6fbb" for r in g["Rate"]]
    if order:
        bars = ax.bar(labels, g["Rate"], color=cols)
        ax.axhline(overall, ls=":", c="grey")
        ax.set_ylabel("Attrition rate (%)")
    else:
        bars = ax.barh(labels, g["Rate"], color=cols)
        ax.axvline(overall, ls=":", c="grey")
        ax.set_xlabel("Attrition rate (%)")
    ax.bar_label(bars, fmt="%.1f%%", padding=2, fontsize=8)
    ax.set_title(f"{title} (dotted line = company {overall:.1f}%)", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.margins(0.1)
    ax.set_axisbelow(True)
    buf = BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return Image(buf, width=W, height=W * 0.4)


def pval(col):
    p = chi2_contingency(pd.crosstab(df[col], df["Attrition"]))[1]
    return "&lt; 0.001" if p < 0.001 else f"= {p:.3f}"


def seg(mask):
    s = df[mask]
    return len(s), int(s.Attrition.sum()), rate(s)


n, exits = len(df), int(df.Attrition.sum())
ot = seg(df.OverTime == "Yes")
noot = seg(df.OverTime == "No")
early = seg(df.YearsAtCompany <= 2)
l1ot = seg((df.JobLevel == 1) & (df.OverTime == "Yes"))
l1no = seg((df.JobLevel == 1) & (df.OverTime == "No"))
rep = seg(df.JobRole == "Sales Representative")
lab = seg((df.JobRole == "Laboratory Technician") & (df.OverTime == "Yes"))
avoidable = l1ot[0] * (l1ot[2] - l1no[2]) / 100
wi = workload_index(df)

findings = [
    f"Company attrition is <b>{overall:.1f}%</b> ({exits} of {n:,} employees).",
    f"Overtime is the clearest workload signal: <b>{ot[2]:.1f}%</b> attrition against {noot[2]:.1f}% without. "
    f"Overtime staff are {ot[0]/n:.0%} of employees but {ot[1]/exits:.0%} of exits.",
    f"Employees with 0-2 years at the company leave at <b>{early[2]:.1f}%</b> and account for {early[1]/exits:.0%} of exits.",
    f"Sales Representatives have the highest role rate, <b>{rep[2]:.1f}%</b> ({rep[1]} of {rep[0]}).",
    f"Entry-level employees working overtime are the sharpest hotspot: <b>{l1ot[2]:.1f}%</b> "
    f"({l1ot[1]} of {l1ot[0]}), which is {l1ot[1]/exits:.0%} of all exits from {l1ot[0]/n:.0%} of the workforce.",
]
recs = [
    "<b>Cap and monitor overtime for entry-level staff.</b> Start with Laboratory Technicians "
    f"({lab[2]:.1f}% attrition when on overtime). Review staffing before approving recurring overtime.",
    "<b>Build a first-two-years programme:</b> structured onboarding, a named mentor, and check-ins at 3, 6, 12 and 18 months.",
    "<b>Review the Sales Representative role:</b> targets, pay, travel load and the path to Sales Executive.",
    "<b>Reduce avoidable frequent travel</b> and rotate travel-heavy assignments.",
    "<b>Review stock options and early-career rewards</b> for employees with no options; test the effect before scaling.",
    "<b>Track monthly KPIs</b> in the dashboard and add exit interviews to learn why people leave.",
]


def build(path, title, story):
    def footer(c, d):
        c.setFont("Helvetica", 8)
        c.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {d.page}")
    SimpleDocTemplate(path, pagesize=A4, title=title, leftMargin=2 * cm, rightMargin=2 * cm,
                      topMargin=1.8 * cm, bottomMargin=2 * cm).build(story, onFirstPage=footer, onLaterPages=footer)


title = "Workforce Attrition Patterns and Risk Hotspot Analysis at Palo Alto Networks"
paper = [P(title, "Title"), P("Abstract", "Heading1"),
    P(f"This study is a diagnostic analysis of {n:,} employee records. It measures where attrition is concentrated across "
      "departments, roles, demographics, tenure and workload, to support targeted retention work. "
      f"Overall attrition is {overall:.1f}%. The strongest patterns involve overtime, early tenure and entry-level roles."),
    P("1. Introduction", "Heading1"),
    P("Attrition in a high-skill cybersecurity organisation costs technical expertise, adds hiring and onboarding expense, "
      "and disrupts long projects. Before predicting attrition, HR leadership needs to know where it happens. "
      "The questions are: which departments and roles lose most people; whether exits cluster by age or tenure; "
      "whether overtime and travel are associated with exits; and whether early-career employees leave more often."),
    P("2. Data and method", "Heading1"),
    P(f"The dataset has {n:,} rows and 31 fields. Validation found no missing values or duplicate rows; Attrition is coded 0/1 "
      "and department and role names were already consistent. Age, tenure, promotion gap and distance were grouped into bands. "
      "Career stage uses total working years. Attrition rate is exits divided by employees in the group. "
      "Chi-square tests check whether differences between groups are larger than chance would easily explain "
      "(p below 0.05). The Workload Attrition Index is the rate for employees with overtime or frequent travel divided by "
      "the rate for employees with neither."),
    P("3. Overall assessment", "Heading1"),
    P(f"{exits} employees left and {n-exits:,} stayed ({100-overall:.1f}% retained). {overall:.1f}% is the baseline used below. "
      "The data is a snapshot with no exit dates, so this is a share of records, not an annual turnover rate."),
    P("4. Departments and job roles", "Heading1"),
    stat_table("Department", "Department"), chart("JobRole", "Attrition by job role"), stat_table("JobRole", "Job role"),
    P(f"Sales has the highest department rate, while Research &amp; Development has the most exits because it is the largest "
      f"(department difference p {pval('Department')}). Role differences are much wider (p {pval('JobRole')})."),
    P("5. Demographics", "Heading1"),
    chart("AgeGroup", "Attrition by age group", AGE_ORDER), stat_table("Gender", "Gender"),
    stat_table("MaritalStatus", "Marital status"), stat_table("EducationLevel", "Education level", list(EDUCATION.values())),
    stat_table("EducationField", "Education field"),
    P(f"Attrition is highest among ages 18-25 (age p {pval('AgeGroup')}) and single employees (p {pval('MaritalStatus')}). "
      f"The gender gap (p {pval('Gender')}) and education level differences (p {pval('EducationLevel')}) are not "
      f"statistically clear. Education field differs (p {pval('EducationField')}), though the Human Resources field has only 27 people. "
      "Demographic patterns are for understanding only and must not be used in decisions about individuals."),
    P("6. Tenure and career stage", "Heading1"),
    chart("TenureBand", "Attrition by years at company", TENURE_ORDER), stat_table("CareerStage", "Career stage", CAREER_ORDER),
    stat_table("PromotionGap", "Years since last promotion", PROMO_ORDER),
    P(f"Early-career employees leave more often than experienced ones (p {pval('CareerStage')}). Promotion gap does not show a "
      "steady stagnation effect: the highest rate is among people with 0 years since promotion, a group that includes many "
      "recent joiners. Those with 6+ years are close to the company average."),
    P("7. Workload and mobility", "Heading1"),
    P("Overtime, travel and distance are compared below."),
    chart("OverTime", "Attrition by overtime", ["No", "Yes"]),
    stat_table("BusinessTravel", "Business travel", ["Non-Travel", "Travel Rarely", "Travel Frequently"]),
    stat_table("DistanceBand", "Distance from home", DISTANCE_ORDER),
    P(f"Overtime (p {pval('OverTime')}), travel frequency (p {pval('BusinessTravel')}) and distance (p {pval('DistanceBand')}) "
      f"are all associated with attrition. The Workload Attrition Index is <b>{wi:.2f}</b>."),
    P("8. Risk hotspots", "Heading1"), chart("JobLevel", "Attrition by job level", [1, 2, 3, 4, 5]),
    stat_table("StockOptionLevel", "Stock option level", [0, 1, 2, 3]), *bullets(findings),
    P(f"As an illustration only: if entry-level overtime employees had left at the rate of entry-level employees without overtime "
      f"({l1no[2]:.1f}%), there would have been about {avoidable:.0f} fewer exits. This assumes overtime causes the whole gap, "
      "which this analysis cannot show, so treat it as an upper-end scenario."),
    P("9. Recommendations", "Heading1"), *bullets(recs),
    P("10. Limitations", "Heading1"), *bullets([
        "The results show association, not cause. Factors such as job level, age, tenure and pay overlap.",
        "The records match the structure of the widely used IBM HR Analytics sample dataset, which is fictional. "
        "Findings demonstrate the method and should not be read as facts about the real company.",
        "There are no dates or exit reasons, and voluntary and involuntary exits are not separated.",
        "Many comparisons were tested without correction, and some groups are small."]),
]
build("Research_Paper.pdf", title, paper)

summary = [P("Executive Summary: Employee Attrition Risk Hotspots", "Title"),
    P("Palo Alto Networks case study · prepared for government stakeholders", "Italic"), Spacer(1, 8),
    P("Purpose", "Heading2"),
    P("To show where employees are leaving, so that retention effort can be aimed at the groups most affected. "
      "Keeping skilled cybersecurity staff protects expertise and project continuity."),
    P("Key findings", "Heading2"), *bullets(findings),
    P("Recommended actions", "Heading2"), *bullets(recs[:4] + recs[5:]),
    P("How to read this", "Heading2"),
    P("These are patterns in a single snapshot of a sample dataset, not proof of cause and not a statement about the "
      "real company's turnover. Actions should be piloted and measured, and no individual should be judged by these group patterns."),
]
build("Executive_Summary.pdf", "Executive Summary - Attrition Risk Hotspots", summary)
