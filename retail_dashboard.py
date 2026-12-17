import hmac
import json
import os
from pathlib import Path
import re
import tempfile
import time
import tomllib
import urllib.error
import urllib.request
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

    # --- Bar Chart on Overview Page ---
    prod_bar_df = (
        fdf.groupby("Product", as_index=False)
        .agg(Revenue_INR=("Revenue_INR", "sum"), Profit_INR=("Profit_INR", "sum"))
        .sort_values("Revenue_INR", ascending=False)
    )
    fig_overview_bar = px.bar(
        prod_bar_df,
        x="Product",
        y="Revenue_INR",
        color="Profit_INR",
        color_continuous_scale="Teal",
        text_auto=".2s",
    )
    fig_overview_bar.update_layout(
        title=dict(text="Revenue by Product (Bar Chart)", x=0.0, font=dict(size=15)),
        height=390,
        margin=dict(l=10, r=10, t=46, b=30),
        xaxis_title="Product",
        yaxis_title="Revenue (₹)",
        coloraxis_colorbar=dict(title="Profit (₹)"),
    )
    st.plotly_chart(fig_overview_bar, width="stretch", config=plotly_config)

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


AI_PROVIDERS = {
    "Gemini (Google)": {
        "env_key": "GEMINI_API_KEY",
        "models": ["gemini-3.8-flash", "gemini-3.1-pro-preview", "gemini-2.5-flash"],
    },
    "ChatGPT (OpenAI)": {
        "env_key": "OPENAI_API_KEY",
        "models": ["gpt-4o-mini", "gpt-4o"],
    },
    "Claude (Anthropic)": {
        "env_key": "ANTHROPIC_API_KEY",
        "models": ["claude-sonnet-4-20250514", "claude-3-5-haiku-latest"],
    },
}


SECRETS_FILE = Path(__file__).resolve().parent / ".streamlit" / "secrets.toml"
SECRETS_CANDIDATES = [
    SECRETS_FILE,
    Path.home() / ".retail_dashboard_secrets.toml",
    Path(tempfile.gettempdir()) / "retail_dashboard_secrets.toml",
]


def _load_local_secrets() -> dict[str, str]:
    """Read key/value secrets from writable secrets files if present."""
    merged: dict[str, str] = {}
    for candidate in reversed(SECRETS_CANDIDATES):
        if candidate.exists():
            try:
                data = tomllib.loads(candidate.read_text(encoding="utf-8"))
                for k, v in data.items():
                    merged[str(k)] = str(v)
            except Exception:
                pass
    return merged


def _save_secret_key(key: str, value: str) -> str:
    """Persist or remove a secret key safely (supports local disk and read-only Streamlit Cloud)."""
    clean_val = value.strip()
    session_k = f"session_secret_{key}"
    removed_k = f"removed_secret_{key}"

    if clean_val:
        st.session_state[session_k] = clean_val
        st.session_state[removed_k] = False
    else:
        st.session_state.pop(session_k, None)
        st.session_state[removed_k] = True

    secrets_map = _load_local_secrets()
    if clean_val:
        secrets_map[key] = clean_val
    else:
        secrets_map.pop(key, None)

    content = "\n".join(f"{k} = {json.dumps(v)}" for k, v in sorted(secrets_map.items()))
    if content:
        content += "\n"

    for candidate in SECRETS_CANDIDATES:
        try:
            candidate.parent.mkdir(parents=True, exist_ok=True)
            candidate.write_text(content, encoding="utf-8")
            return "cloud_home" if candidate != SECRETS_FILE else "local"
        except OSError:
            continue

    return "session"


