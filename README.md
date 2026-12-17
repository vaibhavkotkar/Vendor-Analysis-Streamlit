# Vendor Analysis & Retail Sales Streamlit Dashboard

Interactive pure-Python **Streamlit** analytics dashboard built on `simple_retail_data/retail_sales.csv`, featuring dropdown filters, KPI metrics, pie charts, a searchable table view with CSV export, and a side-by-side Python code viewer.

## Files

- `retail_dashboard.py` — Main pure-Python Streamlit dashboard (Dropdown Filters, KPI Metrics, Category & Region Pie Charts, Detailed & Summary Table View)
- `simple_retail_data/retail_sales.csv` — Clean 800-row retail sales dataset
- `simple_retail_data/generate_data.py` — Dataset generator script
- `requirements.txt` — Python dependencies for Streamlit Community Cloud

## Run Locally

```bash
pip install -r requirements.txt
streamlit run retail_dashboard.py
```

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub (`Vendor-Analysis-Streamlit`).
2. Go to [share.streamlit.io](https://share.streamlit.io), select your repository, and set **Main file path** to `retail_dashboard.py`.
3. Click **Deploy**.
