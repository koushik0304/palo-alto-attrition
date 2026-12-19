import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from analysis import (AGE_ORDER, CAREER_ORDER, DISTANCE_ORDER, PROMO_ORDER, SMALL_GROUP,
                      TENURE_ORDER, early_tenure_rate, load_data, rate, summarise, workload_index)

BLUE, RED, GREY = "#2a6fbb", "#d1495b", "#8a8f98"

st.set_page_config(page_title="Attrition Risk Hotspots", page_icon="📊", layout="wide")


@st.cache_data
def get_data():
    return load_data()


def show(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig, width="stretch")


def rate_bar(df, col, title, order=None, horizontal=False):
    """Attrition rate per group. Red = above the selection average, grey = small group."""
    g = summarise(df, col)
    g[col] = g[col].astype(str)
    avg = rate(df)
    g["Status"] = [("Small group (<30)" if n < SMALL_GROUP else
                    "Above average" if r > avg else "At or below average")
                   for n, r in zip(g["Employees"], g["Rate"])]
    if horizontal:
        g = g.sort_values("Rate")
        order = list(g[col])[::-1]
    fig = px.bar(g, x="Rate" if horizontal else col, y=col if horizontal else "Rate",
                 color="Status", text="Rate", title=title,
                 orientation="h" if horizontal else "v",
                 hover_data={"Employees": True, "Exits": True, "Status": False},
                 color_discrete_map={"Above average": RED, "At or below average": BLUE,
                                     "Small group (<30)": GREY},
                 category_orders={col: order} if order else None,
                 labels={"Rate": "Attrition rate (%)", col: ""})
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside", cliponaxis=False)
    line = fig.add_vline if horizontal else fig.add_hline
    line(**({"x": avg} if horizontal else {"y": avg}), line_dash="dot", line_color=GREY)
    fig.update_layout(legend=dict(orientation="h", y=-0.28, title=""))
    show(fig)


data = get_data()

# ---------- Filters ----------
st.sidebar.header("Filters")
depts = st.sidebar.multiselect("Department", sorted(data["Department"].unique()),
                               placeholder="All departments")
role_pool = data[data["Department"].isin(depts)] if depts else data
roles = st.sidebar.multiselect("Job role", sorted(role_pool["JobRole"].unique()),
                               placeholder="All job roles")
lo, hi = int(data["YearsAtCompany"].min()), int(data["YearsAtCompany"].max())
tenure = st.sidebar.slider("Years at company", lo, hi, (lo, hi))
overtime = st.sidebar.radio("Overtime", ["All", "Yes", "No"], horizontal=True)
travel = st.sidebar.multiselect("Business travel",
                                ["Non-Travel", "Travel Rarely", "Travel Frequently"],
                                placeholder="All travel types")
early_years = st.sidebar.slider("Early tenure means up to (years)", 1, 5, 2)

df = data[data["YearsAtCompany"].between(*tenure)]
if depts:
    df = df[df["Department"].isin(depts)]
if roles:
    df = df[df["JobRole"].isin(roles)]
if overtime != "All":
    df = df[df["OverTime"] == overtime]
if travel:
    df = df[df["BusinessTravel"].isin(travel)]

st.title("Workforce Attrition Patterns and Risk Hotspots")
st.caption("Palo Alto Networks case study · diagnostic HR analytics")

if df.empty:
    st.warning("No employees match these filters. Widen the selection.")
    st.stop()

wi = workload_index(df)
k = st.columns(5)
k[0].metric("Employees", f"{len(df):,}")
k[1].metric("Exits", f"{int(df['Attrition'].sum()):,}")
k[2].metric("Attrition rate", f"{rate(df):.1f}%", None if len(df) == len(data) else f"{rate(df) - rate(data):+.1f} pts vs company",
            delta_color="inverse")
has_early = (df["YearsAtCompany"] <= early_years).any()
k[3].metric(f"Early tenure (≤{early_years} yrs)",
            f"{early_tenure_rate(df, early_years):.1f}%" if has_early else "n/a")
k[4].metric("Workload index", "n/a" if wi is None else f"{wi:.2f}×",
            help="Attrition with overtime or frequent travel ÷ attrition with neither. "
                 "Shows n/a when the filters leave nothing to compare.")
