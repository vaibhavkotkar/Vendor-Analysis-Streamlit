import pandas as pd
import plotly.express as px
import streamlit as st

from utils.charts import PALETTE, style_figure
from utils.data_loader import format_inr


def render_sales_overview(df: pd.DataFrame) -> None:
    """Render the main Retail Sales & Profit Overview dashboard."""
    st.markdown(
        """
        <div class="section-header">
            <h3>Sales &amp; Profit Overview</h3>
            <p>Revenue, profit margins, monthly growth trends, and regional customer breakdown</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if df.empty:
        st.warning("No orders match the selected filters.")
        return

    # 1. KPI Summary Row
    total_rev = df["Revenue_INR"].sum()
    total_profit = df["Profit_INR"].sum()
    margin_pct = (total_profit / total_rev * 100.0) if total_rev > 0 else 0.0
    avg_order = df["Revenue_INR"].mean()
    avg_rating = df["Customer_Rating"].mean()

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Revenue", format_inr(total_rev), f"{len(df):,} orders")
    k2.metric("Total Profit", format_inr(total_profit), f"{margin_pct:.1f}% margin")
    k3.metric("Avg Order Value", format_inr(avg_order), f"{int(df['Quantity'].sum()):,} units sold")
    k4.metric("Avg Customer Rating", f"{avg_rating:.2f} / 5.0", f"Avg Delivery: {df['Delivery_Days'].mean():.1f} days")

    st.markdown("<div style='height: 8px'></div>", unsafe_allow_html=True)

    # 2. Monthly Revenue & Profit Trend
    monthly = (
        df.groupby("Order_Month", as_index=False)
        .agg(
            Revenue_Lakhs=("Revenue_INR", lambda s: s.sum() / 1e5),
            Profit_Lakhs=("Profit_INR", lambda s: s.sum() / 1e5),
        )
        .sort_values("Order_Month")
    )
    fig_trend = px.line(
        monthly,
        x="Order_Month",
        y=["Revenue_Lakhs", "Profit_Lakhs"],
        markers=True,
        color_discrete_map={"Revenue_Lakhs": PALETTE["blue"], "Profit_Lakhs": PALETTE["teal"]},
    )
    style_figure(fig_trend, title="Monthly Revenue & Profit Trend (₹ Lakhs)", height=360, yaxis_title="₹ Lakhs")
    st.plotly_chart(fig_trend, width="stretch")

    # 3. Category Revenue & Regional Segment Mix
    c1, c2 = st.columns(2)
    with c1:
        cat_df = (
            df.groupby("Category", as_index=False)
            .agg(
                Revenue_Lakhs=("Revenue_INR", lambda s: s.sum() / 1e5),
                Profit_Lakhs=("Profit_INR", lambda s: s.sum() / 1e5),
            )
            .sort_values("Revenue_Lakhs", ascending=True)
        )
        fig_cat = px.bar(
            cat_df,
            x="Revenue_Lakhs",
            y="Category",
            orientation="h",
            text_auto=".1f",
            color_discrete_sequence=[PALETTE["blue"]],
        )
        style_figure(fig_cat, title="Revenue by Product Category (₹ Lakhs)", height=350, xaxis_title="Revenue (₹ Lakhs)")
        st.plotly_chart(fig_cat, width="stretch")

    with c2:
        reg_df = (
            df.groupby(["Region", "Customer_Segment"], as_index=False)
            .agg(Revenue_Lakhs=("Revenue_INR", lambda s: s.sum() / 1e5))
        )
        fig_reg = px.bar(
            reg_df,
            x="Region",
            y="Revenue_Lakhs",
            color="Customer_Segment",
            barmode="group",
            color_discrete_sequence=[PALETTE["blue"], PALETTE["teal"], PALETTE["amber"]],
        )
        style_figure(fig_reg, title="Revenue by Region & Customer Segment", height=350, yaxis_title="Revenue (₹ Lakhs)")
        st.plotly_chart(fig_reg, width="stretch")
