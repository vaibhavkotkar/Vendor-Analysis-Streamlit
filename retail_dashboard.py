from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# -----------------------------------------------------------------------------
# 1. PAGE CONFIGURATION
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Retails Sales Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_FILE = Path(__file__).resolve().parent / "simple_retail_data" / "retail_sales.csv"


# -----------------------------------------------------------------------------
# 2. DATA LOADING & FORMATTING FUNCTIONS
# -----------------------------------------------------------------------------
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA_FILE, parse_dates=["Order_Date"])
    df["Order_Month"] = df["Order_Date"].dt.to_period("M").astype(str)
    df["Profit_Margin_Pct"] = (df["Profit_INR"] / df["Revenue_INR"] * 100.0).round(2)
    return df


def format_inr(value: float) -> str:
    if pd.isna(value):
        return "₹0"
    sign = "-" if value < 0 else ""
    amount = abs(value)
    if amount >= 1e7:
        return f"{sign}₹{amount / 1e7:,.2f} Cr"
    if amount >= 1e5:
        return f"{sign}₹{amount / 1e5:,.2f} L"
    return f"{sign}₹{amount:,.0f}"


def style_chart(fig: go.Figure, title: str, height: int = 380) -> go.Figure:
    fig.update_layout(
        title=title,
        height=height,
        margin=dict(l=14, r=14, t=46, b=20),
    )
    return fig


# -----------------------------------------------------------------------------
# 3. DASHBOARD VISUALS (METRICS, PIE CHARTS, TABLE VIEW)
# -----------------------------------------------------------------------------
def render_dashboard(fdf: pd.DataFrame) -> None:
    if fdf.empty:
        st.warning("No orders match the selected dropdown filters.")
        return

    # --- Metrics (KPI Cards) ---
    total_revenue = fdf["Revenue_INR"].sum()
    total_profit = fdf["Profit_INR"].sum()
    profit_margin = (total_profit / total_revenue * 100.0) if total_revenue else 0.0
    avg_order_value = fdf["Revenue_INR"].mean()
    avg_rating = fdf["Customer_Rating"].mean()
    avg_delivery = fdf["Delivery_Days"].mean()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Revenue", format_inr(total_revenue), f"{len(fdf):,} orders", border=True)
    col2.metric("Total Profit", format_inr(total_profit), f"{profit_margin:.1f}% margin", border=True)
    col3.metric("Avg Order Value", format_inr(avg_order_value), f"{int(fdf['Quantity'].sum()):,} units", border=True)
    col4.metric("Avg Rating", f"{avg_rating:.2f} / 5.0", f"Delivery: {avg_delivery:.1f} days", border=True)

    st.divider()

    # --- Pie Charts ---
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        cat_df = (
            fdf.groupby("Category", as_index=False)["Revenue_INR"]
            .sum()
            .sort_values("Revenue_INR", ascending=False)
        )
        fig_cat = px.pie(
            cat_df,
            names="Category",
            values="Revenue_INR",
            color_discrete_sequence=["#2563EB", "#0D9488", "#F59E0B", "#7C3AED"],
        )
        fig_cat.update_traces(textposition="inside", textinfo="percent+label")
        style_chart(fig_cat, "Revenue Share by Category (Pie Chart)")
        st.plotly_chart(fig_cat, width="stretch")

    with chart_col2:
        reg_df = (
            fdf.groupby("Region", as_index=False)["Revenue_INR"]
            .sum()
            .sort_values("Revenue_INR", ascending=False)
        )
        fig_reg = px.pie(
            reg_df,
            names="Region",
            values="Revenue_INR",
            hole=0.38,
            color_discrete_sequence=["#0F172A", "#2563EB", "#10B981", "#D97706"],
        )
        fig_reg.update_traces(textposition="inside", textinfo="percent+label")
        style_chart(fig_reg, "Revenue Share by Region (Pie Chart)")
        st.plotly_chart(fig_reg, width="stretch")

    st.divider()

    # --- Table View ---
    st.subheader("Table View")
    tab_orders, tab_summary = st.tabs(["Detailed Orders Table", "Category & Supplier Summary Table"])

    with tab_orders:
        search_col, download_col = st.columns([3, 1])
        with search_col:
            query = st.text_input(
                "Search Table",
                placeholder="Search by Order ID, Product, or Supplier...",
                label_visibility="collapsed",
            )

        view_df = fdf.copy()
        if query.strip():
            q = query.strip().lower()
            view_df = view_df[
                view_df["Order_ID"].str.lower().str.contains(q, na=False)
                | view_df["Product"].str.lower().str.contains(q, na=False)
                | view_df["Supplier"].str.lower().str.contains(q, na=False)
            ]

        with download_col:
            st.download_button(
                "Download CSV",
                data=view_df.to_csv(index=False).encode("utf-8"),
                file_name="filtered_retail_sales.csv",
                mime="text/csv",
                width="stretch",
            )

        display_cols = [
            "Order_ID",
            "Order_Date",
            "Region",
            "Customer_Segment",
            "Category",
            "Product",
            "Supplier",
            "Quantity",
            "Unit_Price_INR",
            "Discount_Pct",
            "Revenue_INR",
            "Profit_INR",
            "Profit_Margin_Pct",
            "Delivery_Days",
            "Customer_Rating",
            "Order_Status",
        ]
        st.caption(f"Showing {len(view_df):,} rows")
        st.dataframe(
            view_df[display_cols].style.format(
                {
                    "Order_Date": lambda d: d.strftime("%Y-%m-%d") if pd.notna(d) else "",
                    "Unit_Price_INR": "₹{:,.0f}",
                    "Discount_Pct": "{:.0f}%",
                    "Revenue_INR": "₹{:,.0f}",
                    "Profit_INR": "₹{:,.0f}",
                    "Profit_Margin_Pct": "{:.1f}%",
                    "Customer_Rating": "{:.1f}",
                }
            ),
            width="stretch",
            hide_index=True,
            height=420,
        )

    with tab_summary:
        summary_df = (
            fdf.groupby(["Category", "Supplier"], as_index=False)
            .agg(
                Orders=("Order_ID", "count"),
                Units_Sold=("Quantity", "sum"),
                Revenue_INR=("Revenue_INR", "sum"),
                Profit_INR=("Profit_INR", "sum"),
                Avg_Delivery_Days=("Delivery_Days", "mean"),
                Avg_Rating=("Customer_Rating", "mean"),
            )
            .sort_values("Revenue_INR", ascending=False)
        )
        summary_df["Margin_Pct"] = summary_df["Profit_INR"] / summary_df["Revenue_INR"] * 100.0
        st.dataframe(
            summary_df.style.format(
                {
                    "Orders": "{:,}",
                    "Units_Sold": "{:,}",
                    "Revenue_INR": "₹{:,.0f}",
                    "Profit_INR": "₹{:,.0f}",
                    "Margin_Pct": "{:.1f}%",
                    "Avg_Delivery_Days": "{:.1f} d",
                    "Avg_Rating": "{:.2f}",
                }
            ),
            width="stretch",
            hide_index=True,
            height=380,
        )


