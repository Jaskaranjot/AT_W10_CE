# app.py — CloudMart Resource Tagging & Cost Governance Dashboard (Week 10 Activity)
# ----------------------------------------------------------------------------- 

import io
import csv
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px

# -------------------------------
# Page Config
# -------------------------------
st.set_page_config(
    page_title="CloudMart Tagging Governance Dashboard",
    layout="wide",
)

# -------------------------------
# Sidebar: Logo + Theme Toggle
# -------------------------------
with st.sidebar:
    st.markdown(
        """
        <div style="text-align:center; margin-bottom: 14px;">
          <svg width="110" height="70" viewBox="0 0 260 160"
               xmlns="http://www.w3.org/2000/svg">
            <defs>
              <linearGradient id="neonGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stop-color="#22C55E"/>
                <stop offset="50%" stop-color="#0EA5E9"/>
                <stop offset="100%" stop-color="#6366F1"/>
              </linearGradient>
            </defs>
            <rect x="8" y="20" rx="20" ry="20" width="240" height="90"
                  fill="white" fill-opacity="0.04"
                  stroke="url(#neonGrad)" stroke-width="3"/>
            <path d="M45 87 C45 70, 70 55, 95 60 C105 45, 135 45, 145 60
                     C160 55, 190 63, 190 82"
                  fill="none" stroke="#0EA5E9" stroke-width="3"
                  stroke-linecap="round"/>
            <text x="130" y="68" text-anchor="middle"
                  font-size="22" font-family="Segoe UI, system-ui"
                  fill="#E5E7EB">CloudMart</text>
            <text x="130" y="95" text-anchor="middle"
                  font-size="12" font-family="Segoe UI, system-ui"
                  fill="#9CA3AF">Cost • Tags • Governance</text>
          </svg>
        </div>
        """,
        unsafe_allow_html=True,
    )

    theme_choice = st.radio(
        "🎨 Theme",
        ["Light Hybrid", "Dark Hybrid"],
        index=0,
        help="Pick the dashboard style",
    )


IS_DARK = theme_choice == "Dark Hybrid"

BG_COLOR = "#020617" if IS_DARK else "#F4F5FB"
CARD_BG = "rgba(15,23,42,0.96)" if IS_DARK else "#FFFFFF"
TEXT_COLOR = "#F9FAFB" if IS_DARK else "#0F172A"
SUBTEXT_COLOR = "#9CA3AF"
PILL_BG = "rgba(37,99,235,0.18)" if IS_DARK else "#E0EAFF"
PILL_BORDER = "#22C55E"
PILL_TEXT = "#BBF7D0" if IS_DARK else "#1D4ED8"
RISK_HIGH = "#EF4444"
RISK_MED = "#F97316"
RISK_LOW = "#22C55E"

TEMPLATE = "plotly_dark" if IS_DARK else "plotly_white"

COLOR_SEQ = ["#2563EB", "#22C55E", "#F97316", "#0EA5E9", "#6366F1", "#EC4899"]

