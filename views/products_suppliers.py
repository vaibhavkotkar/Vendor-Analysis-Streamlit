import pandas as pd
import plotly.express as px
import streamlit as st

from utils.charts import PALETTE, style_figure


def render_products_suppliers(df: pd.DataFrame) -> None:
    """Render Product Leaderboard, Supplier Scorecard, and Discount vs Margin analysis."""
    st.markdown(
        """
        <div class="section-header">
            <h3>Product &amp; Supplier Performance</h3>
            <p>Top-selling products, supplier reliability &amp; delivery speed, and discount impact on profit margin</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if df.empty:
        st.warning("No orders match the selected filters.")
        return

    c1, c2 = st.columns([1.2, 1.0])

    with c1:
        prod_df = (
            df.groupby(["Product", "Category"], as_index=False)
            .agg(
                Orders=("Order_ID", "count"),
                Units=("Quantity", "sum"),
                Revenue_Lakhs=("Revenue_INR", lambda s: s.sum() / 1e5),
                Profit_Lakhs=("Profit_INR", lambda s: s.sum() / 1e5),
                Avg_Rating=("Customer_Rating", "mean"),
            )
            .sort_values("Revenue_Lakhs", ascending=True)
        )
        fig_prod = px.bar(
            prod_df,
            x="Revenue_Lakhs",
            y="Product",
            color="Category",
            orientation="h",
            hover_data=["Units", "Profit_Lakhs", "Avg_Rating"],
        )
        style_figure(fig_prod, title="Product Revenue Leaderboard (₹ Lakhs)", height=420, xaxis_title="Revenue (₹ Lakhs)")
        st.plotly_chart(fig_prod, width="stretch")

    with c2:
        sup_df = (
            df.groupby("Supplier", as_index=False)
            .agg(
                Orders=("Order_ID", "count"),
                Revenue_Lakhs=("Revenue_INR", lambda s: s.sum() / 1e5),
                Avg_Delivery_Days=("Delivery_Days", "mean"),
                Avg_Rating=("Customer_Rating", "mean"),
                Return_Pct=("Order_Status", lambda s: (s == "Returned").mean() * 100.0),
            )
        )
        fig_sup = px.scatter(
            sup_df,
            x="Avg_Delivery_Days",
            y="Avg_Rating",
            size="Revenue_Lakhs",
            color="Supplier",
            hover_name="Supplier",
            hover_data={"Orders": True, "Return_Pct": ":.1f", "Revenue_Lakhs": ":.2f"},
            size_max=40,
        )
        style_figure(
            fig_sup,
            title="Supplier Delivery Speed vs Customer Rating",
            height=420,
            xaxis_title="Avg Delivery Days (Lower is Faster)",
            yaxis_title="Avg Rating (Out of 5.0)",
        )
        st.plotly_chart(fig_sup, width="stretch")

    # Discount vs Profit Margin & Supplier Summary Table
    c3, c4 = st.columns(2)
    with c3:
        disc_df = (
            df.groupby("Discount_Pct", as_index=False)
            .agg(
                Orders=("Order_ID", "count"),
                Avg_Margin_Pct=("Profit_Margin_Pct", "mean"),
            )
            .sort_values("Discount_Pct")
        )
        disc_df["Discount_Label"] = disc_df["Discount_Pct"].astype(str) + "%"
        fig_d = px.bar(
            disc_df,
            x="Discount_Label",
            y="Avg_Margin_Pct",
            text_auto=".1f",
            color_discrete_sequence=[PALETTE["amber"]],
        )
        style_figure(fig_d, title="Average Profit Margin % by Discount Tier", height=320, xaxis_title="Discount", yaxis_title="Avg Margin %")
        st.plotly_chart(fig_d, width="stretch")

    with c4:
        st.markdown("#### Supplier Summary Table")
        st.dataframe(
            sup_df.sort_values("Revenue_Lakhs", ascending=False).style.format(
                {
                    "Orders": "{:,}",
                    "Revenue_Lakhs": "₹{:.2f} L",
                    "Avg_Delivery_Days": "{:.1f} d",
                    "Avg_Rating": "{:.2f} ★",
                    "Return_Pct": "{:.1f}%",
                }
            ),
            width="stretch",
            hide_index=True,
            height=280,
        )