# -----------------------------------------------------------------------------
# 4. MAIN APP & DROPDOWN FILTERS
# -----------------------------------------------------------------------------
def main() -> None:
    df = load_data()

    with st.sidebar:
        st.header("Dropdown Filters")

        sel_region = st.selectbox("Region", ["All"] + sorted(df["Region"].unique().tolist()))
        sel_category = st.selectbox("Category", ["All"] + sorted(df["Category"].unique().tolist()))
        sel_segment = st.selectbox("Customer Segment", ["All"] + sorted(df["Customer_Segment"].unique().tolist()))
        sel_supplier = st.selectbox("Supplier", ["All"] + sorted(df["Supplier"].unique().tolist()))
        sel_status = st.selectbox("Order Status", ["All"] + sorted(df["Order_Status"].unique().tolist()))

        min_date, max_date = df["Order_Date"].min().date(), df["Order_Date"].max().date()
        date_range = st.date_input("Date Range", value=(min_date, max_date), min_value=min_date, max_value=max_date)
        if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
            date_range = (min_date, max_date)

        st.divider()
        show_code = st.toggle("Show Python Code Side-by-Side", value=False)

    # Filter dataframe using dropdown selections
    fdf = df[
        (df["Order_Date"] >= pd.Timestamp(date_range[0]))
        & (df["Order_Date"] <= pd.Timestamp(date_range[1]))
    ].copy()
    if sel_region != "All":
        fdf = fdf[fdf["Region"] == sel_region]
    if sel_category != "All":
        fdf = fdf[fdf["Category"] == sel_category]
    if sel_segment != "All":
        fdf = fdf[fdf["Customer_Segment"] == sel_segment]
    if sel_supplier != "All":
        fdf = fdf[fdf["Supplier"] == sel_supplier]
    if sel_status != "All":
        fdf = fdf[fdf["Order_Status"] == sel_status]

    st.title("Retail Sales Analytics Dashboard")
    st.caption(
        f"Pure Python Streamlit Dashboard | Dataset: simple_retail_data/retail_sales.csv | "
        f"Showing {len(fdf):,} of {len(df):,} orders | Revenue: {format_inr(fdf['Revenue_INR'].sum())}"
    )

    if show_code:
        left_col, right_col = st.columns([1.4, 1.0], gap="large")
        with left_col:
            render_dashboard(fdf)
        with right_col:
            st.subheader("Complete Python Code")
            source_code = Path(__file__).read_text(encoding="utf-8")
            with st.container(height=800):
                st.code(source_code, language="python", line_numbers=True)
    else:
        render_dashboard(fdf)


if __name__ == "__main__":
    main()
