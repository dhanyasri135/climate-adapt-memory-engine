import os
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from dataset_builder import (
    CLIMATE_RISK_COLUMNS,
    DISASTER_COLUMNS,
    FINANCE_COLUMNS,
    INFRA_COLUMNS,
    STAKEHOLDER_COLUMNS,
)

ROOT = Path(__file__).resolve().parent
load_dotenv(dotenv_path=ROOT / ".env")

st.set_page_config(page_title="Climate Adaptation Intelligence Hub", layout="wide")


def apply_dark_theme() -> None:
    st.markdown(
        """
        <style>
        :root {
            --bg:#0b1118;
            --panel:#111b26;
            --panel-2:#162433;
            --ink:#e8eef7;
            --muted:#a8b7c8;
            --accent:#1fb6ff;
            --accent-2:#10b981;
        }
        .stApp {
            background:
                radial-gradient(1000px 500px at 85% -10%, #1e2f45 0%, transparent 55%),
                radial-gradient(800px 400px at -10% 0%, #1a2638 0%, transparent 50%),
                var(--bg);
            color: var(--ink);
        }
        [data-testid="stHeader"] {background: transparent;}
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0f1722 0%, #111b26 100%);
            border-right: 1px solid #233246;
        }
        .block-container {padding-top: 1.2rem;}
        h1, h2, h3, h4 {color: var(--ink) !important; letter-spacing: 0.2px;}
        p, li, .stMarkdown {color: #d7e1ec;}
        .hero {
            background: linear-gradient(135deg, rgba(31,182,255,0.16), rgba(16,185,129,0.10));
            border: 1px solid #2b3a4d;
            border-radius: 16px;
            padding: 18px 20px;
            margin-bottom: 18px;
        }
        .glass {
            background: rgba(17,27,38,0.85);
            border: 1px solid #2a3a4f;
            border-radius: 14px;
            padding: 12px 14px;
        }
        .chip {
            display: inline-block;
            border-radius: 999px;
            padding: 4px 10px;
            margin: 0 8px 8px 0;
            font-size: 0.85rem;
            background: #1c2a39;
            border: 1px solid #31465f;
            color: #dbe9f8;
        }
        .chip.good {
            background: #113227;
            border-color: #1d5a45;
            color: #bdf3db;
        }
        .metric-strip {
            display: grid;
            grid-template-columns: repeat(4, minmax(0, 1fr));
            gap: 10px;
            margin: 10px 0 14px;
        }
        .metric-card {
            background: var(--panel);
            border: 1px solid #2a3a4f;
            border-radius: 12px;
            padding: 10px;
        }
        .metric-card .label {color: var(--muted); font-size: 0.8rem;}
        .metric-card .value {font-size: 1.4rem; font-weight: 700;}
        </style>
        """,
        unsafe_allow_html=True,
    )


def normalize_city(value: str) -> str:
    if not value:
        return "Unknown"
    txt = str(value).strip()
    txt = txt.replace("Translated copy of ", "")
    txt = txt.replace("RegionalDevelopment", "")
    txt = txt.replace("Kolkota", "Kolkata")
    return txt.strip() or "Unknown"


@st.cache_data
def load_coded_dataset() -> Optional[pd.DataFrame]:
    dataset_path = ROOT / "data_exports" / "megacity_multipass_dataset.csv"
    if not dataset_path.exists():
        return None
    df = pd.read_csv(dataset_path)
    if df.empty:
        return None
    df["city_clean"] = df["city"].map(normalize_city)
    return df


@st.cache_data
def column_hits(df_city: pd.DataFrame, cols: List[str]) -> List[str]:
    hits = []
    for c in cols:
        if c in df_city.columns and int(df_city[c].sum()) > 0:
            hits.append(c)
    return hits