# -------------------------------
# Global CSS for layout & tables
# -------------------------------
st.markdown(
    f"""
    <style>
      .stApp {{
        background: radial-gradient(circle at top left, #0EA5E915 0, transparent 55%),
                    radial-gradient(circle at bottom right, #6366F115 0, transparent 55%),
                    {BG_COLOR};
        color: {TEXT_COLOR};
      }}
      .neon-banner {{
        background: linear-gradient(120deg,#0EA5E9,#22C55E,#6366F1);
        padding: 18px 26px;
        border-radius: 18px;
        color: white;
        font-size: 24px;
        font-weight: 800;
        letter-spacing: 0.03em;
        margin-bottom: 8px;
      }}
      .neon-subtitle {{
        color: {SUBTEXT_COLOR};
        font-weight: 500;
        margin-bottom: 0.8rem;
      }}
      .neon-card {{
        background: {CARD_BG};
        border-radius: 16px;
        border: 1px solid rgba(148,163,184,0.35);
        padding: 14px 18px;
        box-shadow: 0 10px 25px rgba(15,23,42,0.32);
        margin-bottom: 1rem;
      }}
      .pill {{
        display:inline-block;
        background:{PILL_BG};
        border:1px solid {PILL_BORDER};
        padding:6px 13px;
        margin:4px 6px 4px 0;
        border-radius:999px;
        color:{PILL_TEXT};
        font-size:13px;
        font-weight:600;
      }}
      .risk-callout {{
        border-radius: 14px;
        padding: 10px 14px;
        margin-top: 10px;
        font-size: 14px;
      }}
      .risk-high {{
        background: rgba(239,68,68,0.10);
        border: 1px solid rgba(239,68,68,0.8);
        color: #FEE2E2;
      }}
      .risk-med {{
        background: rgba(249,115,22,0.10);
        border: 1px solid rgba(249,115,22,0.85);
        color: #FFEDD5;
      }}
      .risk-low {{
        background: rgba(34,197,94,0.10);
        border: 1px solid rgba(34,197,94,0.80);
        color: #DCFCE7;
      }}
      .neon-footer {{
        text-align:center;
        color:{SUBTEXT_COLOR};
        font-size:13px;
        margin-top:30px;
        padding-top:10px;
        border-top:1px solid rgba(148,163,184,0.3);
      }}
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------------------
# Banner
# -------------------------------
st.markdown(
    "<div class='neon-banner'>🧮 CloudMart — Resource Tagging & Cost Governance</div>",
    unsafe_allow_html=True,
)
st.markdown(
    "<div class='neon-subtitle'>Week 10 • INFO49971 — Multi-Account Cost, Tag Hygiene & Remediation</div>",
    unsafe_allow_html=True,
)

# -------------------------------
# Constants
# -------------------------------
TAG_FIELDS = [
    "Department", "Project", "Owner", "CostCenter", "CreatedBy",
    "Environment", "Region", "Service",
]
ALL_TAG_COLUMNS = TAG_FIELDS
NUMERIC_COST_COL = "MonthlyCostUSD"

# -------------------------------
# Helper functions
# -------------------------------
def _coerce_blank_to_nan(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    for c in cols:
        if c in df.columns:
            df[c] = df[c].astype(str).str.strip()
            df[c] = df[c].replace({"": np.nan, "None": np.nan, "nan": np.nan})
    return df


def load_dataset(uploaded_file) -> pd.DataFrame:
    """Load lab CSV (uploaded or default), clean up headers, Tagged, and cost."""
    if uploaded_file is None:
        try:
            df = pd.read_csv("cloudmart_multi_account.csv")
        except Exception:
            st.error("❌ Could not find `cloudmart_multi_account.csv`. Please upload it.")
            st.stop()
    else:
        df = pd.read_csv(uploaded_file)

    # Handle over-quoted CSVs
    if df.shape[1] == 1 or (
        "MonthlyCostUSD" not in df.columns and 'MonthlyCostUSD"' not in df.columns
    ):
        try:
            df = pd.read_csv(
                uploaded_file if uploaded_file is not None else "cloudmart_multi_account.csv",
                engine="python",
                quoting=csv.QUOTE_NONE,
            )
        except Exception:
            pass

    # Clean headers
    df.columns = [str(c).strip().strip('"') for c in df.columns]

    # Clean string cells
    for c in df.columns:
        if df[c].dtype == object:
            df[c] = df[c].astype(str).str.strip().str.strip('"')

    # Normalize cost column
    if NUMERIC_COST_COL in df.columns:
        df[NUMERIC_COST_COL] = pd.to_numeric(df[NUMERIC_COST_COL], errors="coerce").fillna(0.0)
    else:
        candidates = [
            c
            for c in df.columns
            if c.lower().replace(" ", "").replace("_", "") in
               ["monthlycostusd", "costusd", "monthlycost"]
        ]
        if candidates:
            df[NUMERIC_COST_COL] = pd.to_numeric(df[candidates[0]], errors="coerce").fillna(0.0)
        else:
            df[NUMERIC_COST_COL] = 0.0

    # Normalize Tagged column
    if "Tagged" in df.columns:
        df["Tagged"] = df["Tagged"].astype(str).str.strip().str.strip('"').str.title()
    elif 'Tagged"' in df.columns:
        df.rename(columns={'Tagged"': 'Tagged'}, inplace=True)
        df["Tagged"] = df["Tagged"].astype(str).str.strip().str.strip('"').str.title()
    else:
        df["Tagged"] = "No"

    df["Tagged"] = df["Tagged"].replace({
        "True": "Yes", "1": "Yes", "Y": "Yes",
        "False": "No", "0": "No", "N": "No",
    })
    df.loc[~df["Tagged"].isin(["Yes", "No"]), "Tagged"] = "No"

    # Clean tag-like columns
    df = _coerce_blank_to_nan(df, ALL_TAG_COLUMNS)

    # Ensure ResourceID
    if "ResourceID" not in df.columns:
        df.insert(0, "ResourceID", [f"res-{i:05d}" for i in range(len(df))])

    return df


def apply_filters(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    st.sidebar.header("🔎 Filters")

    def multiselect_or_all(label, series: pd.Series):
        choices = sorted([x for x in series.dropna().unique()])
        pick = st.sidebar.multiselect(label, options=choices, default=choices)
        return pick or choices

    svc_pick = multiselect_or_all("Service", df["Service"]) if "Service" in df.columns else []
    reg_pick = multiselect_or_all("Region", df["Region"]) if "Region" in df.columns else []
    dep_pick = multiselect_or_all("Department", df["Department"]) if "Department" in df.columns else []
    proj_pick = multiselect_or_all("Project", df["Project"]) if "Project" in df.columns else []

    mask = pd.Series(True, index=df.index)
    if "Service" in df.columns:
        mask &= df["Service"].isin(svc_pick)
    if "Region" in df.columns:
        mask &= df["Region"].isin(reg_pick)
    if "Department" in df.columns:
        mask &= df["Department"].isin(dep_pick)
    if "Project" in df.columns:
        mask &= df["Project"].isin(proj_pick)

    return df[mask].copy(), {
        "Service": svc_pick,
        "Region": reg_pick,
        "Department": dep_pick,
        "Project": proj_pick,
    }


def kpi_row(df: pd.DataFrame, label_prefix: str = ""):
    total_resources = len(df)
    tagged_counts = df["Tagged"].value_counts(dropna=False)
    tagged_yes = int(tagged_counts.get("Yes", 0))
    tagged_no = int(tagged_counts.get("No", 0))
    pct_untagged = (tagged_no / total_resources * 100.0) if total_resources else 0.0

    total_cost = float(df[NUMERIC_COST_COL].sum())
    untag_cost = float(df.loc[df["Tagged"] == "No", NUMERIC_COST_COL].sum())
    pct_untag_cost = (untag_cost / total_cost * 100.0) if total_cost else 0.0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"{label_prefix}Total Resources", f"{total_resources:,}")
    c2.metric(f"{label_prefix}Tagged", f"{tagged_yes:,}")
    c3.metric(
        f"{label_prefix}Untagged",
        f"{tagged_no:,}",
        f"{pct_untagged:.1f}%"
    )
    c4.metric(
        f"{label_prefix}Untagged Cost",
        f"${untag_cost:,.2f}",
        f"{pct_untag_cost:.1f}% of spend"
    )


def classify_risk(pct_untag_cost: float) -> tuple[str, str]:
    """Return risk-level CSS class and message based on untagged cost %."""
    if pct_untag_cost >= 35:
        return "risk-high", "High risk: A large portion of monthly spend is invisible due to missing tags."
    elif pct_untag_cost >= 15:
        return "risk-med", "Medium risk: There is still significant ‘dark’ spend that should be tagged."
    else:
        return "risk-low", "Lower risk: Untagged spend is relatively controlled, but there’s always room to improve."


def dept_missing(df: pd.DataFrame) -> pd.Series:
    w = df.copy()
    w = _coerce_blank_to_nan(w, ALL_TAG_COLUMNS)
    if "Department" not in w.columns:
        w["Department"] = "(Unknown)"
    w["MissingTagCount"] = w[ALL_TAG_COLUMNS].isna().sum(axis=1)
    return w.groupby("Department")["MissingTagCount"].sum().sort_values(ascending=False)


# -------------------------------
# Load Data
# -------------------------------
upload = st.file_uploader("📂 Upload `cloudmart_multi_account.csv`", type=["csv"])
raw_df = load_dataset(upload)

# Keep a pristine copy for before/after comparisons
if "original_df" not in st.session_state:
    st.session_state.original_df = raw_df.copy(deep=True)

df_filtered, active_filters = apply_filters(raw_df)

# -------------------------------
# Tabs Layout
# -------------------------------
oview_tab, t1_tab, t2_tab, t3_tab, t4_tab, t5_tab, refl_tab = st.tabs([
    "🏁 Overview & Filters",
    "🧪 Task 1 — EDA",
    "💰 Task 2 — Cost Visibility",
    "🏷️ Task 3 — Tagging Compliance",
    "📊 Task 4 — Visualizations",
    "🛠️ Task 5 — Remediation",
    "📝 Reflection",
])

# -------------------------------
# Overview Tab
# -------------------------------
with oview_tab:
    st.markdown("<div class='neon-card'>", unsafe_allow_html=True)
    st.subheader("Active Filters")
    st.markdown(
        " ".join(
            f"<span class='pill'>{k}: {', '.join(v) if v else 'All'}</span>"
            for k, v in active_filters.items()
        ),
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='neon-card'>", unsafe_allow_html=True)
    st.subheader("Key KPIs (Current Filters)")
    kpi_row(df_filtered)

    # At-Risk Spend Callout
    total_cost = float(df_filtered[NUMERIC_COST_COL].sum())
    untag_cost = float(df_filtered.loc[df_filtered["Tagged"] == "No", NUMERIC_COST_COL].sum())
    pct_untag_cost = (untag_cost / total_cost * 100.0) if total_cost else 0.0
    risk_class, risk_msg = classify_risk(pct_untag_cost)
    st.markdown(
        f"""
        <div class="risk-callout {risk_class}">
          <strong>At-Risk Spend:</strong> ${untag_cost:,.2f} per month
          ({pct_untag_cost:.1f}% of total).<br/>
          {risk_msg}
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

# -------------------------------
# Task 1 — EDA
# -------------------------------
with t1_tab:
    st.header("Task Set 1 — Data Exploration")

    exp = st.expander("Show EDA details (Tasks 1.1–1.5)", expanded=True)
    with exp:
        st.subheader("1.1 First 5 rows")
        st.dataframe(df_filtered.head(), use_container_width=True)

        st.subheader("1.2 Missing values per column")
        _MISSING_TOKENS = {"", "none", "nan", "na", "null", "-", "n/a"}

        def count_missing_any(col: pd.Series) -> int:
            na_mask = col.isna()
            str_mask = col.astype(str).str.strip().str.lower().isin(_MISSING_TOKENS)
            return (na_mask | str_mask).sum()

        missing_all_cols = pd.Series(
            {c: count_missing_any(df_filtered[c]) for c in df_filtered.columns},
            name="missing_count"
        ).sort_values(ascending=False)

        st.dataframe(missing_all_cols, use_container_width=True)

        st.subheader("1.3 Columns with most missing values (NaN only)")
        missing_sorted = df_filtered.isnull().sum().sort_values(ascending=False)
        st.write(missing_sorted)

        st.subheader("1.4 Tagged vs Untagged (count)")
        st.write(df_filtered["Tagged"].value_counts(dropna=False))

        st.subheader("1.5 % of resources untagged")
        total = len(df_filtered)
        untag_cnt = int((df_filtered["Tagged"] == "No").sum())
        pct = (untag_cnt / total * 100.0) if total else 0.0
        st.write(f"{pct:.2f}% untagged ({untag_cnt} of {total})")

# -------------------------------
# Task 2 — Cost Visibility
# -------------------------------
with t2_tab:
    st.header("Task Set 2 — Cost Visibility")

    colA, colB = st.columns(2)
    with colA:
        st.subheader("2.1 Cost of Tagged vs Untagged")
        by_tag = (
            df_filtered.groupby("Tagged", dropna=False)[NUMERIC_COST_COL]
            .sum()
            .reset_index()
        )
        by_tag = by_tag.sort_values(NUMERIC_COST_COL, ascending=False)
        st.dataframe(by_tag, use_container_width=True)

    with colB:
        st.subheader("2.2 % of total cost that is untagged")
        total_cost = df_filtered[NUMERIC_COST_COL].sum()
        untag_cost = df_filtered.loc[df_filtered["Tagged"] == "No", NUMERIC_COST_COL].sum()
        pct_untag_cost = (untag_cost / total_cost * 100.0) if total_cost else 0.0
        st.metric("Untagged Cost %", f"{pct_untag_cost:.2f}%")

    st.subheader("2.3 Department with most untagged cost")
    untag_by_dept = (
        df_filtered.loc[df_filtered["Tagged"] == "No"]
        .groupby("Department", dropna=False)[NUMERIC_COST_COL]
        .sum()
        .sort_values(ascending=False)
    )
    st.write(untag_by_dept.head(10))

    colC, colD = st.columns(2)
    with colC:
        st.subheader("2.4 Project with highest total cost")
        by_proj = (
            df_filtered.groupby("Project", dropna=False)[NUMERIC_COST_COL]
            .sum()
            .sort_values(ascending=False)
        )
        st.write(by_proj.head(10))

    with colD:
        st.subheader("2.5 Prod vs Dev/Test — cost & tagging quality")
        if "Environment" in df_filtered.columns:
            env_tag = (
                df_filtered.groupby(["Environment", "Tagged"], dropna=False)[NUMERIC_COST_COL]
                .sum()
                .reset_index()
            )
            st.dataframe(env_tag, use_container_width=True)
        else:
            st.info("'Environment' column not found.")

    # --- What-If Tagging Impact Calculator ---
    st.markdown("### 2.6 What-If: Impact of Improving Tagging")
    total_cost = float(df_filtered[NUMERIC_COST_COL].sum())
    untag_cost = float(df_filtered.loc[df_filtered["Tagged"] == "No", NUMERIC_COST_COL].sum())
    if total_cost > 0:
        fix_pct = st.slider(
            "If we fix this % of untagged cost (apply tags to those resources)…",
            min_value=0,
            max_value=100,
            value=50,
            step=5,
        )
        recovered = untag_cost * (fix_pct / 100.0)
        remaining_untag = untag_cost - recovered
        new_untag_pct = (remaining_untag / total_cost * 100.0) if total_cost else 0.0

        w1, w2, w3 = st.columns(3)
        w1.metric("Current Dark Spend", f"${untag_cost:,.0f}")
        w2.metric("Spend Brought into Reports", f"${recovered:,.0f}", f"{fix_pct}% of dark spend")
        w3.metric("New Untagged % of Total", f"{new_untag_pct:.1f}%", f"was {pct_untag_cost:.1f}%")
    else:
        st.info("No cost data to run what-if analysis.")

# -------------------------------
# Task 3 — Tagging Compliance
# -------------------------------
with t3_tab:
    st.header("Task Set 3 — Tagging Compliance")

    work = df_filtered.copy()
    for c in ALL_TAG_COLUMNS:
        if c not in work.columns:
            work[c] = np.nan

    work["TagCompletenessScore"] = work[ALL_TAG_COLUMNS].notna().sum(axis=1)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("3.2 Top 5 lowest completeness scores")
        cols_show = ["ResourceID", "TagCompletenessScore", NUMERIC_COST_COL] + ALL_TAG_COLUMNS
        st.dataframe(
            work.sort_values(["TagCompletenessScore", NUMERIC_COST_COL])
            .head(5)[cols_show],
            use_container_width=True,
        )

    with col2:
        st.subheader("3.3 Most frequently missing tag fields")
        missing_counts = work[ALL_TAG_COLUMNS].isna().sum().sort_values(ascending=False)
        st.write(missing_counts)

    st.subheader("3.4 Untagged resources & their costs")
    untagged_only = work.loc[work["Tagged"] == "No"].copy()
    st.dataframe(
        untagged_only[["ResourceID", NUMERIC_COST_COL] + ALL_TAG_COLUMNS],
        use_container_width=True,
    )

    csv_untagged = untagged_only.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download untagged.csv (Task 3.5)",
        data=csv_untagged,
        file_name="untagged.csv",
        mime="text/csv",
    )