def _get_secret_or_env(key: str, default: str = "") -> str:
    """Read a secret from session state, local secrets files, Streamlit Secrets, or env var."""
    if st.session_state.get(f"removed_secret_{key}", False):
        return os.environ.get(key, default)

    session_val = st.session_state.get(f"session_secret_{key}", "")
    if session_val:
        return str(session_val)

    local_secrets = _load_local_secrets()
    if key in local_secrets and local_secrets[key]:
        return local_secrets[key]

    if SECRETS_FILE.exists():
        return os.environ.get(key, default)

    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return os.environ.get(key, default)


def _write_dashboard_code(app_path: Path, code_text: str) -> bool:
    """Write updated code to disk; return False cleanly if mounted read-only on Cloud."""
    try:
        app_path.write_text(code_text, encoding="utf-8")
        return True
    except OSError:
        return False


def _strip_code_fences(raw_text: str) -> str:
    """Remove optional ```python ... ``` markdown fences from an LLM response."""
    match = re.search(r"```(?:python)?\s*(.*?)```", raw_text, flags=re.DOTALL)
    if match:
        return match.group(1).strip()
    return raw_text.strip()


class APIStatusError(RuntimeError):
    """HTTP error raised by an AI provider with its numeric status code."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"HTTP {status_code}: {detail}")


def _post_json(url: str, headers: dict[str, str], payload: dict) -> dict:
    """Send a JSON POST request using Python standard library urllib."""
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")
        raise APIStatusError(err.code, detail[:300]) from err


def _invoke_single_model(
    provider: str,
    model: str,
    api_key: str,
    system_prompt: str,
    user_prompt: str,
) -> str:
    """Send a single completion request to the specified provider and model."""
    if provider == "Gemini (Google)":
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent?key={api_key}"
        )
        data = _post_json(
            url,
            headers={},
            payload={
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"parts": [{"text": user_prompt}]}],
                "generationConfig": {"temperature": 0.2},
            },
        )
        return data["candidates"][0]["content"]["parts"][0]["text"]
    if provider == "ChatGPT (OpenAI)":
        data = _post_json(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            payload={
                "model": model,
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
        )
        return data["choices"][0]["message"]["content"]
    if provider == "Claude (Anthropic)":
        data = _post_json(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"},
            payload={
                "model": model,
                "max_tokens": 8192,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_prompt}],
            },
        )
        return data["content"][0]["text"]
    raise ValueError(f"Unsupported AI provider: {provider}")


def _call_ai_code_assistant(
    provider: str,
    model: str,
    api_key: str,
    current_code: str,
    instruction: str,
) -> tuple[str, str]:
    """Call AI provider with automatic retry and fallback on HTTP 429/404."""
    system_prompt = (
        "You are an expert Python & Streamlit developer. Update the provided single-file "
        "Streamlit dashboard script according to the user's request. Keep existing features, "
        "password protection, and responsive layout intact unless asked to change them. "
        "Return ONLY the complete valid Python code without explanations."
    )
    user_prompt = (
        f"Requested change:\n{instruction}\n\n"
        f"Current retail_dashboard.py:\n```python\n{current_code}\n```"
    )

    candidate_models = [model]
    for fallback in AI_PROVIDERS[provider]["models"]:
        if fallback not in candidate_models:
            candidate_models.append(fallback)

    last_err: Exception | None = None
    for idx, candidate in enumerate(candidate_models):
        attempts = 2 if idx == len(candidate_models) - 1 else 1
        for attempt in range(attempts):
            try:
                raw = _invoke_single_model(provider, candidate, api_key, system_prompt, user_prompt)
                return _strip_code_fences(raw), candidate
            except APIStatusError as err:
                last_err = err
                if err.status_code == 429 and attempt == 0 and attempts > 1:
                    time.sleep(2.0)
                    continue
                if err.status_code in (404, 429):
                    break
                raise

    if isinstance(last_err, APIStatusError) and last_err.status_code == 429:
        raise RuntimeError(
            "Quota / rate limit reached (HTTP 429) on all models for this API key. "
            "Check your Google AI Studio / provider billing & quota at aistudio.google.com/rate-limit, "
            "wait 60 seconds, or switch to ChatGPT / Claude."
        ) from last_err
    raise last_err if last_err else RuntimeError("AI request failed.")


def render_code_editor_page() -> None:
    """Render a password-protected Python code editor with Gemini/ChatGPT/Claude AI assistant."""
    st.subheader("Live Python Code Editor")

    if not st.session_state.get("editor_unlocked", False):
        st.info("This tab is password-protected. Enter the editor password to open and edit the code.")
        with st.form("editor_unlock_form"):
            entered_pw = st.text_input("Editor Password", type="password", placeholder="Enter password")
            submitted = st.form_submit_button("Unlock Editor", type="primary")
        if submitted:
            if hmac.compare_digest(entered_pw, _get_secret_or_env("EDITOR_PASSWORD", "vbk")):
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
            "Use the **AI Code Assistant** (Gemini, ChatGPT, or Claude) or edit Python directly below, "
            "then click **Save & Apply Changes**."
        )
    with lock_col:
        if st.button("Lock Editor", width="stretch"):
            st.session_state["editor_unlocked"] = False
            st.rerun()

    if "editor_code" not in st.session_state:
        st.session_state["editor_code"] = disk_code

    # --- AI Code Assistant (Gemini / ChatGPT / Claude) ---
    with st.expander("AI Code Assistant (Gemini / ChatGPT / Claude)", expanded=True):
        provider_list = list(AI_PROVIDERS.keys())
        saved_provider = _get_secret_or_env("SELECTED_AI_PROVIDER", provider_list[0])
        if saved_provider not in provider_list:
            saved_provider = provider_list[0]

        ai_c1, ai_c2 = st.columns(2)
        with ai_c1:
            provider = st.selectbox(
                "AI Provider",
                provider_list,
                index=provider_list.index(saved_provider),
                key="ai_provider_select",
            )
        cfg = AI_PROVIDERS[provider]
        env_key_name = cfg["env_key"]
        model_options = cfg["models"] + ["Custom model..."]

        saved_model = _get_secret_or_env("SELECTED_AI_MODEL", cfg["models"][0])
        if provider == saved_provider:
            if saved_model in cfg["models"]:
                default_model_idx = model_options.index(saved_model)
                default_custom = cfg["models"][0]
            else:
                default_model_idx = model_options.index("Custom model...")
                default_custom = saved_model
        else:
            default_model_idx = 0
            default_custom = cfg["models"][0]

        with ai_c2:
            model_choice = st.selectbox(
                "Model",
                model_options,
                index=default_model_idx,
                key=f"ai_model_select_{provider}",
            )
        if model_choice == "Custom model...":
            model = (
                st.text_input(
                    "Enter Custom Model ID",
                    value=default_custom,
                    key=f"ai_custom_model_{provider}",
                ).strip()
                or cfg["models"][0]
            )
        else:
            model = model_choice

        if provider != saved_provider or model != saved_model:
            _save_secret_key("SELECTED_AI_PROVIDER", provider)
            _save_secret_key("SELECTED_AI_MODEL", model)

        st.caption(f"Locked selection: **{provider}** — `{model}` (stays selected until you change it)")

        saved_key = _get_secret_or_env(env_key_name, "")
        change_flag = f"editing_key_{env_key_name}"

        if saved_key and not st.session_state.get(change_flag, False):
            api_key = saved_key
            k_col1, k_col2, k_col3 = st.columns([2.2, 0.9, 0.9])
            with k_col1:
                st.success(f"{provider.split(' ')[0]} API key is saved permanently.")
            with k_col2:
                if st.button("Change Key", key=f"chg_{env_key_name}", width="stretch"):
                    st.session_state[change_flag] = True
                    st.rerun()
            with k_col3:
                if st.button("Remove Key", key=f"rem_{env_key_name}", width="stretch"):
                    _save_secret_key(env_key_name, "")
                    st.session_state[change_flag] = False
                    st.rerun()
        else:
            in_col, save_col = st.columns([2.6, 1.0])
            with in_col:
                api_key = st.text_input(
                    f"Enter {provider.split(' ')[0]} API Key (saved permanently after 1st use)",
                    type="password",
                    placeholder=f"Paste {env_key_name} once — saved permanently",
                )
            with save_col:
                st.write("")
                if st.button("Save Key Permanently", key=f"save_{env_key_name}", width="stretch"):
                    if api_key.strip():
                        _save_secret_key(env_key_name, api_key.strip())
                        st.session_state[change_flag] = False
                        st.success("Saved permanently!")
                        st.rerun()
                    else:
                        st.warning("Paste an API key first.")

        ai_prompt = st.text_area(
            "Describe what you want to change on the dashboard",
            placeholder="e.g. Add a Monthly Revenue line chart below the pie charts, or change bar colors to teal",
            height=80,
        )
        gen_c1, gen_c2 = st.columns([1.5, 1.0])
        with gen_c1:
            auto_apply = st.checkbox("Auto-save & apply immediately after AI generates valid code", value=False)
        with gen_c2:
            if st.button("Generate Code with AI", type="primary", width="stretch"):
                active_key = api_key.strip() if api_key else ""
                if not active_key:
                    st.error(f"Please enter your {provider} API key once.")
                elif not ai_prompt.strip():
                    st.warning("Please enter what change you want the AI to make.")
                else:
                    if not saved_key or st.session_state.get(change_flag, False):
                        _save_secret_key(env_key_name, active_key)
                        st.session_state[change_flag] = False
                    with st.spinner(f"Asking {provider} ({model}) to update code..."):
                        try:
                            new_code, used_model = _call_ai_code_assistant(
                                provider=provider,
                                model=model,
                                api_key=active_key,
                                current_code=st.session_state["editor_code"],
                                instruction=ai_prompt.strip(),
                            )
                            compile(new_code, str(app_path), "exec")
                        except SyntaxError as err:
                            st.error(f"AI returned invalid Python syntax on line {err.lineno}: {err.msg}")
                        except Exception as err:
                            st.error(f"AI request failed: {err}")
                        else:
                            st.session_state["editor_code"] = new_code
                            if used_model != model:
                                st.info(f"`{model}` hit quota/availability limits; automatically used `{used_model}`.")
                            if auto_apply:
                                st.session_state["previous_saved_code"] = disk_code
                                if _write_dashboard_code(app_path, new_code):
                                    st.success("AI code generated, saved, and applied!")
                                else:
                                    st.warning(
                                        "AI generated the code below, but Streamlit Cloud repo files are read-only. "
                                        "Use Download .py or apply locally."
                                    )
                            else:
                                st.success("AI updated the code below! Review it and click Save & Apply Changes.")
                            st.rerun()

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
                if _write_dashboard_code(app_path, edited_code):
                    st.success("Saved! Updating dashboard...")
                    st.rerun()
                else:
                    st.warning(
                        "Streamlit Cloud mounts the repository as read-only, so direct file overwrite is blocked on Cloud. "
                        "Click 'Download .py' or edit locally so auto-sync pushes to GitHub."
                    )
    with b2:
        if st.button("Reload from Disk", width="stretch"):
            st.session_state["editor_code"] = disk_code
            st.rerun()
    with b3:
        prev_code = st.session_state.get("previous_saved_code")
        if st.button("Undo Last Save", disabled=prev_code is None, width="stretch"):
            if _write_dashboard_code(app_path, prev_code):
                st.session_state["editor_code"] = prev_code
                st.session_state["previous_saved_code"] = None
                st.rerun()
            else:
                st.warning("Cannot overwrite read-only repository file on Streamlit Cloud.")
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

    page_options = ["Overview (Metrics, Pie, Bar & Table)", "Bar Chart", "Live Code Editor"]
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