if len(df) < SMALL_GROUP:
    st.info("Fewer than 30 employees selected, so rates can swing widely.")

t1, t2, t3, t4 = st.tabs(["Overview", "Departments & Roles", "Demographics", "Tenure & Workload"])

with t1:
    a, b = st.columns(2)
    with a:
        exited = int(df["Attrition"].sum())
        fig = go.Figure(go.Pie(labels=["Retained", "Exited"], values=[len(df) - exited, exited],
                               hole=0.55, marker_colors=[BLUE, RED], sort=False))
        fig.update_layout(title="Retained vs exited")
        show(fig)
    with b:
        rate_bar(df, "JobLevel", "Attrition by job level")
    st.subheader("Highest-risk segments in this selection")
    hot = summarise(df, ["Department", "JobRole", "OverTime"])
    hot = hot[hot["Employees"] >= SMALL_GROUP].sort_values("Rate", ascending=False).head(8)
    if hot.empty:
        st.write("No segment has 30 or more employees under these filters.")
    else:
        st.dataframe(hot.rename(columns={"Rate": "Attrition rate (%)"}),
                     hide_index=True, width="stretch")

with t2:
    a, b = st.columns(2)
    with a:
        rate_bar(df, "Department", "Attrition by department", horizontal=True)
    with b:
        rate_bar(df, "JobRole", "Attrition by job role", horizontal=True)
    choice = st.selectbox("Heatmap columns", ["OverTime", "TenureBand", "BusinessTravel",
                                              "AgeGroup", "JobLevel"])
    g = summarise(df, ["JobRole", choice])
    pivot = g.pivot(index="JobRole", columns=choice, values="Rate")
    counts = g.pivot(index="JobRole", columns=choice, values="Employees")
    fig = px.imshow(pivot, text_auto=".0f", aspect="auto", color_continuous_scale="Reds",
                    title=f"Attrition intensity (%): job role × {choice}",
                    labels=dict(color="Rate (%)", x=choice, y=""))
    fig.update_traces(customdata=counts.values,
                      hovertemplate="%{y} · %{x}<br>%{z:.1f}%<br>Employees: %{customdata}<extra></extra>")
    show(fig, 450)
    st.caption("Blank cells have no employees. Hover to check group size before acting on a cell.")

with t3:
    a, b, c = st.columns(3)
    genders = a.multiselect("Gender", sorted(data["Gender"].unique()), placeholder="All")
    ages = b.multiselect("Age group", AGE_ORDER, placeholder="All")
    edus = c.multiselect("Education", ["Below College", "College", "Bachelor", "Master", "Doctor"],
                         placeholder="All")
    d = df
    if genders:
        d = d[d["Gender"].isin(genders)]
    if ages:
        d = d[d["AgeGroup"].isin(ages)]
    if edus:
        d = d[d["EducationLevel"].isin(edus)]
    if d.empty:
        st.warning("No employees match these demographic filters.")
    else:
        st.metric("Attrition rate for this group", f"{rate(d):.1f}%", f"{len(d):,} employees",
                  delta_color="off")
        a, b = st.columns(2)
        with a:
            rate_bar(d, "AgeGroup", "By age group", order=AGE_ORDER)
            rate_bar(d, "MaritalStatus", "By marital status")
            rate_bar(d, "EducationField", "By education field", horizontal=True)
        with b:
            rate_bar(d, "Gender", "By gender")
            rate_bar(d, "EducationLevel", "By education level",
                     order=["Below College", "College", "Bachelor", "Master", "Doctor"])

with t4:
    a, b = st.columns(2)
    with a:
        rate_bar(df, "TenureBand", "By years at company", order=TENURE_ORDER)
        rate_bar(df, "PromotionGap", "By years since last promotion", order=PROMO_ORDER)
        rate_bar(df, "OverTime", "Overtime impact", order=["No", "Yes"])
    with b:
        rate_bar(df, "CareerStage", "By career stage (total experience)", order=CAREER_ORDER)
        rate_bar(df, "BusinessTravel", "Business travel impact",
                 order=["Non-Travel", "Travel Rarely", "Travel Frequently"])
        rate_bar(df, "DistanceBand", "By distance from home", order=DISTANCE_ORDER)
