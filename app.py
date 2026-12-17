from pathlib import Path
import streamlit as st

from utils.data_loader import filter_sales_data, format_inr, load_sales_data
from views.data_explorer import render_data_explorer
from views.products_suppliers import render_products_suppliers
from views.sales_overview import render_sales_overview

BASE_DIR = Path(__file__).resolve().parent

VIEW_FILE_MAP = {
    "Sales & Profit Overview": "views/sales_overview.py",
    "Products & Suppliers": "views/products_suppliers.py",
    "Data Explorer & Export": "views/data_explorer.py",
}

st.set_page_config(
    page_title="Simple Retail Sales Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
    .hero-banner {
        background: linear-gradient(120deg, #0F172A 0%, #2563EB 100%);
        color: #FFFFFF;
        padding: 1.05rem 1.4rem;
        border-radius: 12px;
        margin-bottom: 1.1rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 1rem;
    }
    .hero-title { font-size: 1.35rem; font-weight: 700; margin: 0; }
    .hero-sub { font-size: 0.85rem; color: #DBEAFE; margin: 0.2rem 0 0 0; }
    .hero-pill {
        background: rgba(255,255,255,0.16);
        border: 1px solid rgba(255,255,255,0.28);
        padding: 0.42rem 0.85rem;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 600;
    }
    .section-header h3 { margin: 0; font-size: 1.15rem; font-weight: 700; color: #0F172A; }
    .section-header p { margin: 0.15rem 0 0.85rem 0; font-size: 0.84rem; color: #64748B; }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        padding: 0.85rem 1rem;
        border-radius: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def main() -> None:
    df = load_sales_data()

    with st.sidebar:
        st.markdown("### Navigation")
        selected_page = st.radio(
            "Select Page",
            list(VIEW_FILE_MAP.keys()),
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown("### Filters")
        min_dt = df["Order_Date"].min().date()
        max_dt = df["Order_Date"].max().date()
        date_range = st.date_input(
            "Order Date Range",
            value=(min_dt, max_dt),
            min_value=min_dt,
            max_value=max_dt,
        )
        if not isinstance(date_range, (tuple, list)) or len(date_range) != 2:
            date_range = (min_dt, max_dt)

        all_regions = sorted(df["Region"].unique().tolist())
        sel_regions = st.multiselect("Region", all_regions, default=all_regions)

        all_cats = sorted(df["Category"].unique().tolist())
        sel_cats = st.multiselect("Category", all_cats, default=all_cats)

        all_segs = sorted(df["Customer_Segment"].unique().tolist())
        sel_segs = st.multiselect("Customer Segment", all_segs, default=all_segs)

        all_stat = sorted(df["Order_Status"].unique().tolist())
        sel_stat = st.multiselect("Order Status", all_stat, default=all_stat)

        st.divider()
        st.markdown("### Python Code View")
        show_code = st.toggle("Show Python Code Side-by-Side", value=True)

    filtered_df = filter_sales_data(
        df=df,
        date_range=date_range,
        regions=sel_regions,
        categories=sel_cats,
        segments=sel_segs,
        statuses=sel_stat,
    )

    st.markdown(
        f"""
        <div class="hero-banner">
            <div>
                <div class="hero-title">Retail Electronics &amp; Gadgets Sales Dashboard</div>
                <div class="hero-sub">Simple Single-Table Dataset (retail_sales.csv) &bull; {len(filtered_df):,} of {len(df):,} Orders Selected</div>
            </div>
            <div class="hero-pill">Total Revenue: {format_inr(filtered_df['Revenue_INR'].sum())}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    def _render_active_view() -> None:
        if selected_page == "Sales & Profit Overview":
            render_sales_overview(filtered_df)
        elif selected_page == "Products & Suppliers":
            render_products_suppliers(filtered_df)
        elif selected_page == "Data Explorer & Export":
            render_data_explorer(filtered_df)

    if show_code:
        dash_col, code_col = st.columns([1.4, 1.0], gap="large")
        with dash_col:
            _render_active_view()
        with code_col:
            active_file = VIEW_FILE_MAP[selected_page]
            code_files = {
                f"Active View ({active_file})": active_file,
                "Main App (app.py)": "app.py",
                "Data Loader (utils/data_loader.py)": "utils/data_loader.py",
                "Chart Styling (utils/charts.py)": "utils/charts.py",
                "Data Generator (simple_retail_data/generate_data.py)": "simple_retail_data/generate_data.py",
            }
            st.markdown(
                """
                <div class="section-header">
                    <h3>Python Code (Side-by-Side)</h3>
                    <p>Clean, easy-to-read Python code for this visual</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            chosen = st.selectbox(
                "Choose Python File",
                list(code_files.keys()),
                key=f"code_select_{selected_page}",
                label_visibility="collapsed",
            )
            rel_path = code_files[chosen]
            source = (BASE_DIR / rel_path).read_text(encoding="utf-8")
            with st.container(height=780):
                st.code(source, language="python", line_numbers=True)
            st.download_button(
                f"Download {Path(rel_path).name}",
                data=source.encode("utf-8"),
                file_name=Path(rel_path).name,
                mime="text/x-python",
            )
    else:
        _render_active_view()


if __name__ == "__main__":
    main()
