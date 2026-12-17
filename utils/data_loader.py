from pathlib import Path
import pandas as pd
import streamlit as st

DATA_PATH = Path(__file__).resolve().parent.parent / "simple_retail_data" / "retail_sales.csv"


def format_inr(value: float) -> str:
    """Format an INR amount cleanly into Cr, Lakhs, or Rupees."""
    if pd.isna(value):
        return "₹0"
    abs_val = abs(value)
    sign = "-" if value < 0 else ""
    if abs_val >= 1e7:
        return f"{sign}₹{abs_val / 1e7:,.2f} Cr"
    if abs_val >= 1e5:
        return f"{sign}₹{abs_val / 1e5:,.2f} L"
    return f"{sign}₹{abs_val:,.0f}"


@st.cache_data
def load_sales_data() -> pd.DataFrame:
    """Load the simple retail sales CSV and add a Month column."""
    df = pd.read_csv(DATA_PATH, parse_dates=["Order_Date"])
    df["Order_Month"] = df["Order_Date"].dt.to_period("M").astype(str)
    df["Profit_Margin_Pct"] = (df["Profit_INR"] / df["Revenue_INR"] * 100.0).round(2)
    return df


def filter_sales_data(
    df: pd.DataFrame,
    date_range: tuple,
    regions: list[str],
    categories: list[str],
    segments: list[str],
    statuses: list[str],
) -> pd.DataFrame:
    """Filter the sales dataframe based on sidebar selections."""
    start_dt, end_dt = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    mask = (
        (df["Order_Date"] >= start_dt)
        & (df["Order_Date"] <= end_dt)
        & (df["Region"].isin(regions))
        & (df["Category"].isin(categories))
        & (df["Customer_Segment"].isin(segments))
        & (df["Order_Status"].isin(statuses))
    )
    return df.loc[mask].copy()