# -------------------------------
# Task 4 — Visualizations
# -------------------------------
with t4_tab:
    st.header("Task Set 4 — Visualizations")

    colv1, colv2 = st.columns(2)
    with colv1:
        st.subheader("4.1 Tagged vs Untagged (Resources)")
        pie_df = df_filtered["Tagged"].value_counts().reset_index()
        pie_df.columns = ["Tagged", "Count"]
        fig_pie = px.pie(
            pie_df,
            names="Tagged",
            values="Count",
            hole=0.35,
            color_discrete_sequence=COLOR_SEQ[:2],
            template=TEMPLATE,
        )
        fig_pie.update_traces(textposition="inside", textinfo="percent+label")
        fig_pie.update_layout(
            margin=dict(t=30, b=10, l=10, r=10),
            legend_title="Tag Status",
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    with colv2:
        st.subheader("4.2 Cost per Department by Tagging Status")
        if "Department" in df_filtered.columns:
            dept_tag = (
                df_filtered.groupby(["Department", "Tagged"], dropna=False)[NUMERIC_COST_COL]
                .sum()
                .reset_index()
            )
            dept_tag = dept_tag.sort_values(NUMERIC_COST_COL, ascending=False)
            fig = px.bar(
                dept_tag,
                x="Department",
                y=NUMERIC_COST_COL,
                color="Tagged",
                barmode="group",
                color_discrete_sequence=COLOR_SEQ[:3],
                template=TEMPLATE,
            )
            fig.update_layout(
                xaxis_title="Department",
                yaxis_title="Total Monthly Cost (USD)",
                margin=dict(t=30, b=10, l=10, r=10),
            )
            fig.update_xaxes(tickangle=-35)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("'Department' column not found.")

    st.subheader("4.3 Total Cost per Service (Horizontal Bar)")
    if "Service" in df_filtered.columns:
        svc_cost = (
            df_filtered.groupby("Service", dropna=False)[NUMERIC_COST_COL]
            .sum()
            .reset_index()
        )
        svc_cost = svc_cost.sort_values(NUMERIC_COST_COL, ascending=True)
        fig_svc = px.bar(
            svc_cost,
            x=NUMERIC_COST_COL,
            y="Service",
            orientation="h",
            color="Service",
            color_discrete_sequence=COLOR_SEQ,
            template=TEMPLATE,
        )
        fig_svc.update_layout(
            xaxis_title="Total Monthly Cost (USD)",
            yaxis_title="Service",
            showlegend=False,
            margin=dict(t=30, b=10, l=10, r=10),
        )
        st.plotly_chart(fig_svc, use_container_width=True)
    else:
        st.info("'Service' column not found.")

    st.subheader("4.4 Cost by Environment")
    if "Environment" in df_filtered.columns:
        env_cost = (
            df_filtered.groupby("Environment", dropna=False)[NUMERIC_COST_COL]
            .sum()
            .reset_index()
        )
        env_cost = env_cost.sort_values(NUMERIC_COST_COL, ascending=False)
        fig_env = px.bar(
            env_cost,
            x="Environment",
            y=NUMERIC_COST_COL,
            color="Environment",
            color_discrete_sequence=COLOR_SEQ,
            template=TEMPLATE,
        )
        fig_env.update_layout(
            xaxis_title="Environment",
            yaxis_title="Total Monthly Cost (USD)",
            showlegend=False,
            margin=dict(t=30, b=10, l=10, r=10),
        )
        st.plotly_chart(fig_env, use_container_width=True)
    else:
        st.info("'Environment' column not found.")

# -------------------------------
# Task 5 — Tag Remediation Workflow
# -------------------------------
with t5_tab:
    st.header("Task Set 5 — Tag Remediation Workflow")

    st.markdown("**5.1–5.2 Edit untagged resources to simulate remediation**")
    edit_cols = ["ResourceID", NUMERIC_COST_COL] + ALL_TAG_COLUMNS
    editable = untagged_only[edit_cols].copy()

    st.info("Edit the blank/missing fields below. When done, click **Apply Remediation**.")
    edited = st.data_editor(
        editable,
        num_rows="dynamic",
        use_container_width=True,
        key="untag_editor",
    )

    apply = st.button("✅ Apply Remediation")

    if apply:
        up = edited.set_index("ResourceID")[ALL_TAG_COLUMNS]
        merged = raw_df.copy()

        for rid, row in up.iterrows():
            for col in ALL_TAG_COLUMNS:
                new_val = row[col]
                if pd.notna(new_val) and str(new_val).strip() != "":
                    merged.loc[merged["ResourceID"] == rid, col] = new_val

        merged = _coerce_blank_to_nan(merged, ALL_TAG_COLUMNS)
        merged["Tagged"] = np.where(
            merged[ALL_TAG_COLUMNS].notna().all(axis=1),
            "Yes",
            "No",
        )

        st.session_state["remediated_df"] = merged
        st.success("✅ Remediation applied. See comparisons below and download updated files.")

    if "remediated_df" in st.session_state:
        st.subheader("5.4 Compare cost visibility — Before vs After")
        before = st.session_state.original_df.copy()
        after = st.session_state.remediated_df.copy()

        colB1, colB2 = st.columns(2)
        with colB1:
            st.markdown("**Before (Original)**")
            kpi_row(before, label_prefix="Before • ")
        with colB2:
            st.markdown("**After (Remediated)**")
            kpi_row(after, label_prefix="After • ")

        st.markdown("**Departments with missing tags (counts, Before vs After)**")
        d_before = dept_missing(before).rename("Before")
        d_after = dept_missing(after).rename("After")
        compare = pd.concat([d_before, d_after], axis=1)
        st.dataframe(compare, use_container_width=True)

        buf_after = io.BytesIO(after.to_csv(index=False).encode("utf-8"))
        st.download_button(
            "⬇️ Download remediated.csv",
            data=buf_after,
            file_name="remediated.csv",
            mime="text/csv",
        )

# -------------------------------
# Reflection Tab
# -------------------------------
with refl_tab:
    st.header("5.5 Reflection")

    st.write("Use this space for your lab write-up about how tagging affects accountability and cost visibility.")

    reflection_text = st.text_area(
        "Write your reflection here:",
        height=180,
        placeholder="Example: Before remediation, a large portion of CloudMart’s monthly spend was effectively ‘dark’ because untagged resources could not be traced back to teams or projects...",
    )

    if st.button("✨ Show sample reflection you can paraphrase"):
        sample = (
            "Improved tagging directly increases accountability and the quality of cost reports. "
            "Before remediation, a significant portion of CloudMart’s monthly spend was effectively ‘dark’ "
            "because untagged resources could not be linked to a department, project, or environment. "
            "This makes it difficult for finance and engineering leaders to understand who owns the spend, "
            "which workloads are driving costs, and where optimization efforts should focus. After applying "
            "tag remediation in the dashboard, more resources become fully tagged, which reduces untagged "
            "cost as a percentage of total spend. As a result, reports by department or environment become "
            "more accurate, show fewer “unknown” buckets, and support better showback/chargeback. In practice, "
            "this means teams are more likely to take responsibility for their cloud usage, and leadership can "
            "make more informed decisions about budgets, rightsizing, and decommissioning unused resources."
        )
        st.markdown("**Sample reflection (do not copy word-for-word, paraphrase in your own words):**")
        st.write(sample)

# -------------------------------
# Footer (no 'how to run locally')
# -------------------------------
st.markdown(
    f"""
    <div class="neon-footer">
      CloudMart Tagging Governance Dashboard • INFO49971 • {theme_choice}
    </div>
    """,
    unsafe_allow_html=True,
)