def label_map() -> Dict[str, str]:
    return {
        "Infra_Elec_Grid": "Electricity Grid",
        "Infra_DWT": "Drinking Water Treatment",
        "Infra_WWT": "Waste Water Treatment",
        "Infra_T_PT": "Public Transport",
        "Infra_EV": "EV Charging",
        "Infra_C/H": "Car/Highway",
        "Infra_Green": "Green Infrastructure",
        "Infra_WM": "Waste Management",
        "Infra_BU": "Building Upgrades",
        "Infra_other": "Other Infrastructure",
        "CR_SLR": "Sea Level Rise",
        "CR_Dr": "Drought",
        "CR_PV": "Precipitation Variability",
        "CR_IFIH": "Increased Heat Frequency/Intensity",
        "CR_EPIF": "Extreme Precipitation/Inland Flooding",
        "CR_AirPol": "Air Pollution",
        "CR_WaterPol": "Water Pollution",
        "CR_Pol": "Other Pollution",
        "CR_UHI": "Urban Heat Islands",
        "CR_Other": "Other Climate Risk",
        "ND_EQ": "Earthquake",
        "ND_HC": "Hurricanes/Cyclones",
        "ND_Dr": "Drought Hazards",
        "ND_F/ER": "Flooding/Extreme Rainfall",
        "ND_Other Hazards": "Other Natural Hazards",
        "Fin_NG": "National Government",
        "Fin_SNG": "Sub-National Government",
        "Fin_LG": "Local Government",
        "Fin_PSC": "Private Sector Corporations",
        "Fin_C/N": "CSO/NGO",
        "Fin_I/P": "Individuals/Citizens/Public",
        "Fin_In_N/G": "National/Global Institutions",
        "Fin_Other": "Other Financing",
        "SH_NG": "National Government",
        "SH_SNG": "Sub-National Government",
        "SH_LG": "Local Government",
        "SH_PSC": "Private Sector Corporations",
        "SH_C/N-I": "International CSO/NGO",
        "SH_C/N-L/S": "Local/Small CSO/NGO",
        "SH_I/C": "Individuals/Citizens",
        "SH_I-N/G": "National/Global Institutions",
        "SH-A/S": "Academia/Scientific",
        "SH_Other": "Other Stakeholders",
    }


def chips(items: List[str], labels: Dict[str, str], empty_text: str) -> None:
    if not items:
        st.markdown(f"<span class='chip'>{empty_text}</span>", unsafe_allow_html=True)
        return
    text = "".join([f"<span class='chip good'>{labels.get(x, x)}</span>" for x in sorted(items)])
    st.markdown(text, unsafe_allow_html=True)


