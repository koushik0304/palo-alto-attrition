"""Data loading, validation and KPI helpers shared by the dashboard and the reports."""
from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).parent / "data" / "Palo_Alto_Networks.csv"
EDUCATION = {1: "Below College", 2: "College", 3: "Bachelor", 4: "Master", 5: "Doctor"}
TRAVEL = {"Non-Travel": "Non-Travel", "Travel_Rarely": "Travel Rarely",
          "Travel_Frequently": "Travel Frequently"}
AGE_ORDER = ["18-25", "26-35", "36-45", "46-55", "56+"]
TENURE_ORDER = ["0-2", "3-5", "6-10", "11-20", "21+"]
CAREER_ORDER = ["Early (0-5 yrs)", "Mid (6-15 yrs)", "Senior (16+ yrs)"]
PROMO_ORDER = ["0", "1-2", "3-5", "6+"]
DISTANCE_ORDER = ["1-5", "6-10", "11-20", "21+"]
SMALL_GROUP = 30


def load_data(path=DATA_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    # Validation: usable 0/1 labels, key fields present, no duplicates, tidy text
    df = df.dropna(subset=["Attrition", "Department", "JobRole", "Age", "YearsAtCompany"])
    df = df[df["Attrition"].isin([0, 1])].drop_duplicates().reset_index(drop=True)
    for col in ["Department", "JobRole"]:
        df[col] = df[col].str.strip()
    df["Attrition"] = df["Attrition"].astype(int)
    df["BusinessTravel"] = df["BusinessTravel"].map(TRAVEL)
    df["EducationLevel"] = df["Education"].map(EDUCATION)
    df["AgeGroup"] = pd.cut(df["Age"], [0, 25, 35, 45, 55, 200], labels=AGE_ORDER)
    df["TenureBand"] = pd.cut(df["YearsAtCompany"], [-1, 2, 5, 10, 20, 200], labels=TENURE_ORDER)
    df["CareerStage"] = pd.cut(df["TotalWorkingYears"], [-1, 5, 15, 200], labels=CAREER_ORDER)
    df["PromotionGap"] = pd.cut(df["YearsSinceLastPromotion"], [-1, 0, 2, 5, 200], labels=PROMO_ORDER)
    df["DistanceBand"] = pd.cut(df["DistanceFromHome"], [0, 5, 10, 20, 2000], labels=DISTANCE_ORDER)
    return df


def rate(df: pd.DataFrame) -> float:
    """Attrition rate in percent (0 for an empty selection)."""
    return float(df["Attrition"].mean() * 100) if len(df) else 0.0


def summarise(df: pd.DataFrame, by) -> pd.DataFrame:
    out = df.groupby(by, observed=True)["Attrition"].agg(Employees="size", Exits="sum").reset_index()
    out["Rate"] = (out["Exits"] / out["Employees"] * 100).round(1)
    return out


def early_tenure_rate(df: pd.DataFrame, years: int = 2) -> float:
    return rate(df[df["YearsAtCompany"] <= years])


def workload_index(df: pd.DataFrame):
    """Rate with overtime or frequent travel divided by rate with neither."""
    exposed = (df["OverTime"] == "Yes") | (df["BusinessTravel"] == "Travel Frequently")
    base = rate(df[~exposed])
    if not exposed.any() or base == 0:
        return None
    return rate(df[exposed]) / base
