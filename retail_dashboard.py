import hmac
import os
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# -----------------------------------------------------------------------------
# 1. PAGE CONFIGURATION (Auto sidebar: expanded on laptop, collapsed on mobile)
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Retail Sales Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="auto",
)

DATA_FILE = Path(__file__).resolve().parent / "simple_retail_data" / "retail_sales.csv"


def apply_responsive_styles() -> None:
    """Apply responsive CSS so metrics, charts, and tables auto-adjust on mobile and laptop."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.25rem;
            padding-bottom: 1.5rem;
            padding-left: 1.5rem;
            padding-right: 1.5rem;
            max-width: 100%;
        }

        /* Tablet & small laptop: wrap 4-column metric rows neatly into 2x2 */
        @media (max-width: 1100px) {
            div[data-testid="stHorizontalBlock"] {
                flex-wrap: wrap !important;
                gap: 0.75rem !important;
            }
            div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
                flex: 1 1 46% !important;
                min-width: 240px !important;
            }
        }

        /* Mobile phones: maximize width, compact padding, readable KPI font size */
        @media (max-width: 768px) {
            .block-container {
                padding-top: 0.75rem;
                padding-left: 0.75rem;
                padding-right: 0.75rem;
            }
            h1 {
                font-size: 1.45rem !important;
            }
            div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
                flex: 1 1 100% !important;
                min-width: 100% !important;
            }
            div[data-testid="stMetricValue"] {
                font-size: 1.25rem !important;
            }
            div[data-testid="stMetricLabel"] {
                font-size: 0.82rem !important;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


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


def style_pie_chart(fig: go.Figure, title: str) -> go.Figure:
    """Configure Pie chart layout with bottom legend so it fits cleanly on mobile and laptop."""
    fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
        insidetextorientation="radial",
    )
    fig.update_layout(
        title=dict(text=title, x=0.0, font=dict(size=15)),
        height=360,
        margin=dict(l=8, r=8, t=46, b=44),
        uniformtext_minsize=10,
        uniformtext_mode="hide",
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.05,
            xanchor="center",
            x=0.5,
        ),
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
    plotly_config = {"responsive": True, "displayModeBar": False}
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
        style_pie_chart(fig_cat, "Revenue Share by Category")
        st.plotly_chart(fig_cat, width="stretch", config=plotly_config)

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
        style_pie_chart(fig_reg, "Revenue Share by Region")
        st.plotly_chart(fig_reg, width="stretch", config=plotly_config)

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
        st.caption(f"Showing {len(view_df):,} rows (scroll horizontally on mobile)")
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
            height=400,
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


def render_bar_chart_page(fdf: pd.DataFrame) -> None:
    """Render Page 2 with one responsive Bar Chart and simple dropdown controls."""
    if fdf.empty:
        st.warning("No orders match the selected dropdown filters.")
        return

    st.subheader("Bar Chart Analysis")
    ctrl_col1, ctrl_col2 = st.columns(2)
    with ctrl_col1:
        group_by = st.selectbox(
            "Group Bar Chart By",
            ["Category", "Product", "Region", "Supplier", "Customer_Segment"],
            index=0,
        )
    with ctrl_col2:
        metric_label = st.selectbox(
            "Select Value",
            ["Revenue (₹)", "Profit (₹)", "Units Sold"],
            index=0,
        )

    metric_col_map = {
        "Revenue (₹)": "Revenue_INR",
        "Profit (₹)": "Profit_INR",
        "Units Sold": "Quantity",
    }
    value_col = metric_col_map[metric_label]

    bar_df = (
        fdf.groupby(group_by, as_index=False)[value_col]
        .sum()
        .sort_values(value_col, ascending=False)
    )

    fig_bar = px.bar(
        bar_df,
        x=group_by,
        y=value_col,
        color=group_by,
        text_auto=".2s",
    )
    fig_bar.update_layout(
        title=dict(text=f"{metric_label} by {group_by}", x=0.0, font=dict(size=15)),
        height=430,
        margin=dict(l=10, r=10, t=46, b=30),
        showlegend=False,
        xaxis_title=group_by,
        yaxis_title=metric_label,
    )
    st.plotly_chart(
        fig_bar,
        width="stretch",
        config={"responsive": True, "displayModeBar": False},
    )


def _get_editor_password() -> str:
    """Read editor password from Streamlit Secrets, environment variable, or default fallback."""
    try:
        if "EDITOR_PASSWORD" in st.secrets:
            return str(st.secrets["EDITOR_PASSWORD"])
    except Exception:
        pass
    return os.environ.get("EDITOR_PASSWORD", "admin123")


def render_code_editor_page() -> None:
    """Render a password-protected Python code editor that saves and applies live changes."""
    st.subheader("Live Python Code Editor")

    if not st.session_state.get("editor_unlocked", False):
        st.info("This tab is password-protected. Enter the editor password to open and edit the code.")
        with st.form("editor_unlock_form"):
            entered_pw = st.text_input("Editor Password", type="password", placeholder="Enter password")
            submitted = st.form_submit_button("Unlock Editor", type="primary")
        if submitted:
            if hmac.compare_digest(entered_pw, _get_editor_password()):
                st.session_state["editor_unlocked"] = True
                st.rerun()
            else:
                st.error("Incorrect password. Please try again.")
        return

    app_path = Path(__file__).resolve()
    disk_code = app_path.read_text(encoding="utf-8")

    top_info, lock_col = st.columns([3, 1])
    with top_info:
        st.info(
            "Edit the Python code below and click **Save & Apply Changes**. "
            "Syntax is checked automatically before saving so the dashboard won't break on typos."
        )
    with lock_col:
        if st.button("Lock Editor", width="stretch"):
            st.session_state["editor_unlocked"] = False
            st.rerun()

    if "editor_code" not in st.session_state:
        st.session_state["editor_code"] = disk_code

    edited_code = st.text_area(
        "Edit retail_dashboard.py",
        key="editor_code",
        height=520,
        label_visibility="collapsed",
    )

    b1, b2, b3, b4 = st.columns(4)
    with b1:
        if st.button("Save & Apply Changes", type="primary", width="stretch"):
            try:
                compile(edited_code, str(app_path), "exec")
            except SyntaxError as err:
                st.error(f"Syntax error on line {err.lineno}: {err.msg}")
            else:
                st.session_state["previous_saved_code"] = disk_code
                app_path.write_text(edited_code, encoding="utf-8")
                st.success("Saved! Updating dashboard...")
                st.rerun()
    with b2:
        if st.button("Reload from Disk", width="stretch"):
            st.session_state["editor_code"] = disk_code
            st.rerun()
    with b3:
        prev_code = st.session_state.get("previous_saved_code")
        if st.button("Undo Last Save", disabled=prev_code is None, width="stretch"):
            app_path.write_text(prev_code, encoding="utf-8")
            st.session_state["editor_code"] = prev_code
            st.session_state["previous_saved_code"] = None
            st.rerun()
    with b4:
        st.download_button(
            "Download .py",
            data=edited_code.encode("utf-8"),
            file_name="retail_dashboard.py",
            mime="text/x-python",
            width="stretch",
        )


# -----------------------------------------------------------------------------
# 4. MAIN APP & DROPDOWN FILTERS
# -----------------------------------------------------------------------------
def main() -> None:
    apply_responsive_styles()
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
        f"Responsive Mobile & Laptop Dashboard | {len(fdf):,} of {len(df):,} orders | "
        f"Revenue: {format_inr(fdf['Revenue_INR'].sum())} | Open top-left menu (>) for Dropdown Filters"
    )

    page_options = ["Overview (Metrics, Pie & Table)", "Bar Chart", "Live Code Editor"]
    page = st.segmented_control(
        "Select Page",
        page_options,
        default=page_options[0],
        width="stretch",
        label_visibility="collapsed",
    )
    if page is None:
        page = page_options[0]

    def render_active_page() -> None:
        if page == page_options[0]:
            render_dashboard(fdf)
        elif page == page_options[1]:
            render_bar_chart_page(fdf)
        else:
            render_code_editor_page()

    if show_code:
        left_col, right_col = st.columns([1.4, 1.0], gap="large")
        with left_col:
            render_active_page()
        with right_col:
            st.subheader("Complete Python Code")
            source_code = Path(__file__).read_text(encoding="utf-8")
            with st.container(height=800):
                st.code(source_code, language="python", line_numbers=True)
    else:
        render_active_page()


if __name__ == "__main__":
    main()