def render_city_explorer(df: Optional[pd.DataFrame]) -> None:
    st.markdown(
        """
        <div class='hero'>
            <h2 style='margin:0 0 6px;'>City Explorer</h2>
            <p style='margin:0;'>Select a city to see all climate risks, infrastructure systems, financial sources, and stakeholders detected in current or planned adaptation evidence.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if df is None:
        st.warning("Dataset not found. Build it first with: python build_dataset.py")
        return

    cities = sorted([c for c in df["city_clean"].dropna().unique().tolist() if c and c != "Unknown"])
    if not cities:
        st.warning("No valid city rows found in dataset.")
        return

    selected_city = st.selectbox("Select City", cities)
    df_city = df[df["city_clean"] == selected_city].copy()

    labels = label_map()

    risk_hits = column_hits(df_city, CLIMATE_RISK_COLUMNS + DISASTER_COLUMNS)
    infra_hits = column_hits(df_city, INFRA_COLUMNS)
    fin_hits = column_hits(df_city, FINANCE_COLUMNS)
    stakeholder_hits = column_hits(df_city, STAKEHOLDER_COLUMNS)

    st.markdown(
        f"""
        <div class='metric-strip'>
            <div class='metric-card'><div class='label'>City</div><div class='value'>{selected_city}</div></div>
            <div class='metric-card'><div class='label'>Evidence Chunks</div><div class='value'>{len(df_city)}</div></div>
            <div class='metric-card'><div class='label'>Climate Risk Codes</div><div class='value'>{len(risk_hits)}</div></div>
            <div class='metric-card'><div class='label'>Infrastructure Codes</div><div class='value'>{len(infra_hits)}</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Climate Risks and Hazards")
        chips(risk_hits, labels, "No risk tags found")

        st.subheader("Infrastructure Systems")
        chips(infra_hits, labels, "No infrastructure tags found")

    with c2:
        st.subheader("Financial Sources")
        chips(fin_hits, labels, "No financing tags found")

        st.subheader("Stakeholders")
        chips(stakeholder_hits, labels, "No stakeholder tags found")

    st.subheader("Top Mentioned Codes in Selected City")
    coded_cols = CLIMATE_RISK_COLUMNS + DISASTER_COLUMNS + INFRA_COLUMNS + FINANCE_COLUMNS + STAKEHOLDER_COLUMNS
    coded_cols = [c for c in coded_cols if c in df_city.columns]
    if coded_cols:
        series = df_city[coded_cols].sum().sort_values(ascending=False).head(12)
        display = pd.DataFrame({"Code": series.index, "Mentions": series.values})
        display["Code"] = display["Code"].map(lambda x: labels.get(x, x))
        st.bar_chart(display.set_index("Code"))


def render_city_comparison(df: Optional[pd.DataFrame]) -> None:
    st.markdown(
        """
        <div class='hero'>
            <h2 style='margin:0 0 6px;'>City Comparison Studio</h2>
            <p style='margin:0;'>Compare two cities side-by-side across risk profile, adaptation systems, financing pathways, and implementation actors.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if df is None:
        st.warning("Dataset not found. Build it first with: python build_dataset.py")
        return

    cities = sorted([c for c in df["city_clean"].dropna().unique().tolist() if c and c != "Unknown"])
    if len(cities) < 2:
        st.warning("Need at least two cities in dataset for comparison.")
        return

    col_a, col_b = st.columns(2)
    with col_a:
        city_a = st.selectbox("City A", cities, index=0)
    with col_b:
        default_b = 1 if len(cities) > 1 else 0
        city_b = st.selectbox("City B", cities, index=default_b)

    if city_a == city_b:
        st.info("Select two different cities to see differences.")
        return

    labels = label_map()
    coded_cols = CLIMATE_RISK_COLUMNS + DISASTER_COLUMNS + INFRA_COLUMNS + FINANCE_COLUMNS + STAKEHOLDER_COLUMNS
    coded_cols = [c for c in coded_cols if c in df.columns]

    df_a = df[df["city_clean"] == city_a].copy()
    df_b = df[df["city_clean"] == city_b].copy()

    risk_a = set(column_hits(df_a, CLIMATE_RISK_COLUMNS + DISASTER_COLUMNS))
    infra_a = set(column_hits(df_a, INFRA_COLUMNS))
    fin_a = set(column_hits(df_a, FINANCE_COLUMNS))
    stake_a = set(column_hits(df_a, STAKEHOLDER_COLUMNS))

    risk_b = set(column_hits(df_b, CLIMATE_RISK_COLUMNS + DISASTER_COLUMNS))
    infra_b = set(column_hits(df_b, INFRA_COLUMNS))
    fin_b = set(column_hits(df_b, FINANCE_COLUMNS))
    stake_b = set(column_hits(df_b, STAKEHOLDER_COLUMNS))

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric("Evidence Chunks", f"{len(df_a)} vs {len(df_b)}")
    with m2:
        st.metric("Risk/Hazard Breadth", f"{len(risk_a)} vs {len(risk_b)}")
    with m3:
        st.metric("Infrastructure Breadth", f"{len(infra_a)} vs {len(infra_b)}")
    with m4:
        st.metric("Financing Breadth", f"{len(fin_a)} vs {len(fin_b)}")

    left, right = st.columns(2)
    with left:
        st.subheader(f"{city_a}: Coverage")
        st.markdown("**Climate Risks and Hazards**")
        chips(sorted(risk_a), labels, "No risk tags found")
        st.markdown("**Infrastructure Systems**")
        chips(sorted(infra_a), labels, "No infrastructure tags found")
        st.markdown("**Financial Sources**")
        chips(sorted(fin_a), labels, "No financing tags found")
        st.markdown("**Stakeholders**")
        chips(sorted(stake_a), labels, "No stakeholder tags found")

    with right:
        st.subheader(f"{city_b}: Coverage")
        st.markdown("**Climate Risks and Hazards**")
        chips(sorted(risk_b), labels, "No risk tags found")
        st.markdown("**Infrastructure Systems**")
        chips(sorted(infra_b), labels, "No infrastructure tags found")
        st.markdown("**Financial Sources**")
        chips(sorted(fin_b), labels, "No financing tags found")
        st.markdown("**Stakeholders**")
        chips(sorted(stake_b), labels, "No stakeholder tags found")

    st.subheader("Category Overlap and Gaps")
    overlap_df = pd.DataFrame(
        [
            {
                "Category": "Climate Risks and Hazards",
                "Shared": len(risk_a & risk_b),
                f"Only {city_a}": len(risk_a - risk_b),
                f"Only {city_b}": len(risk_b - risk_a),
            },
            {
                "Category": "Infrastructure Systems",
                "Shared": len(infra_a & infra_b),
                f"Only {city_a}": len(infra_a - infra_b),
                f"Only {city_b}": len(infra_b - infra_a),
            },
            {
                "Category": "Financial Sources",
                "Shared": len(fin_a & fin_b),
                f"Only {city_a}": len(fin_a - fin_b),
                f"Only {city_b}": len(fin_b - fin_a),
            },
            {
                "Category": "Stakeholders",
                "Shared": len(stake_a & stake_b),
                f"Only {city_a}": len(stake_a - stake_b),
                f"Only {city_b}": len(stake_b - stake_a),
            },
        ]
    )
    st.dataframe(overlap_df, use_container_width=True, hide_index=True)

    st.subheader("Largest Mention Gaps by Code")
    if coded_cols:
        counts_a = df_a[coded_cols].sum()
        counts_b = df_b[coded_cols].sum()
        gap_df = pd.DataFrame(
            {
                "Code": coded_cols,
                city_a: counts_a.values,
                city_b: counts_b.values,
            }
        )
        gap_df["Gap"] = (gap_df[city_a] - gap_df[city_b]).abs()
        gap_df = gap_df.sort_values("Gap", ascending=False).head(15)
        gap_df["Code"] = gap_df["Code"].map(lambda x: labels.get(x, x))
        st.dataframe(gap_df, use_container_width=True, hide_index=True)
        chart_df = gap_df.set_index("Code")[[city_a, city_b]]
        st.bar_chart(chart_df)
    else:
        st.info("No coded columns found to compute mention gaps.")

    st.subheader("Quick Comparative Interpretation")
    insights: List[str] = []
    if len(risk_a) > len(risk_b):
        insights.append(f"{city_a} has broader risk/hazard coding coverage than {city_b}.")
    elif len(risk_b) > len(risk_a):
        insights.append(f"{city_b} has broader risk/hazard coding coverage than {city_a}.")
    else:
        insights.append(f"{city_a} and {city_b} show similar risk/hazard breadth.")

    if len(fin_a) > len(fin_b):
        insights.append(f"{city_a} references a more diversified financing mix.")
    elif len(fin_b) > len(fin_a):
        insights.append(f"{city_b} references a more diversified financing mix.")
    else:
        insights.append("Both cities have similarly diverse financing references.")

    if len(stake_a) > len(stake_b):
        insights.append(f"{city_a} appears to engage a wider stakeholder landscape.")
    elif len(stake_b) > len(stake_a):
        insights.append(f"{city_b} appears to engage a wider stakeholder landscape.")
    else:
        insights.append("Stakeholder diversity appears balanced across both cities.")

    for msg in insights:
        st.markdown(f"- {msg}")


def main() -> None:
    apply_dark_theme()

    st.markdown(
        """
        <div class='hero'>
            <h1 style='margin:0 0 6px;'>Climate Adaptation Intelligence Hub</h1>
            <p style='margin:0;'>Explore city-level adaptation evidence and compare adaptation profiles across cities.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.markdown("### Navigation")
        page = st.radio(
            "Go to",
            ["City Explorer", "City Comparison"],
            label_visibility="collapsed",
        )
        st.markdown("---")
        st.caption("Dataset source: multipass chunk coding")

    df = load_coded_dataset()

    if page == "City Explorer":
        render_city_explorer(df)
    else:
        render_city_comparison(df)


if __name__ == "__main__":
    main()
