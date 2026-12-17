import pandas as pd
import streamlit as st


def render_data_explorer(df: pd.DataFrame) -> None:
    """Render searchable raw data preview and CSV download."""
    st.markdown(
        """
        <div class="section-header">
            <h3>Data Explorer &amp; CSV Export</h3>
            <p>Search, inspect, and download the filtered retail sales orders dataset</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    search = st.text_input("Search by Order ID, Product, or Supplier", placeholder="e.g. ORD-1005, Laptop, or AudioTech")
    view_df = df.copy()
    if search.strip():
        q = search.strip().lower()
        view_df = view_df[
            view_df["Order_ID"].str.lower().str.contains(q, na=False)
            | view_df["Product"].str.lower().str.contains(q, na=False)
            | view_df["Supplier"].str.lower().str.contains(q, na=False)
        ]

    st.caption(f"Showing {len(view_df):,} matching orders ({view_df.shape[1]} columns)")
    st.dataframe(view_df, width="stretch", hide_index=True, height=440)

    st.download_button(
        "Download Filtered Orders (CSV)",
        data=view_df.to_csv(index=False).encode("utf-8"),
        file_name="filtered_retail_sales.csv",
        mime="text/csv",
    )
